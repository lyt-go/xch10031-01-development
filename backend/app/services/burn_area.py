"""过火评估领域服务：字段、状态和动作来自业务配置，数据处理骨架由基类复用。"""
from __future__ import annotations

from app.services.base import BaseModuleService


class BurnAreaService(BaseModuleService):
    MODULE = "burn_area"
    ENTITY = "评估档案"
    OPERATION_TERM = "开始评估"
    ACTION_HOLD = None
    LIST_FIELDS = ["关联火情", "过火面积", "林木损失", "经济损失", "生态影响", "评估人", "评估日期", "备注说明"]
    REQUIRED_FIELDS = ["关联火情", "过火面积", "林木损失"]
    STATUS_ORDER = ["待评估", "评估中", "已完成", "需复评"]
    ACTION_RULES = {"开始评估": "评估中", "完成评估": "已完成", "申请复评": "需复评", "复评确认": "待评估"}
    NEGATIVE_ACTIONS = []
