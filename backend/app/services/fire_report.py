"""火情报告领域服务：字段、状态和动作来自业务配置，数据处理骨架由基类复用。"""
from __future__ import annotations

from app.services.base import BaseModuleService


class FireReportService(BaseModuleService):
    MODULE = "fire_report"
    ENTITY = "火情档案"
    OPERATION_TERM = "接报登记"
    ACTION_HOLD = None
    LIST_FIELDS = ["发现时间", "火点位置", "火势描述", "过火面积", "蔓延方向", "报告人", "接报时间", "备注说明"]
    REQUIRED_FIELDS = ["发现时间", "火点位置", "火势描述"]
    STATUS_ORDER = ["新接报", "核实中", "已确认", "已排除", "误报"]
    ACTION_RULES = {"接报登记": "核实中", "派员核实": "已确认", "确认火情": "已排除", "排除火情": "误报"}
    NEGATIVE_ACTIONS = []
