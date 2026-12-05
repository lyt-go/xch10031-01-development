"""换防交接领域服务：扑救调度缺少的、能由接班队领取的换防交接视图。

工作流：
  指挥席下达交接单（待领取）→ 接班巡护队领取（已领取，幂等可查回）
  → 后队凭单申请现场签到资格 → 后队用自己的报到入口办理下一时段；
  前队未交回的旧检查继续挂在前队名下，由前队补报结果后才完成交接。

不变量：
- 只有已到场（调度指令「已到达」）的队伍才能被安排换防；
- 同一火点同一区段同一接班时段，只能有一支被允许签到的值守队；
- 领取动作对同一队伍幂等，被别的队伍领走时返回失败且不覆盖；
- 前队已完成的报到、区段和检查记录始终留在原队名下。
"""
from __future__ import annotations

from app.services.base import BaseModuleService, DomainValidationError
from app.services.duty_checkin import DutyCheckinService
from app.services.site_inspection import SiteInspectionService
from app.store import store


class ReliefHandoverService(BaseModuleService):
    MODULE = "relief_handover"
    ENTITY = "换防交接单"
    OPERATION_TERM = "下达交接"
    ACTION_HOLD = None
    LIST_FIELDS = [
        "交接单号", "关联火情", "负责区段", "交班队伍", "接班队伍",
        "接班时段", "下达时间", "领取时间", "未交回检查", "交接状态", "备注说明",
    ]
    REQUIRED_FIELDS = [
        "交接单号", "关联火情", "负责区段", "交班队伍", "接班队伍", "接班时段", "下达时间",
    ]
    STATUS_ORDER = ["待领取", "已领取", "已完成"]
    ACTION_RULES = {"下达交接": "待领取", "确认完成": "已完成"}
    NEGATIVE_ACTIONS = []

    def _create_entry(self, values):
        entry, missing = super()._create_entry(values)
        if missing:
            return entry, missing
        entry["交接状态"] = entry["status"]
        entry["领取时间"] = values.get("领取时间") or ""
        entry["未交回检查"] = values.get("未交回检查") or ""
        return entry, []

    def create_entry(self, values: dict):
        # 通用登记入口与换防工作流共用同一套下达校验，避免绕过到场/时段规则。
        try:
            return self.issue_handover(values)
        except DomainValidationError as exc:
            return None, [str(exc)]

    def run_action(self, entry_id: int, action: str):
        # 交接单的状态只能经工作流流转（领取/签到/复核/完成），通用动作不得绕过校验。
        return None, (
            f"换防交接单不支持通用动作「{action}」，请使用换防办理的领取、签到资格、"
            "交接复核与确认完成流程"
        )

    # ----- 指挥席：下达换防交接单 -----
    def issue_handover(self, values: dict):
        with store.edit(self.MODULE):
            entry, missing = self._create_entry(values)
            if missing:
                return None, f"缺少必填字段：{'、'.join(missing)}"
            rows = store.rows(self.MODULE)

            # 已到场校验：交班队伍与接班队伍都要能在调度指令里查到「已到达」。
            dispatch_rows = store.rows("dispatch_order")
            arrived_teams = {
                row.get("调度队伍")
                for row in dispatch_rows if row.get("status") == "已到达"
            }
            not_arrived = [
                team for team in (entry["交班队伍"], entry["接班队伍"])
                if arrived_teams and team not in arrived_teams
            ]
            if arrived_teams and not_arrived:
                rows.remove(entry)
                raise DomainValidationError(
                    f"{'、'.join(not_arrived)} 尚未到场（调度指令未确认到达），不能安排换防"
                )

            # 同一区段同一接班时段不允许重复下达待领取/已领取的交接单。
            for row in rows:
                if row["id"] == entry["id"]:
                    continue
                if (
                    row.get("关联火情") == entry["关联火情"]
                    and row.get("负责区段") == entry["负责区段"]
                    and row.get("接班时段") == entry["接班时段"]
                    and row.get("交接状态") in ("待领取", "已领取")
                ):
                    rows.remove(entry)
                    raise DomainValidationError(
                        f"该接班时段已有交接单 {row['交接单号']}（{row['交接状态']}），"
                        "同一时段不能重复安排换防"
                    )

            # 把前队尚未交回的现场检查挂到交接单上，随单移交给后队知悉，
            # 但检查归属仍在前队。
            inspections = SiteInspectionService().open_for(
                entry["关联火情"], entry["负责区段"],
            )
            entry["未交回检查"] = "、".join(
                f"{item['检查编号']}（{item['负责队伍']}，{item['开始时间']}起）"
                for item in inspections
            ) or "无"
            return entry, "换防交接单已下达，等待接班队伍领取"

    # ----- 接班队：领取交接单（幂等，可查回） -----
    def claim_handover(self, handover_id: int, team: str, claim_time: str):
        with store.edit(self.MODULE):
            entry = store.find(self.MODULE, handover_id)
            if entry is None:
                return None, f"换防交接单 {handover_id} 不存在或已归档"
            if entry.get("接班队伍") != team:
                return None, (
                    f"交接单 {entry['交接单号']} 指定接班队伍为 {entry['接班队伍']}，"
                    f"{team} 无权领取"
                )
            if entry.get("交接状态") == "已领取":
                # 领取失败后查回：同一队伍重试直接确认已接手，不重复领用。
                return entry, f"交接单 {entry['交接单号']} 已由 {team} 领取，可直接查回接手状态"
            entry["交接状态"] = "已领取"
            entry["status"] = "已领取"
            entry["pending"] = False
            entry["abnormal"] = False
            entry["领取时间"] = claim_time
            return entry, f"{team} 已领取交接单 {entry['交接单号']}"

    def query_claim(self, handover_id: int, team: str):
        """领取失败后查回是否已接手：只读，不改变任何状态。"""
        entry = store.find(self.MODULE, handover_id)
        if entry is None:
            return None, f"换防交接单 {handover_id} 不存在或已归档"
        if entry.get("接班队伍") != team:
            return None, f"交接单 {entry['交接单号']} 不属于 {team}"
        if entry.get("交接状态") == "已领取":
            return entry, f"查回结果：{team} 已接手交接单 {entry['交接单号']}，无需重复领取"
        return entry, f"查回结果：交接单 {entry['交接单号']} 仍为{entry['交接状态']}，可以领取"

    # ----- 后队：凭单申请现场签到资格 -----
    def request_checkin(self, handover_id: int, request_time: str, remark: str = ""):
        handover = store.find(self.MODULE, handover_id)
        if handover is None:
            return None, f"换防交接单 {handover_id} 不存在或已归档"
        if handover.get("交接状态") != "已领取":
            return None, f"交接单 {handover['交接单号']} 尚未领取，不能申请签到资格"
        return DutyCheckinService().request_checkin(handover, request_time, remark)

    # ----- 前队：补报跨交接的旧检查 -----
    def supplement_inspection(self, handover_id: int, inspection_id: int,
                              team: str, signer: str, finish_time: str, result: str):
        handover = store.find(self.MODULE, handover_id)
        if handover is None:
            return None, f"换防交接单 {handover_id} 不存在或已归档"
        inspection = store.find("site_inspection", inspection_id)
        if inspection is None:
            return None, f"现场检查 {inspection_id} 不存在或已归档"
        if team != handover.get("交班队伍"):
            return None, (
                f"只有交班队伍 {handover.get('交班队伍')} 能补报旧检查，"
                f"{team} 无权在该交接单上代签"
            )
        if inspection.get("负责队伍") != handover.get("交班队伍"):
            return None, (
                f"检查 {inspection.get('检查编号')} 不属于交班队伍 "
                f"{handover.get('交班队伍')}，不能借交接单补报"
            )
        return SiteInspectionService().supplement_finish(
            inspection_id, team, signer, finish_time, result,
        )

    # ----- 交接复核：09:40–10:15 的检查与实际分工 -----
    def review(self, handover_id: int):
        handover = store.find(self.MODULE, handover_id)
        if handover is None:
            return None, f"换防交接单 {handover_id} 不存在或已归档"
        fire_point = handover["关联火情"]
        section = handover["负责区段"]

        inspections = [
            row for row in store.rows("site_inspection")
            if row.get("关联火情") == fire_point and row.get("负责区段") == section
        ]
        checkins = [
            row for row in store.rows("duty_checkin")
            if row.get("关联火情") == fire_point and row.get("负责区段") == section
        ]
        open_inspections = [
            row for row in inspections if row.get("status") == "检查中"
        ]

        # 复核项 1：跨 10:00 的检查只有一条且归前队。
        inspection_owners = sorted({row.get("负责队伍") for row in inspections})
        overlap_guarded = len(inspection_owners) <= 1 or all(
            row.get("status") == "已完成" for row in inspections
        )
        # 复核项 2：同一接班时段只有一支被允许签到的队伍。
        allowed = [row for row in checkins if row.get("资格状态") == "已允许"]
        slot_unique = len({
            (row.get("接班时段"), row.get("值守队伍")) for row in allowed
        }) == len(allowed) and len(allowed) <= 1

        checks = [
            {
                "item": "交接单领取",
                "pass": handover.get("交接状态") in ("已领取", "已完成"),
                "detail": f"{handover.get('接班队伍')}，状态：{handover.get('交接状态')}",
            },
            {
                "item": "旧检查归属",
                "pass": all(
                    row.get("负责队伍") == handover.get("交班队伍")
                    for row in inspections
                ) and bool(inspections),
                "detail": "、".join(
                    f"{row.get('检查编号')}→{row.get('负责队伍')}" for row in inspections
                ) or "该区段暂无现场检查",
            },
            {
                "item": "跨时段检查不重复登记",
                "pass": overlap_guarded,
                "detail": f"涉及队伍：{'、'.join(inspection_owners) or '无'}",
            },
            {
                "item": "未交回检查仍有负责人可签结果",
                "pass": all(row.get("检查负责人") for row in open_inspections),
                "detail": "、".join(
                    f"{row.get('检查编号')}（负责人 {row.get('检查负责人')}）"
                    for row in open_inspections
                ) or "旧检查均已交回",
            },
            {
                "item": "接班时段签到资格唯一",
                "pass": slot_unique,
                "detail": "、".join(
                    f"{row.get('接班时段')}→{row.get('值守队伍')}" for row in allowed
                ) or "尚无被允许的签到资格",
            },
        ]

        can_complete = (
            handover.get("交接状态") == "已领取"
            and not open_inspections
            and all(item["pass"] for item in checks)
        )
        return {
            "handover": handover,
            "inspections": inspections,
            "checkins": checkins,
            "open_inspections": open_inspections,
            "checks": checks,
            "can_complete": can_complete,
        }, "复核完成"

    def complete_handover(self, handover_id: int):
        snapshot, message = self.review(handover_id)
        if snapshot is None:
            return None, message
        if not snapshot["can_complete"]:
            failed = [item["item"] for item in snapshot["checks"] if not item["pass"]]
            reason = f"未通过：{'、'.join(failed)}" if failed else "仍有未交回的现场检查"
            return None, f"交接单还不能确认完成，{reason}"
        with store.edit(self.MODULE):
            entry = store.find(self.MODULE, handover_id)
            entry["交接状态"] = "已完成"
            entry["status"] = "已完成"
            entry["pending"] = False
            entry["abnormal"] = False
            return entry, f"交接单 {entry['交接单号']} 已完成，分工与检查记录复核通过"
