"""值守签到资格领域服务。

同一火点、同一区段、同一接班时段只能有一支被允许签到的值守队。
签到资格由后队凭已领取的换防交接单申请，申请在同一交接单上幂等，
重复请求不会产生第二条资格，也不会把同一时段重复领用给另一支队伍。
"""
from __future__ import annotations

from app.services.base import BaseModuleService, DomainValidationError
from app.store import store


class DutyCheckinService(BaseModuleService):
    MODULE = "duty_checkin"
    ENTITY = "签到资格"
    OPERATION_TERM = "申请签到"
    ACTION_HOLD = None
    LIST_FIELDS = [
        "关联火情", "负责区段", "接班时段", "值守队伍", "交接单号",
        "申请时间", "资格状态", "备注说明",
    ]
    REQUIRED_FIELDS = ["关联火情", "负责区段", "接班时段", "值守队伍", "交接单号", "申请时间"]
    STATUS_ORDER = ["待审核", "已允许", "已驳回"]
    ACTION_RULES = {"申请签到": "已允许"}
    NEGATIVE_ACTIONS = []

    def _create_entry(self, values):
        # 资格由换防工作流在核验过交接单后写入，登记入口仍保留通用骨架。
        entry, missing = super()._create_entry(values)
        if missing:
            return entry, missing
        entry["资格状态"] = entry["status"]
        return entry, []

    def create_entry(self, values):
        """通用登记入口同样守住同一火点+区段+时段的签到唯一性。"""
        with store.edit(self.MODULE):
            entry, missing = self._create_entry(values)
            if missing:
                return entry, missing
            slot = self.slot_taken(
                entry["关联火情"], entry["负责区段"], entry["接班时段"],
                exclude_id=entry["id"],
            )
            if slot is not None:
                store.rows(self.MODULE).remove(entry)
                raise DomainValidationError(
                    f"同一火点同一区段同一接班时段已允许 {slot['值守队伍']} 签到，"
                    f"{entry['值守队伍']} 不能重复登记该时段"
                )
            return entry, []

    def slot_taken(self, fire_point: str, section: str, shift: str,
                   exclude_order: str | None = None, exclude_id: int | None = None):
        """同一火点+区段+接班时段已被允许/待审核的签到资格占用。"""
        for row in store.rows(self.MODULE):
            if exclude_id is not None and row.get("id") == exclude_id:
                continue
            if exclude_order is not None and row.get("交接单号") == exclude_order:
                continue
            if (
                row.get("关联火情") == fire_point
                and row.get("负责区段") == section
                and row.get("接班时段") == shift
                and row.get("资格状态") in ("待审核", "已允许")
            ):
                return row
        return None

    def find_by_order(self, handover_no: str):
        return next(
            (row for row in store.rows(self.MODULE)
             if row.get("交接单号") == handover_no),
            None,
        )

    def run_action(self, entry_id: int, action: str):
        # 签到资格只能凭已领取的交接单申请，通用动作不得绕过同一时段唯一性校验。
        return None, (
            f"签到资格不支持通用动作「{action}」，请在换防办理中凭交接单申请现场签到资格"
        )

    def request_checkin(self, handover: dict, request_time: str, remark: str = ""):
        """凭已领取的换防交接单申请现场签到资格（幂等）。"""
        with store.edit(self.MODULE):
            existing = self.find_by_order(handover["交接单号"])
            if existing is not None:
                # 重试不重复领用同一时段：直接返回已有资格。
                return existing, (
                    f"该交接单已申请过签到资格（{existing['资格状态']}），"
                    "重试不会重复领用同一接班时段"
                )
            slot = self.slot_taken(
                handover["关联火情"], handover["负责区段"], handover["接班时段"],
            )
            if slot is not None:
                return None, (
                    f"同一火点同一区段同一接班时段已允许 {slot['值守队伍']} 签到，"
                    f"{handover['接班队伍']} 不能再领取该时段"
                )
            rows = store.rows(self.MODULE)
            entry = {"id": max((int(row.get("id", 0)) for row in rows), default=0) + 1}
            entry.update({
                "关联火情": handover["关联火情"],
                "负责区段": handover["负责区段"],
                "接班时段": handover["接班时段"],
                "值守队伍": handover["接班队伍"],
                "交接单号": handover["交接单号"],
                "申请时间": request_time,
                "资格状态": "已允许",
                "备注说明": remark or f"凭交接单 {handover['交接单号']} 领取的签到资格",
            })
            entry["status"] = "已允许"
            entry["pending"] = False
            entry["abnormal"] = False
            rows.append(entry)
            return entry, f"{handover['接班队伍']} 的现场签到资格已允许"
