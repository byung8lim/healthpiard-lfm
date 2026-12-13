"""릴리스 build/approval/activation API; Phase 2 §2.6/§3.3, P1/P2/P8."""
from fastapi import APIRouter, HTTPException, Request, Depends
from fastapi.responses import JSONResponse
from typing import Literal
from pydantic import BaseModel
from sqlalchemy.exc import IntegrityError, OperationalError
from app.api.middleware.auth import principal
from app.api.middleware.capability import require_capability
from app.db.transactions import transaction
from app.release import service
router = APIRouter(prefix="/admin-api/releases")
public_router = APIRouter(prefix="/api/v1/releases")
class BuildRequest(BaseModel):
    training_run_id: str
    golden_version_id: str
    trigger_reason: Literal["bleed_exclusion"] | None = None
class ApprovalRequest(BaseModel):
    decision: str; reason: str; exception_scope: dict | None = None


class BleedExclusionRequest(BaseModel):
    reason: str


@router.post("/bleed/{candidate_id}/exclude", status_code=201)
def exclude_bleed(candidate_id: str, body: BleedExclusionRequest, request: Request, actor: str = Depends(principal)):
    services = request.app.state.services
    require_capability(actor, "release.approve", services, {"candidate_id": candidate_id})
    if (engine := services.get("engine")) is None:
        raise HTTPException(503, "release database unavailable")
    try:
        with transaction(engine) as session:
            return {"approval_event_id": service.approve_bleed_exclusion(session, candidate_id, actor, body.reason)}
    except ValueError as exc:
        raise HTTPException(400, str(exc)) from exc
    except OperationalError as exc:
        raise HTTPException(503, "release database unavailable") from exc


class ActivationRequest(BaseModel): approval_event_id: str


class BleedExclusionRequest(BaseModel):
    reason: str


@router.post("/bleed-candidates/{candidate_id}/exclude")
def exclude_bleed(candidate_id: str, body: BleedExclusionRequest, request: Request,
                  actor: str = Depends(principal)):
    services = request.app.state.services
    require_capability(actor, "release.approve", services, {"candidate_id": candidate_id})
    if (engine := services.get("engine")) is None:
        raise HTTPException(503, "release database unavailable")
    if not body.reason.strip():
        raise HTTPException(400, "an exclusion reason is required")
    try:
        with transaction(engine) as session:
            event_id = service.approve_bleed_exclusion(session, candidate_id, actor, body.reason.strip())
    except ValueError as exc:
        raise HTTPException(400, str(exc)) from exc
    except OperationalError as exc:
        raise HTTPException(503, "release database unavailable") from exc
    return {"approval_event_id": event_id}


@router.post("/build", status_code=201)
@public_router.post("/build", status_code=201)
def build(body: BuildRequest, request: Request, actor: str = Depends(principal)):
    services = request.app.state.services
    require_capability(actor, "release.build", services, {"training_run_id": body.training_run_id})
    if (engine := services.get("engine")) is None:
        raise HTTPException(503, "release database unavailable")
    try:
        with transaction(engine) as session:
            if body.trigger_reason == "bleed_exclusion":
                run_id = service.queue_exclusion_rebuild(session, body.training_run_id, actor)
                return JSONResponse({"run_id": run_id, "status": "queued"}, status_code=202)
            return service.build_from_evaluation(session, body.training_run_id, body.golden_version_id)
    except (service.ReleaseConflict, IntegrityError) as exc:
        raise HTTPException(409, "artifact already has a release") from exc
    except ValueError as exc: raise HTTPException(400, str(exc)) from exc
    except OperationalError as exc:
        raise HTTPException(503, "release database unavailable") from exc
@router.post("/{release_id}/approvals")
def approve(release_id: str, body: ApprovalRequest, request: Request, actor: str = Depends(principal)):
    try: return {"approval_event_id": service.approve(request.app.state.services["session"], release_id, body.decision, actor, body.reason, body.exception_scope)}
    except ValueError as exc: raise HTTPException(400, str(exc)) from exc
@router.post("/{release_id}/activate")
def activate(release_id: str, body: ActivationRequest, request: Request, actor: str = Depends(principal)):
    try: service.activate(request.app.state.services["session"], release_id, body.approval_event_id); return {"status": "active"}
    except ValueError as exc: raise HTTPException(400, str(exc)) from exc
