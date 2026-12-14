"""자동 학습 cycle 제어 API; Phase 2 §2.6/§9.4, 쟁점-04, P5/P8."""
from fastapi import APIRouter, HTTPException, Request, Depends
from pydantic import BaseModel
from app.api.middleware.capability import capability_principal, require_capability
from app.cycle.service import CycleService
router=APIRouter(prefix="/admin-api/cycles")
class CycleChange(BaseModel): state_version: int; reason: str = "operator"
@router.post("/{cycle_id}/pause")
def pause(cycle_id:str, body:CycleChange, request:Request, actor:str=Depends(capability_principal)):
    require_capability(actor, "cycle:manage", request.app.state.services)
    try:return {"state_version":CycleService(request.app.state.services["session"]).pause(cycle_id,actor,body.reason,body.state_version)}
    except (ValueError,LookupError) as exc:raise HTTPException(409,str(exc)) from exc
@router.post("/{cycle_id}/resume")
def resume(cycle_id:str, body:CycleChange, request:Request, actor:str=Depends(capability_principal)):
    require_capability(actor, "cycle:manage", request.app.state.services)
    try:return {"state_version":CycleService(request.app.state.services["session"]).resume(cycle_id,actor,body.state_version)}
    except (ValueError,LookupError) as exc:raise HTTPException(409,str(exc)) from exc
@router.post("/{cycle_id}/abort")
def abort(cycle_id:str, body:CycleChange, request:Request, actor:str=Depends(capability_principal)):
    require_capability(actor, "cycle:manage", request.app.state.services)
    try:return {"state_version":CycleService(request.app.state.services["session"]).abort(cycle_id,actor,"operator_aborted",body.state_version)}
    except (ValueError,LookupError) as exc:raise HTTPException(409,str(exc)) from exc
