"""装备使用领域服务：字段、状态和动作来自业务配置，数据处理骨架由基类复用。"""
from __future__ import annotations

from app.services.base import BaseModuleService


class EquipmentUseService(BaseModuleService):
    MODULE = "equipment_use"
    ENTITY = "装备档案"
    OPERATION_TERM = "领用登记"
    ACTION_HOLD = None
    LIST_FIELDS = ["装备名称", "装备类型", "存放地点", "使用状态", "保养日期", "责任人", "登记日期", "备注说明"]
    REQUIRED_FIELDS = ["装备名称", "装备类型", "存放地点"]
    STATUS_ORDER = ["待机", "使用中", "保养中", "维修中", "已报废"]
    ACTION_RULES = {"领用登记": "待机", "归还登记": "使用中", "保养记录": "保养中", "报废处置": "维修中"}
    NEGATIVE_ACTIONS = []
