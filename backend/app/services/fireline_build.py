"""隔离带开设领域服务：字段、状态和动作来自业务配置，数据处理骨架由基类复用。"""
from __future__ import annotations

from app.services.base import BaseModuleService


class FirelineBuildService(BaseModuleService):
    MODULE = "fireline_build"
    ENTITY = "开设记录"
    OPERATION_TERM = "下达开设"
    ACTION_HOLD = None
    LIST_FIELDS = ["关联火情", "开设位置", "隔离带宽度", "开设长度", "作业队伍", "完成时间", "现场指挥", "备注说明"]
    REQUIRED_FIELDS = ["关联火情", "开设位置", "隔离带宽度"]
    STATUS_ORDER = ["待开设", "开设中", "已开设", "需加宽"]
    ACTION_RULES = {"下达开设": "开设中", "施工登记": "已开设", "完成开设": "需加宽", "加宽作业": "待开设"}
    NEGATIVE_ACTIONS = []
