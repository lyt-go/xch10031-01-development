"""现场检查领域服务。

换防场景下现场检查可能横跨交接时点：前队开始的检查在交接后仍由前队负责，
检查号与负责队伍始终留在创建它的队伍名下，后队不得顶替，也不能把同区段
同时段再登记成自己的完整检查。
"""
from __future__ import annotations

from datetime import datetime

from app.services.base import BaseModuleService, DomainValidationError
from app.store import store


def parse_clock(value: str) -> datetime | None:
    """把 'YYYY-MM-DD HH:MM' 或 'HH:MM' 解析成可比较的时间。"""
    text = str(value or "").strip()
    if not text:
        return None
    for pattern in ("%Y-%m-%d %H:%M", "%Y-%m-%d %H:%M:%S", "%H:%M"):
        try:
            return datetime.strptime(text, pattern)
        except ValueError:
            continue
    return None


def time_overlaps(start_a: str, end_a: str, start_b: str, end_b: str) -> bool:
    """两个时间段是否重叠；任一侧缺少可解析时间时退回字符串包含判断。"""
    sa, ea = parse_clock(start_a), parse_clock(end_a)
    sb, eb = parse_clock(start_b), parse_clock(end_b)
    if None in (sa, ea, sb, eb):
        span_a = f"{start_a}~{end_a}"
        span_b = f"{start_b}~{end_b}"
        return start_b in span_a or start_a in span_b
    return sa < eb and sb < ea


class SiteInspectionService(BaseModuleService):
    MODULE = "site_inspection"
    ENTITY = "现场检查"
    OPERATION_TERM = "开始检查"
    ACTION_HOLD = None
    LIST_FIELDS = [
        "检查编号", "关联火情", "负责区段", "负责队伍", "检查负责人",
        "开始时间", "计划结束", "实际结束", "检查结果", "备注说明",
    ]
    REQUIRED_FIELDS = ["检查编号", "关联火情", "负责区段", "负责队伍", "检查负责人", "开始时间", "计划结束"]
    STATUS_ORDER = ["检查中", "已完成"]
    ACTION_RULES = {"开始检查": "检查中"}
    NEGATIVE_ACTIONS = []

    def create_entry(self, values):
        with store.edit(self.MODULE):
            entry, errors = self._create_entry(values)
            if errors:
                return entry, errors
            # 同一火点同一区段，重叠时段只能有一支队伍登记现场检查。
            clash = self.find_overlap(
                entry["关联火情"], entry["负责区段"],
                entry["开始时间"], entry["计划结束"],
                exclude_id=entry["id"],
            )
            if clash is not None:
                store.rows(self.MODULE).remove(entry)
                raise DomainValidationError(
                    f"该时段与现场检查 {clash['检查编号']}（{clash['负责队伍']}）重叠，"
                    "同一区段同一时段不能重复登记检查"
                )
            return entry, []

    def run_action(self, entry_id: int, action: str):
        # 检查只能在登记时进入「检查中」，由原负责队伍补报后进入「已完成」；
        # 通用动作不得把已完成的检查重新打开，避免检查结果丢在交班之间。
        return None, (
            f"现场检查不支持通用动作「{action}」，补报结果请使用换防办理的旧检查补报流程"
        )

    def find_overlap(self, fire_point: str, section: str, start: str, end: str,
                     exclude_id: int | None = None):
        for row in store.rows(self.MODULE):
            if exclude_id is not None and row["id"] == exclude_id:
                continue
            if row.get("关联火情") != fire_point or row.get("负责区段") != section:
                continue
            row_end = row.get("实际结束") or row.get("计划结束") or ""
            if time_overlaps(start, end, row.get("开始时间", ""), row_end):
                return row
        return None

    def open_for(self, fire_point: str, section: str):
        """某火点某区段尚未交回（检查中）的旧检查。"""
        return [
            row for row in store.rows(self.MODULE)
            if row.get("关联火情") == fire_point
            and row.get("负责区段") == section
            and row.get("status") == "检查中"
        ]

    def supplement_finish(self, inspection_id: int, team: str, signer: str,
                          finish_time: str, result: str):
        """前队补报完成跨交接的旧检查。

        - 只有检查记录归属的负责队伍能签完检查结果；
        - 结束时间不得早于开始时间；
        - 补报后的完整时段仍不得与同区段其他检查重叠。
        """
        with store.edit(self.MODULE):
            entry = store.find(self.MODULE, inspection_id)
            if entry is None:
                return None, f"现场检查 {inspection_id} 不存在或已归档"
            if entry.get("负责队伍") != team:
                return None, (
                    f"检查 {entry['检查编号']} 归属 {entry['负责队伍']}，"
                    f"{team} 无权代签；未交回的旧检查须由原负责队伍签完结果"
                )
            if entry.get("status") == "已完成":
                return entry, f"检查 {entry['检查编号']} 已完成，无需重复补报"
            if not str(signer or "").strip():
                return None, "缺少能签完检查结果的检查负责人"
            end_at = parse_clock(finish_time)
            start_at = parse_clock(entry.get("开始时间", ""))
            if end_at is None:
                return None, "补报结束时间格式无法识别"
            if start_at is not None and end_at < start_at:
                return None, "检查结束时间不能早于开始时间"
            clash = self.find_overlap(
                entry["关联火情"], entry["负责区段"],
                entry["开始时间"], finish_time, exclude_id=entry["id"],
            )
            if clash is not None:
                return None, (
                    f"补报时段与现场检查 {clash['检查编号']}（{clash['负责队伍']}）重叠，"
                    "跨交接的15分钟不能让两队各自登记为完整检查"
                )
            entry["实际结束"] = finish_time
            entry["检查结果"] = result
            entry["检查负责人"] = signer
            entry["status"] = "已完成"
            entry["pending"] = False
            entry["abnormal"] = False
            return entry, f"现场检查 {entry['检查编号']} 已由 {team} 补报完成"
