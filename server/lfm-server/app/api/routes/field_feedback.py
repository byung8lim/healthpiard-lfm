"""현장 피드백 맹검 API; Phase 2 §2.6/§9.2, 쟁점-02, P1/P6."""
from fastapi import APIRouter, HTTPException, Request, Depends
from pydantic import BaseModel
from app.api.middleware.auth import principal
from app.field_feedback import service
router = APIRouter(prefix="/admin-api/field-feedback")
class VerificationBody(BaseModel):
    verified_class: str | None = None
    decision: str
@router.get("/{event_id}/for-verification")
def for_verification(event_id: str, request: Request, actor: str = Depends(principal)):
    try: return service.get_for_verification(request.app.state.services["session"], event_id, actor)
    except ValueError as exc: raise HTTPException(404, str(exc)) from exc
@router.get("/{event_id}/full-view")
def full_view(event_id: str, request: Request, actor: str = Depends(principal)):
    try: return service.get_full_view(request.app.state.services["session"], event_id, actor, request.app.state.services.get("roles", {}).get(actor, set()))
    except PermissionError as exc: raise HTTPException(403, str(exc)) from exc
    except ValueError as exc: raise HTTPException(404, str(exc)) from exc
@router.post("/{event_id}/blind-verifications")
def blind_verification(event_id: str, body: VerificationBody, request: Request, actor: str = Depends(principal)):
    try: return {"verification_id": service.submit_blind_verification(request.app.state.services["session"], event_id, actor, body.verified_class, body.decision)}
    except ValueError as exc: raise HTTPException(400, str(exc)) from exc
