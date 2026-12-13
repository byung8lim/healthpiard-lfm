"""현장 피드백 맹검 API; Phase 2 §2.6/§9.2, 쟁점-02, P1/P6."""
from fastapi import APIRouter, HTTPException, Request, Depends
from pydantic import BaseModel
from sqlalchemy import text
from sqlalchemy.exc import OperationalError
from app.api.middleware.auth import principal
from app.api.middleware.capability import require_capability
from app.db.transactions import transaction
from app.field_feedback import service
from app.field_feedback.feedback_loop import FeedbackLoopService
router = APIRouter(prefix="/admin-api/field-feedback")


def _engine(r):
    e = r.app.state.services.get("engine")
    if not e:
        raise HTTPException(503, "database unavailable")
    return e


@router.get("")
def list_field_feedback(request: Request, retention_state: str = "", actor: str = Depends(principal)):
    with transaction(_engine(request)) as session:
        params: dict = {}
        where = "WHERE 1=1"
        if retention_state:
            where += " AND ffe.retention_state = :rs"
            params["rs"] = retention_state
        rows = session.execute(text(
            "SELECT ffe.event_id, ffe.release_id, ffe.predicted_class_version_id,"
            " ffe.retention_state, ffe.input_sha256, ffe.golden_item_id"
            " FROM field_feedback_event ffe"
            f" {where}"
            " ORDER BY ffe.event_id DESC LIMIT 200"
        ), params).mappings().all()
        return {"items": [dict(r) for r in rows]}


def verification_request(request, actor, event_id, capability, operation):
    services = request.app.state.services
    require_capability(actor, capability, services, {"event_id": event_id})
    if (engine := services.get("engine")) is None:
        raise HTTPException(503, "feedback database unavailable")
    try:
        with transaction(engine) as session:
            try:
                return operation(session)
            except (PermissionError, ValueError) as exc:
                denied = exc
    except OperationalError as exc:
        raise HTTPException(503, "feedback database unavailable") from exc
    raise HTTPException(403 if isinstance(denied, PermissionError) else 400, str(denied)) from denied


class VerificationBody(BaseModel):
    verified_class: str | None = None
    decision: str
class RetrainingCandidateBody(BaseModel):
    target_class_id: str
    approval_event_id: str
@router.get("/{event_id}/for-verification")
def for_verification(event_id: str, request: Request, actor: str = Depends(principal)):
    return verification_request(request, actor, event_id, "field_feedback.for_verification",
                                lambda session: service.get_for_verification(session, event_id, actor))
@router.get("/{event_id}/full-view")
def full_view(event_id: str, request: Request, actor: str = Depends(principal)):
    return verification_request(request, actor, event_id, "field_feedback.full_view",
                                lambda session: service.get_full_view(session, event_id, actor, {"quality_owner"}))
@router.post("/{event_id}/blind-verifications")
def blind_verification(event_id: str, body: VerificationBody, request: Request, actor: str = Depends(principal)):
    verification_id = verification_request(
        request, actor, event_id, "field_feedback.blind_verification_submit",
        lambda session: service.submit_blind_verification(session, event_id, actor, body.verified_class, body.decision),
    )
    return {"verification_id": verification_id}
@router.post("/{event_id}/retraining-candidates", status_code=201)
def retraining_candidate(event_id:str,body:RetrainingCandidateBody,request:Request,actor:str=Depends(principal)):
    try:
        result=FeedbackLoopService(request.app.state.services["session"],request.app.state.services.get("storage")).convert_to_loading_candidate(event_id,body.target_class_id,body.approval_event_id)
        return result
    except LookupError as exc: raise HTTPException(404,str(exc)) from exc
    except ValueError as exc: raise HTTPException(422,str(exc)) from exc
