"""학습 실행 endpoint; Phase 2 §2.6/§3.3, 쟁점-01·07, P2/P8."""
from fastapi import APIRouter, HTTPException, Request, Depends
from pydantic import BaseModel
from app.api.middleware.capability import require_capability
from app.training.service import create_run

router = APIRouter(prefix="/admin-api/training-runs")

class TrainingRequest(BaseModel):
    snapshot_id: str
    config_version_id: str
    phase_plan: str
    trigger_reason: str
    target_class_version_ids: list[str]
    seed: int = 42
    idempotency_key: str

@router.post("")
def create_training(body: TrainingRequest, request: Request, actor: str = Depends(require_capability("training.run.create"))):
    try:
        rid = create_run(
            request.app.state.services["session"],
            snapshot_id=body.snapshot_id,
            config_version_id=body.config_version_id,
            phase_plan=body.phase_plan,
            trigger_reason=body.trigger_reason,
            source_run_id=None,
            exclusion_approval_event_id=None,
            target_class_version_ids=body.target_class_version_ids,
            seed=body.seed,
            requested_by=actor,
            idempotency_key=body.idempotency_key,
        )
        return {"run_id": rid}
    except (ValueError, KeyError) as exc:
        raise HTTPException(400, str(exc)) from exc
