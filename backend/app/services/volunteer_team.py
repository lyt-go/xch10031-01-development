"""志愿者队伍领域服务：字段、状态和动作来自业务配置，数据处理骨架由基类复用。"""
from __future__ import annotations

from app.services.base import BaseModuleService


class VolunteerTeamService(BaseModuleService):
    MODULE = "volunteer_team"
    ENTITY = "志愿档案"
    OPERATION_TERM = "登记注册"
    ACTION_HOLD = None
    LIST_FIELDS = ["队伍名称", "负责人", "队伍人数", "服务区域", "服务内容", "注册日期", "活动次数", "备注说明"]
    REQUIRED_FIELDS = ["队伍名称", "负责人", "队伍人数"]
    STATUS_ORDER = ["待认证", "已认证", "活跃中", "休眠中"]
    ACTION_RULES = {"登记注册": "已认证", "认证通过": "活跃中", "激活队伍": "休眠中", "休眠处理": "待认证"}
    NEGATIVE_ACTIONS = []
