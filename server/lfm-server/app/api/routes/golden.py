"""Golden 후보 및 버전 API; Phase 2 §2.6/§9.6, 쟁점-06, P1."""
from fastapi import APIRouter, HTTPException, Request, Depends, status
from pydantic import BaseModel
from app.api.middleware.capability import capability_principal, require_capability
from app.golden import service
router=APIRouter(prefix="/admin-api/golden-sets")
class CandidateRequest(BaseModel): class_version_id:str; image_ids:list[str]
class VersionRequest(BaseModel): candidate_ids:list[str]; reason:str; idempotency_key:str
class BootstrapRequest(BaseModel): snapshot_id:str; development_exposure_status:str
@router.post("/candidates")
def candidates(body:CandidateRequest,request:Request,actor:str=Depends(capability_principal)):
    require_capability(actor, "golden:write", request.app.state.services)
    try:return {"candidate_ids":service.add_candidate(request.app.state.services["session"],body.class_version_id,body.image_ids,actor)}
    except ValueError as exc:raise HTTPException(400,str(exc)) from exc
@router.post("/versions")
def versions(body:VersionRequest,request:Request,actor:str=Depends(capability_principal)):
    require_capability(actor, "golden:write", request.app.state.services)
    approver=request.app.state.services.get("approver_resolver",lambda _actor: _actor)(actor)
    try:return {"golden_version_id":service.publish_version(request.app.state.services["session"],body.candidate_ids,body.reason,approver,body.idempotency_key)}
    except ValueError as exc:raise HTTPException(400,str(exc)) from exc
@router.post("/bootstrap-from-hold-out-split", status_code=status.HTTP_201_CREATED)
def bootstrap(body:BootstrapRequest,request:Request,actor:str=Depends(capability_principal)):
    require_capability(actor, "golden:write", request.app.state.services)
    try:return {"golden_version_id":service.bootstrap_from_hold_out_split(request.app.state.services["session"],body.snapshot_id,body.development_exposure_status,actor)}
    except LookupError as exc:raise HTTPException(404,str(exc)) from exc
    except ValueError as exc:raise HTTPException(422,str(exc)) from exc
