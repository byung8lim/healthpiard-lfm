"""대시보드 요약 API; P8."""
from fastapi import APIRouter, HTTPException, Request, Depends
from sqlalchemy import text
from app.api.middleware.auth import principal
from app.db.transactions import transaction

router = APIRouter(prefix="/api/v1/dashboard")


def _engine(r):
    e = r.app.state.services.get("engine")
    if not e:
        raise HTTPException(503, "database unavailable")
    return e


@router.get("/summary")
def summary(request: Request, actor: str = Depends(principal)):
    with transaction(_engine(request)) as session:
        active_classes = session.execute(text(
            "SELECT COUNT(*) FROM food_class WHERE lifecycle_state = 'active'"
        )).scalar() or 0

        latest_model_accuracy = session.execute(text(
            "SELECT artifact_hash FROM model_release"
            " WHERE status = 'active' ORDER BY activated_at DESC LIMIT 1"
        )).scalar()

        latest_release = session.execute(text(
            "SELECT release_id, status FROM model_release ORDER BY created_at DESC LIMIT 1"
        )).mappings().first()

        pipeline_steps = session.execute(text(
            "SELECT phase_plan AS name, status, started_at FROM training_run"
            " WHERE status IN ('queued','running') ORDER BY started_at LIMIT 5"
        )).mappings().all()

        recent_events = session.execute(text(
            "SELECT occurred_at, trigger_name AS description FROM pipeline_run_ledger"
            " ORDER BY occurred_at DESC LIMIT 10"
        )).mappings().all()

        return {
            "active_class_count": active_classes,
            "latest_release_artifact": latest_model_accuracy,
            "latest_release": dict(latest_release) if latest_release else None,
            "pipeline_steps": [dict(r) for r in pipeline_steps],
            "recent_events": [dict(r) for r in recent_events],
        }
