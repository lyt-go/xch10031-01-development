"""违规记录领域服务：字段、状态和动作来自业务配置，数据处理骨架由基类复用。"""
from __future__ import annotations

from app.services.base import BaseModuleService


class ViolateRecordService(BaseModuleService):
    MODULE = "violate_record"
    ENTITY = "查处档案"
    OPERATION_TERM = "立案查处"
    ACTION_HOLD = None
    LIST_FIELDS = ["违规行为", "违规地点", "违规人员", "处罚方式", "处罚金额", "执法人员", "查处日期", "备注说明"]
    REQUIRED_FIELDS = ["违规行为", "违规地点", "违规人员"]
    STATUS_ORDER = ["待查处", "已查处", "已处罚", "已结案", "复议中"]
    ACTION_RULES = {"立案查处": "已查处", "下达处罚": "已处罚", "结案归档": "已结案", "复议处理": "复议中"}
    NEGATIVE_ACTIONS = []
