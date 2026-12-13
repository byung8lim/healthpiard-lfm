"""평가 결과 조회 API; P1/P3/P4/P7."""
import json
from fastapi import APIRouter, HTTPException, Request, Depends
from sqlalchemy import text
from app.api.middleware.auth import principal
from app.db.transactions import transaction

router = APIRouter(prefix="/api/v1/evaluations")


def _engine(r):
    e = r.app.state.services.get("engine")
    if not e:
        raise HTTPException(503, "database unavailable")
    return e


@router.get("")
def list_evaluations(request: Request, actor: str = Depends(principal)):
    with transaction(_engine(request)) as session:
        rows = session.execute(text(
            "SELECT evaluation_id, training_run_id, evaluation_type, status,"
            " triggered_by, started_at, finished_at, error_code, release_id"
            " FROM evaluation_run ORDER BY started_at DESC LIMIT 200"
        )).mappings().all()
        return {"items": [dict(r) for r in rows]}


@router.get("/{evaluation_id}")
def get_evaluation(evaluation_id: str, request: Request, actor: str = Depends(principal)):
    with transaction(_engine(request)) as session:
        row = session.execute(text(
            "SELECT * FROM evaluation_run WHERE evaluation_id = :eid"
        ), {"eid": evaluation_id}).mappings().first()
        if not row:
            raise HTTPException(404, "evaluation not found")
        return dict(row)


@router.get("/{evaluation_id}/matrix")
def get_matrix(evaluation_id: str, request: Request, actor: str = Depends(principal)):
    with transaction(_engine(request)) as session:
        rows = session.execute(text(
            "SELECT m.entry_id, m.true_class_version_id, m.predicted_class_version_id,"
            " m.count, tv.display_name AS true_label, pv.display_name AS predicted_label"
            " FROM confusion_matrix_entry m"
            " JOIN food_class_version tv ON tv.version_id = m.true_class_version_id"
            " JOIN food_class_version pv ON pv.version_id = m.predicted_class_version_id"
            " WHERE m.evaluation_id = :eid ORDER BY tv.display_name, pv.display_name"
        ), {"eid": evaluation_id}).mappings().all()
        if not rows:
            raise HTTPException(404, "matrix not found")
        return {"evaluation_id": evaluation_id, "entries": [dict(r) for r in rows]}


@router.get("/{evaluation_id}/matrix/images")
def get_matrix_images(evaluation_id: str,
                      true_class_version_id: str, predicted_class_version_id: str,
                      request: Request, actor: str = Depends(principal)):
    with transaction(_engine(request)) as session:
        entry = session.execute(text(
            "SELECT sample_ref_hash FROM confusion_matrix_entry"
            " WHERE evaluation_id = :eid AND true_class_version_id = :tv AND predicted_class_version_id = :pv"
        ), {"eid": evaluation_id, "tv": true_class_version_id, "pv": predicted_class_version_id}).mappings().first()
        return {"sample_ref_hash": entry["sample_ref_hash"] if entry else None, "images": []}


@router.get("/{evaluation_id}/bleed-candidates")
def get_bleed_candidates(evaluation_id: str, request: Request, actor: str = Depends(principal)):
    with transaction(_engine(request)) as session:
        rows = session.execute(text(
            "SELECT b.candidate_id, b.class_version_id, b.score_f, b.contributing_classes,"
            " b.operator_decision, b.formula_version, v.display_name AS class_name"
            " FROM bleed_candidate b"
            " JOIN food_class_version v ON v.version_id = b.class_version_id"
            " WHERE b.evaluation_id = :eid ORDER BY b.score_f DESC"
        ), {"eid": evaluation_id}).mappings().all()
        items = []
        for r in rows:
            d = dict(r)
            if isinstance(d.get("contributing_classes"), str):
                d["contributing_classes"] = json.loads(d["contributing_classes"])
            items.append(d)
        return {"items": items}
