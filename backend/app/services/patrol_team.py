"""巡护队伍领域服务：字段、状态和动作来自业务配置，数据处理骨架由基类复用。"""
from __future__ import annotations

from app.services.base import BaseModuleService


class PatrolTeamService(BaseModuleService):
    MODULE = "patrol_team"
    ENTITY = "队伍档案"
    OPERATION_TERM = "组建队伍"
    ACTION_HOLD = None
    LIST_FIELDS = ["队伍编号", "所属林区", "队伍人数", "装备情况", "通讯方式", "队长", "组建日期", "备注说明"]
    REQUIRED_FIELDS = ["队伍编号", "所属林区", "队伍人数"]
    STATUS_ORDER = ["待组建", "已组建", "执勤中", "休整中"]
    ACTION_RULES = {"组建队伍": "已组建", "安排执勤": "执勤中", "休整安排": "休整中", "解散队伍": "待组建"}
    NEGATIVE_ACTIONS = []
