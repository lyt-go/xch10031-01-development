"""值守记录领域服务：字段、状态和动作来自业务配置，数据处理骨架由基类复用。"""
from __future__ import annotations

from app.services.base import BaseModuleService


class DutyWatchService(BaseModuleService):
    MODULE = "duty_watch"
    ENTITY = "值班日志"
    OPERATION_TERM = "开始值班"
    ACTION_HOLD = None
    LIST_FIELDS = ["值班人员", "值守塔台", "班次时段", "能见度", "异常情况", "接班人员", "值班日期", "备注说明"]
    REQUIRED_FIELDS = ["值班人员", "值守塔台", "班次时段"]
    STATUS_ORDER = ["值班中", "正常", "发现烟点", "发现火情", "已交班"]
    ACTION_RULES = {"开始值班": "正常", "记录正常": "发现烟点", "报告烟点": "发现火情", "报告火情": "已交班"}
    NEGATIVE_ACTIONS = []
