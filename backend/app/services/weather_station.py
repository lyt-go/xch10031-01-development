"""气象站监测领域服务：字段、状态和动作来自业务配置，数据处理骨架由基类复用。"""
from __future__ import annotations

from app.services.base import BaseModuleService


class WeatherStationService(BaseModuleService):
    MODULE = "weather_station"
    ENTITY = "气象数据"
    OPERATION_TERM = "采集数据"
    ACTION_HOLD = None
    LIST_FIELDS = ["监测站点", "气温", "风速", "风向", "相对湿度", "降水量", "监测时间", "备注说明"]
    REQUIRED_FIELDS = ["监测站点", "气温", "风速"]
    STATUS_ORDER = ["已采集", "数据正常", "传感器故障", "已修复"]
    ACTION_RULES = {"采集数据": "数据正常", "记录正常": "传感器故障", "故障报修": "已修复", "修复确认": "已采集"}
    NEGATIVE_ACTIONS = []
