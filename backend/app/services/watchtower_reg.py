"""瞭望塔登记领域服务：字段、状态和动作来自业务配置，数据处理骨架由基类复用。"""
from __future__ import annotations

from app.services.base import BaseModuleService


class WatchtowerRegService(BaseModuleService):
    MODULE = "watchtower_reg"
    ENTITY = "塔台档案"
    OPERATION_TERM = "登记启用"
    ACTION_HOLD = None
    LIST_FIELDS = ["塔台编号", "所在林区", "经纬坐标", "海拔", "视野范围", "值守人员", "建成日期", "备注说明"]
    REQUIRED_FIELDS = ["塔台编号", "所在林区", "经纬坐标"]
    STATUS_ORDER = ["待启用", "值守中", "设备维修", "已停用"]
    ACTION_RULES = {"登记启用": "值守中", "安排值守": "设备维修", "报修登记": "已停用", "停止使用": "待启用"}
    NEGATIVE_ACTIONS = []
