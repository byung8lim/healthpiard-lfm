"""평가 결과 조회 API; P1/P3/P4/P7."""
from fastapi import APIRouter, HTTPException, Request, Depends
from sqlalchemy import text
from app.api.middleware.auth import principal

router = APIRouter(prefix="/api/v1/evaluations")

def _session(r): return r.app.state.services["session"]


@router.get("")
def list_evaluations(request: Request, actor: str = Depends(principal)):
    rows = _session(request).execute(text(
        "SELECT e.evaluation_id, e.training_run_id, e.evaluation_type, e.status,"
        " e.triggered_by, e.started_at, e.finished_at, e.error_code,"
        " rm.model_f1_score, rm.tflite_f1_score"
        " FROM evaluation_run e"
        " LEFT JOIN release_meta rm ON rm.release_id = e.release_id"
        " ORDER BY e.started_at DESC LIMIT 200"
    )).mappings().all()
    return {"items": [dict(r) for r in rows]}


@router.get("/{evaluation_id}")
def get_evaluation(evaluation_id: str, request: Request, actor: str = Depends(principal)):
    row = _session(request).execute(text(
        "SELECT e.*, rm.model_f1_score, rm.tflite_f1_score"
        " FROM evaluation_run e"
        " LEFT JOIN release_meta rm ON rm.release_id = e.release_id"
        " WHERE e.evaluation_id = :eid"
    ), {"eid": evaluation_id}).mappings().first()
    if not row:
        raise HTTPException(404, "evaluation not found")
    return dict(row)


@router.get("/{evaluation_id}/matrix")
def get_matrix(evaluation_id: str, request: Request, actor: str = Depends(principal)):
    rows = _session(request).execute(text(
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
    entry = _session(request).execute(text(
        "SELECT sample_ref_hash FROM confusion_matrix_entry"
        " WHERE evaluation_id = :eid AND true_class_version_id = :tv AND predicted_class_version_id = :pv"
    ), {"eid": evaluation_id, "tv": true_class_version_id, "pv": predicted_class_version_id}).mappings().first()
    if not entry:
        return {"images": []}
    return {"sample_ref_hash": entry["sample_ref_hash"], "images": []}


@router.get("/{evaluation_id}/bleed-candidates")
def get_bleed_candidates(evaluation_id: str, request: Request, actor: str = Depends(principal)):
    rows = _session(request).execute(text(
        "SELECT b.candidate_id, b.class_version_id, b.score_f, b.contributing_classes,"
        " b.operator_decision, b.formula_version,"
        " v.display_name AS class_name"
        " FROM bleed_candidate b"
        " JOIN food_class_version v ON v.version_id = b.class_version_id"
        " WHERE b.evaluation_id = :eid ORDER BY b.score_f DESC"
    ), {"eid": evaluation_id}).mappings().all()
    import json
    items = []
    for r in rows:
        d = dict(r)
        if isinstance(d.get("contributing_classes"), str):
            d["contributing_classes"] = json.loads(d["contributing_classes"])
        items.append(d)
    return {"items": items}
