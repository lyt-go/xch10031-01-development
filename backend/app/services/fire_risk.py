"""火险等级领域服务：字段、状态和动作来自业务配置，数据处理骨架由基类复用。"""
from __future__ import annotations

from app.services.base import BaseModuleService


class FireRiskService(BaseModuleService):
    MODULE = "fire_risk"
    ENTITY = "等级评估"
    OPERATION_TERM = "开始评估"
    ACTION_HOLD = None
    LIST_FIELDS = ["评估区域", "气象因素", "植被干燥度", "人为活动", "火险指数", "评估人", "评估日期", "备注说明"]
    REQUIRED_FIELDS = ["评估区域", "气象因素", "植被干燥度"]
    STATUS_ORDER = ["待评估", "已评估", "低风险", "中风险", "高风险"]
    ACTION_RULES = {"开始评估": "已评估", "评定等级": "低风险", "升级等级": "中风险", "降级预警": "高风险"}
    NEGATIVE_ACTIONS = []
