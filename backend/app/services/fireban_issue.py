"""禁火令发布领域服务：字段、状态和动作来自业务配置，数据处理骨架由基类复用。"""
from __future__ import annotations

from app.services.base import BaseModuleService


class FirebanIssueService(BaseModuleService):
    MODULE = "fireban_issue"
    ENTITY = "禁火令"
    OPERATION_TERM = "草拟文稿"
    ACTION_HOLD = None
    LIST_FIELDS = ["令号", "发布区域", "禁止行为", "生效时间", "截止时间", "发布机关", "签发人", "备注说明"]
    REQUIRED_FIELDS = ["令号", "发布区域", "禁止行为"]
    STATUS_ORDER = ["草拟中", "已签发", "已发布", "已解除", "已延期"]
    ACTION_RULES = {"草拟文稿": "已签发", "签发下令": "已发布", "发布执行": "已解除", "解除命令": "已延期"}
    NEGATIVE_ACTIONS = []
