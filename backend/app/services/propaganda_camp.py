"""宣传行动领域服务：字段、状态和动作来自业务配置，数据处理骨架由基类复用。"""
from __future__ import annotations

from app.services.base import BaseModuleService


class PropagandaCampService(BaseModuleService):
    MODULE = "propaganda_camp"
    ENTITY = "宣传活动"
    OPERATION_TERM = "策划方案"
    ACTION_HOLD = None
    LIST_FIELDS = ["活动主题", "宣传方式", "覆盖村组", "参与人数", "宣传材料", "负责人", "活动日期", "备注说明"]
    REQUIRED_FIELDS = ["活动主题", "宣传方式", "覆盖村组"]
    STATUS_ORDER = ["策划中", "已准备", "已开展", "已总结", "已取消"]
    ACTION_RULES = {"策划方案": "已准备", "准备材料": "已开展", "开展宣传": "已总结", "总结归档": "已取消"}
    NEGATIVE_ACTIONS = []
