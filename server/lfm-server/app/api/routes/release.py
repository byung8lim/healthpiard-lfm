"""릴리스 build/approval/activation API; Phase 2 §2.6/§3.3, P1/P2/P8."""
from fastapi import APIRouter, HTTPException, Request, Depends
from pydantic import BaseModel
from app.api.middleware.capability import capability_principal, require_capability
from app.release import service
router = APIRouter(prefix="/admin-api/releases")
class BuildRequest(BaseModel):
    training_run_id: str; golden_version_id: str; device_matrix_version_id: int; artifact_hash: str; preprocess_contract_hash: str; label_map_hash: str
class ApprovalRequest(BaseModel):
    decision: str; reason: str; exception_scope: dict | None = None
class ActivationRequest(BaseModel): approval_event_id: str
@router.post("/build")
@router.post("")
def build(body: BuildRequest, request: Request, actor: str = Depends(capability_principal)):
    require_capability(actor, "release:build", request.app.state.services)
    try: return {"release_id": service.build_candidate(request.app.state.services["session"], **body.model_dump())}
    except ValueError as exc: raise HTTPException(400, str(exc)) from exc
@router.post("/{release_id}/approvals")
@router.post("/{release_id}/approve")
def approve(release_id: str, body: ApprovalRequest, request: Request, actor: str = Depends(capability_principal)):
    require_capability(actor, "release:approve", request.app.state.services)
    try: return {"approval_event_id": service.approve(request.app.state.services["session"], release_id, body.decision, actor, body.reason, body.exception_scope)}
    except ValueError as exc: raise HTTPException(400, str(exc)) from exc
@router.post("/{release_id}/activate")
def activate(release_id: str, body: ActivationRequest, request: Request, actor: str = Depends(capability_principal)):
    require_capability(actor, "release:activate", request.app.state.services)
    try: service.activate(request.app.state.services["session"], release_id, body.approval_event_id); return {"status": "active"}
    except ValueError as exc: raise HTTPException(400, str(exc)) from exc
