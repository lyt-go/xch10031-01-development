"""换防办理工作流路由：交接单下达/领取/查回、签到资格、旧检查补报与交接复核。

通用资源路由仍负责三个模块的列表、详情和导出；本路由只承载跨模块的
状态流转，业务判断全部在 ReliefHandoverService 内完成，路由层不做判断。
"""
from __future__ import annotations

from fastapi import APIRouter

from app.schemas import (
    ActionResult,
    CheckinRequestPayload,
    ClaimPayload,
    HandoverIssuePayload,
    InspectionSupplementPayload,
)
from app.services.base import DomainValidationError
from app.services.relief_handover import ReliefHandoverService

router = APIRouter(prefix="/api/relief", tags=["换防办理"])

service = ReliefHandoverService()


@router.post("/handovers", response_model=ActionResult)
def issue_handover(payload: HandoverIssuePayload) -> ActionResult:
    """指挥席下达换防交接单。"""
    try:
        entry, message = service.issue_handover(payload.values)
    except DomainValidationError as exc:
        return ActionResult(ok=False, message=str(exc))
    return ActionResult(ok=entry is not None, message=message, entry=entry)


@router.post("/handovers/{handover_id}/claim", response_model=ActionResult)
def claim_handover(handover_id: int, payload: ClaimPayload) -> ActionResult:
    """接班巡护队领取交接单；同一队伍重试幂等，不重复领用。"""
    entry, message = service.claim_handover(handover_id, payload.team.strip(), payload.claim_time)
    return ActionResult(ok=entry is not None, message=message, entry=entry)


@router.get("/handovers/{handover_id}/claim", response_model=ActionResult)
def query_claim(handover_id: int, team: str) -> ActionResult:
    """领取失败后查回是否已接手（只读）。"""
    entry, message = service.query_claim(handover_id, team.strip())
    return ActionResult(ok=entry is not None, message=message, entry=entry)


@router.post("/handovers/{handover_id}/checkin", response_model=ActionResult)
def request_checkin(handover_id: int, payload: CheckinRequestPayload) -> ActionResult:
    """后队从巡护队伍工作台凭已领取的交接单申请现场签到资格。"""
    entry, message = service.request_checkin(
        handover_id, payload.request_time, payload.remark or "",
    )
    return ActionResult(ok=entry is not None, message=message, entry=entry)


@router.post("/handovers/{handover_id}/inspections/supplement", response_model=ActionResult)
def supplement_inspection(handover_id: int, payload: InspectionSupplementPayload) -> ActionResult:
    """前队用旧检查号补报跨交接的现场检查结果。"""
    entry, message = service.supplement_inspection(
        handover_id,
        payload.inspection_id,
        payload.team.strip(),
        payload.signer.strip(),
        payload.finish_time.strip(),
        payload.result.strip(),
    )
    return ActionResult(ok=entry is not None, message=message, entry=entry)


@router.get("/handovers/{handover_id}/review")
def review_handover(handover_id: int) -> dict:
    """交接复核：09:40–10:15 的检查归属、时段占用与实际分工。"""
    snapshot, message = service.review(handover_id)
    if snapshot is None:
        return {"ok": False, "message": message}
    return {"ok": True, "message": message, **snapshot}


@router.post("/handovers/{handover_id}/complete", response_model=ActionResult)
def complete_handover(handover_id: int) -> ActionResult:
    """复核通过后确认换防完成。"""
    entry, message = service.complete_handover(handover_id)
    return ActionResult(ok=entry is not None, message=message, entry=entry)
