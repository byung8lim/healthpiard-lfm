"""클래스 간섭 영향 보고 API; Phase 2 §2.6/§9.7, 쟁점-07, P3/P7."""
from fastapi import APIRouter, HTTPException, Request, Depends
from pydantic import BaseModel
from sqlalchemy import text
from app.api.middleware.capability import require_capability
from app.impact.service import assign_to, update_state

router = APIRouter(prefix="/admin-api")

class AssignRequest(BaseModel):
    assignee_id: str

class StateRequest(BaseModel):
    resolved_state: str

@router.get("/classes/{class_id}/merge-impact")
def merge_impact(class_id: str, request: Request, actor: str = Depends(require_capability("impact.view"))):
    session = request.app.state.services["session"]
    rows = session.execute(text(
        "SELECT report_id,resolved_state,source_class_version_ids,target_class_version_id,"
        "affected_image_count,affected_golden_count FROM label_change_impact_report "
        "WHERE target_class_version_id=:id OR JSON_CONTAINS(source_class_version_ids,JSON_QUOTE(:id))"
    ), {"id": class_id}).mappings().all()
    return [dict(row) for row in rows]

@router.get("/impact-reports")
def reports(request: Request, resolved_state: str | None = None, actor: str = Depends(require_capability("impact.view"))):
    session = request.app.state.services["session"]
    if resolved_state:
        rows = session.execute(text("SELECT * FROM label_change_impact_report WHERE resolved_state=:state"), {"state": resolved_state}).mappings().all()
    else:
        rows = session.execute(text("SELECT * FROM label_change_impact_report")).mappings().all()
    return [dict(row) for row in rows]

@router.patch("/impact-reports/{report_id}/assign")
def assign(report_id: str, body: AssignRequest, request: Request, actor: str = Depends(require_capability("impact.manage"))):
    try:
        assign_to(request.app.state.services["session"], report_id, body.assignee_id)
        return {"assigned": True}
    except ValueError as exc:
        raise HTTPException(404, str(exc)) from exc

@router.patch("/impact-reports/{report_id}/state")
def state(report_id: str, body: StateRequest, request: Request, actor: str = Depends(require_capability("impact.manage"))):
    try:
        update_state(request.app.state.services["session"], report_id, body.resolved_state)
        return {"updated": True}
    except ValueError as exc:
        raise HTTPException(400, str(exc)) from exc
