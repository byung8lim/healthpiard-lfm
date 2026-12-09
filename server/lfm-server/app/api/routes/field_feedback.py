"""현장 피드백 맹검 API; Phase 2 §2.6/§9.2, 쟁점-02, P1/P6."""
from fastapi import APIRouter, HTTPException, Request, Depends
from pydantic import BaseModel
from app.api.middleware.capability import require_capability
from app.field_feedback import service
from app.field_feedback.feedback_loop import FeedbackLoopService

router = APIRouter(prefix="/admin-api/field-feedback")

class VerificationBody(BaseModel):
    verified_class: str | None = None
    decision: str

class RetrainingCandidateBody(BaseModel):
    target_class_id: str
    approval_event_id: str

@router.get("/{event_id}/for-verification")
def for_verification(event_id: str, request: Request, actor: str = Depends(require_capability("field_feedback.for_verification"))):
    try:
        return service.get_for_verification(request.app.state.services["session"], event_id, actor)
    except ValueError as exc:
        raise HTTPException(404, str(exc)) from exc

@router.get("/{event_id}/full-view")
def full_view(event_id: str, request: Request, actor: str = Depends(require_capability("field_feedback.full_view"))):
    try:
        return service.get_full_view(request.app.state.services["session"], event_id, actor, request.app.state.services.get("roles", {}).get(actor, set()))
    except PermissionError as exc:
        raise HTTPException(403, str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(404, str(exc)) from exc

@router.post("/{event_id}/blind-verifications")
def blind_verification(event_id: str, body: VerificationBody, request: Request, actor: str = Depends(require_capability("field_feedback.blind_verification_submit"))):
    try:
        return {"verification_id": service.submit_blind_verification(request.app.state.services["session"], event_id, actor, body.verified_class, body.decision)}
    except ValueError as exc:
        raise HTTPException(400, str(exc)) from exc

@router.post("/{event_id}/retraining-candidates", status_code=201)
def retraining_candidate(event_id: str, body: RetrainingCandidateBody, request: Request, actor: str = Depends(require_capability("field_feedback.blind_verification_submit"))):
    try:
        result = FeedbackLoopService(request.app.state.services["session"], request.app.state.services.get("storage")).convert_to_loading_candidate(event_id, body.target_class_id, body.approval_event_id)
        return result
    except LookupError as exc:
        raise HTTPException(404, str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(422, str(exc)) from exc
