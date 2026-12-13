"""평가 트리거 체인; Phase 2 §4.8/§9.1, P1/P4/P8."""
from uuid import uuid4
from sqlalchemy import text
from sqlalchemy.orm import Session
from .repository import EvaluationRepository
from ..config.repository import ConfigRepository
def on_training_run_succeeded(session:Session,run_id:str,config_version_id:str)->list[str]:
    """학습 성공 시 Golden·TFLite·전처리 평가를 각각 큐잉한다. Phase 2 §4.8."""
    repo=EvaluationRepository(session); ids=[]
    release_config = ConfigRepository(session).latest("release")
    for kind in ("golden","tflite_consistency","preprocess_contract"):
        bound_config = release_config.version_id if release_config and kind == "tflite_consistency" else config_version_id
        eid=str(uuid4()); repo.create({"id":eid,"run":run_id,"release":None,"type":kind,"trigger":"training_run_succeeded","config":bound_config}); ids.append(eid)
    return ids
def on_golden_evaluation_succeeded(session:Session,eval_id:str,run_id:str,config_version_id:str)->str:
    """Golden 평가 성공 후 Bleed 평가를 큐잉한다. Phase 2 §4.8."""
    status=session.execute(text("SELECT status,evaluation_type FROM evaluation_run WHERE evaluation_id=:id"),{"id":eval_id}).mappings().first()
    if not status or status["status"]!="succeeded" or status["evaluation_type"]!="golden": raise ValueError("성공한 Golden 평가가 필요합니다")
    eid=str(uuid4()); EvaluationRepository(session).create({"id":eid,"run":run_id,"release":None,"type":"bleed","trigger":f"golden:{eval_id}","config":config_version_id}); return eid
def calculate_release_gate_completeness(session:Session,release_id:str,threshold:float=0.95)->dict:
    """필수 평가 완료와 기기 일치율 Gate를 계산한다. Phase 2 §4.8, P1/P2."""
    rows=session.execute(text("SELECT evaluation_type,status FROM evaluation_run WHERE release_id=:id"),{"id":release_id}).mappings().all()
    required={"golden","tflite_consistency","preprocess_contract","bleed"}; done={r["evaluation_type"] for r in rows if r["status"]=="succeeded"}
    cells = session.execute(text("""
        SELECT cell.true_class_version_id, cell.predicted_class_version_id, cell.`count`
        FROM confusion_matrix_entry AS cell
        JOIN evaluation_run AS evaluation ON evaluation.evaluation_id=cell.evaluation_id
        WHERE evaluation.release_id=:id AND evaluation.evaluation_type='device'
          AND evaluation.status='succeeded' AND cell.scope_type='device'
    """), {"id": release_id}).mappings().all()
    total = sum(cell["count"] for cell in cells)
    matches = sum(cell["count"] for cell in cells
                  if cell["true_class_version_id"] == cell["predicted_class_version_id"])
    ratio = matches / total if total else None
    failed = not required.issubset(done) or ratio is None or ratio < threshold
    return {"evaluation_completeness_failed":not required.issubset(done),"device_agreement_below_threshold":ratio is None or ratio<threshold,"evaluation_gate_failed":failed,"device_agreement":ratio,"device_agreement_threshold":threshold}
