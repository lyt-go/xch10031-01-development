"""灾后恢复领域服务：字段、状态和动作来自业务配置，数据处理骨架由基类复用。"""
from __future__ import annotations

from app.services.base import BaseModuleService


class RehabPlanService(BaseModuleService):
    MODULE = "rehab_plan"
    ENTITY = "恢复方案"
    OPERATION_TERM = "制定方案"
    ACTION_HOLD = None
    LIST_FIELDS = ["关联火情", "恢复区域", "恢复措施", "恢复周期", "投入资金", "负责人", "制定日期", "备注说明"]
    REQUIRED_FIELDS = ["关联火情", "恢复区域", "恢复措施"]
    STATUS_ORDER = ["待制定", "已制定", "实施中", "已完成", "已评估"]
    ACTION_RULES = {"制定方案": "已制定", "审批通过": "实施中", "开始实施": "已完成", "完成评估": "已评估"}
    NEGATIVE_ACTIONS = []
