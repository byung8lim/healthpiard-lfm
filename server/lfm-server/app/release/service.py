"""릴리스 gate·승인·적용 정책; Phase 2 §2.6/§3.3/§9.1·§9.5·§9.7, P1/P2/P4/P8."""
import json,hashlib,random
from math import isclose
from datetime import datetime,timezone
from uuid import uuid4
from sqlalchemy import text
from sqlalchemy.orm import Session
from app.approval.repository import ApprovalRepository
from app.approval.service import create_event
from app.config.defaults import RUNTIME_KEYS
from app.config.repository import ConfigRepository
from app.snapshot.repository import SnapshotRepository
from app.snapshot.service import _digest, freeze
from app.training.service import trigger_bleed_exclusion_retrain
from .repository import ReleaseRepository
from ..evaluation.orchestration import calculate_release_gate_completeness


class ReleaseConflict(ValueError):
    """An artifact already has a release."""


def quality_gate(per_class, config, unresolved_bleed):
    def threshold(key):
        return config.get(key, RUNTIME_KEYS["release", key][1])

    max_drop = threshold("max_tflite_accuracy_drop")
    return {
        "c1_passed": bool(per_class) and all(
            row["support"] > 0 and row["f1"] >= threshold("min_class_accuracy")
            for row in per_class.values()
        ),
        "c2_passed": bool(per_class) and all(
            row["accuracy_drop"] <= max_drop or isclose(row["accuracy_drop"], max_drop, abs_tol=1e-12)
            for row in per_class.values()
        ),
        "min_class_count_passed": len(per_class) >= threshold("min_release_class_count"),
        "bleed_classes_pending": sorted(set(unresolved_bleed)),
    }


def build_from_evaluation(session, training_run_id, golden_version_id):
    run = session.execute(text("""
        SELECT snapshot_id, trigger_reason FROM training_run WHERE run_id=:run
        AND status IN ('succeeded','evaluated') FOR UPDATE
    """), {"run": training_run_id}).mappings().first()
    if run is None:
        raise ValueError("a successful training run is required")
    params = {"run": training_run_id, "golden": golden_version_id}
    evidence = session.execute(text("""
        SELECT e.evaluation_id, result.artifact_hash, result.per_class, result.golden_evaluation_id
        FROM tflite_evaluation_result result
        JOIN evaluation_run e ON e.evaluation_id=result.evaluation_id
        JOIN evaluation_run g ON g.evaluation_id=result.golden_evaluation_id
        WHERE e.training_run_id=:run AND result.golden_version_id=:golden
          AND e.evaluation_type='tflite_consistency' AND e.status='succeeded'
          AND g.training_run_id=:run AND g.evaluation_type='golden' AND g.status='succeeded'
        ORDER BY e.finished_at DESC, e.evaluation_id DESC LIMIT 1
    """), params).mappings().first()
    if evidence is None:
        raise ValueError("a completed TFLite comparison for this Golden version is required")
    artifact = evidence["artifact_hash"]
    if session.execute(text("SELECT release_id FROM model_release WHERE artifact_hash=:hash"),
                       {"hash": artifact}).scalar():
        raise ReleaseConflict("artifact already has a release")
    meta = session.execute(text("""
        SELECT DISTINCT preprocess_contract_hash, class_map_hash FROM model_meta WHERE artifact_hash=:hash
    """), {"hash": artifact}).mappings().all()
    if len(meta) != 1:
        raise ValueError("unambiguous TFLite artifact metadata is required")
    matrix = session.execute(text("""
        SELECT MAX(matrix_version) FROM device_certification_matrix WHERE state='certified'
    """)).scalar()
    if matrix is None:
        raise ValueError("a certified device matrix is required")
    bleed = session.execute(text("""
        SELECT DISTINCT class_version_id FROM bleed_candidate
        WHERE evaluation_id=:id AND operator_decision IN ('pending','exclude','retest')
    """), {"id": evidence["golden_evaluation_id"]}).scalars().all()
    repo = ConfigRepository(session)
    version = repo.latest("release")
    config = {entry.key: entry.value for entry in repo.entries(version.version_id)} if version else {}
    metrics = evidence["per_class"]
    metrics = json.loads(metrics) if isinstance(metrics, str) else metrics
    if run["trigger_reason"] == "bleed_exclusion":
        allowed = set(session.execute(text("""
            SELECT DISTINCT a.class_version_id FROM dataset_snapshot_item i
            JOIN class_assignment a ON a.assignment_id=i.assignment_id
            WHERE i.snapshot_id=:snapshot
        """), {"snapshot": run["snapshot_id"]}).scalars())
        if set(metrics) != allowed:
            raise ValueError("TFLite outputs do not match the filtered snapshot")
    flags = quality_gate(metrics, config, bleed)
    status = "candidate" if (
        flags["c1_passed"] and flags["c2_passed"] and flags["min_class_count_passed"]
        and not flags["bleed_classes_pending"]
    ) else "blocked"
    release_id = build_candidate(
        session, training_run_id, golden_version_id, matrix, artifact,
        meta[0]["preprocess_contract_hash"], meta[0]["class_map_hash"],
        {**flags, "config_version_id": version.version_id if version else None,
         "tflite_evaluation_id": evidence["evaluation_id"]}, status=status,
    )
    return {"release_id": release_id, "status": status, "gate_flags": flags}


def approve_bleed_exclusion(session, candidate_id, actor, reason):
    candidate = session.execute(text("""
        SELECT operator_decision, approval_event_id FROM bleed_candidate
        WHERE candidate_id=:id FOR UPDATE
    """), {"id": candidate_id}).mappings().first()
    if candidate is None:
        raise ValueError("unknown Bleed candidate")
    if candidate["operator_decision"] == "exclude" and candidate["approval_event_id"]:
        return candidate["approval_event_id"]
    if candidate["operator_decision"] not in {"pending", "retest"}:
        raise ValueError("Bleed candidate is already decided")
    event_id = str(uuid4())
    session.execute(text("""
        INSERT INTO approval_event (approval_event_id, approval_type, subject_type, subject_id,
                                    actor_id, decision, reason, evidence_refs)
        VALUES (:event,'class','bleed_candidate',:id,:actor,'approve',:reason,'[]')
    """), {"event": event_id, "id": candidate_id, "actor": actor, "reason": reason})
    session.execute(text("""
        UPDATE bleed_candidate SET operator_decision='exclude', approval_event_id=:event
        WHERE candidate_id=:id
    """), {"event": event_id, "id": candidate_id})
    return event_id


def queue_exclusion_rebuild(session, training_run_id, actor):
    run = session.execute(text("""
        SELECT snapshot_id, config_version_id FROM training_run
        WHERE run_id=:run AND status IN ('succeeded','evaluated') FOR UPDATE
    """), {"run": training_run_id}).mappings().first()
    if run is None:
        raise ValueError("a successful source training run is required")
    candidates = session.execute(text("""
        SELECT DISTINCT b.class_version_id, b.approval_event_id FROM bleed_candidate b
        JOIN evaluation_run e ON e.evaluation_id=b.evaluation_id
        JOIN approval_event a ON a.approval_event_id=b.approval_event_id
        WHERE e.training_run_id=:run AND e.status='succeeded'
          AND b.operator_decision='exclude' AND a.decision='approve'
          AND a.approval_type='class' AND a.subject_type='bleed_candidate'
          AND a.subject_id=b.candidate_id
        ORDER BY b.class_version_id, b.approval_event_id
    """), {"run": training_run_id}).mappings().all()
    excluded = {item["class_version_id"] for item in candidates}
    if not excluded:
        raise ValueError("an approved Bleed exclusion is required")
    key = "bleed-exclusion:" + _digest([training_run_id, sorted(excluded)])
    prior = session.execute(text("""
        SELECT entity_id FROM pipeline_run_ledger
        WHERE idempotency_key=:key AND entity_type='training_run' LIMIT 1
    """), {"key": key}).scalar()
    if prior:
        return prior
    repo = SnapshotRepository(session)
    source = repo.get(run["snapshot_id"])
    if not source or source["state"] != "frozen":
        raise ValueError("the source snapshot must be frozen")
    items = session.execute(text("""
        SELECT i.*, a.class_version_id FROM dataset_snapshot_item i
        JOIN class_assignment a ON a.assignment_id=i.assignment_id
        WHERE i.snapshot_id=:snapshot ORDER BY i.item_hash
    """), {"snapshot": source["snapshot_id"]}).mappings().all()
    retained = [item for item in items if item["class_version_id"] not in excluded]
    classes = sorted({item["class_version_id"] for item in retained})
    if not classes or len(retained) == len(items):
        raise ValueError("the exclusions must remove classes and leave training examples")
    snapshot = str(uuid4())
    now = datetime.now(timezone.utc).replace(tzinfo=None)
    training_config = ConfigRepository(session).latest("training")
    config = training_config.version_id if training_config else run["config_version_id"]
    repo.create({"id": snapshot, "seed": source["split_seed"], "config": config,
                 "contract": source["preprocess_contract_id"], "class_hash": _digest(classes),
                 "actor": actor, "now": now})
    for item in retained:
        repo.add_item({"id": str(uuid4()), "snapshot": snapshot, "image": item["image_id"],
                       "assignment": item["assignment_id"], "split": item["split"], "hash": item["item_hash"]})
    session.execute(text("""
        UPDATE dataset_snapshot SET state='validating' WHERE snapshot_id=:id
    """), {"id": snapshot})
    freeze(session, snapshot)
    return trigger_bleed_exclusion_retrain(
        session, candidates[0]["approval_event_id"], phase_plan="full_pretrain_then_integrate",
        snapshot_id=snapshot, config_version_id=config, source_run_id=training_run_id,
        target_class_version_ids=classes, seed=source["split_seed"], requested_by=actor,
        idempotency_key=key, parent_run_id=training_run_id,
    )


def approve_bleed_exclusion(session, candidate_id, actor, reason):
    if not reason.strip():
        raise ValueError("an exclusion reason is required")
    candidate = session.execute(text("""
        SELECT operator_decision, approval_event_id FROM bleed_candidate
        WHERE candidate_id=:id FOR UPDATE
    """), {"id": candidate_id}).mappings().first()
    if candidate and candidate["operator_decision"] == "exclude" and candidate["approval_event_id"]:
        return candidate["approval_event_id"]
    if not candidate or candidate["operator_decision"] not in {"pending", "retest"}:
        raise ValueError("a pending Bleed candidate is required")
    event = create_event(ApprovalRepository(session), "class", "bleed_candidate",
                         candidate_id, actor, "approve", reason.strip(), [])
    session.execute(text("""
        UPDATE bleed_candidate SET operator_decision='exclude', approval_event_id=:event
        WHERE candidate_id=:id
    """), {"id": candidate_id, "event": event})
    return event


def build_candidate(session:Session,training_run_id:str,golden_version_id:str,device_matrix_version_id:int,artifact_hash:str,preprocess_contract_hash:str,label_map_hash:str,gate_flags:dict|None=None,*,status:str="candidate")->str:
    """학습 산출물·Golden 평가를 릴리스 후보로 묶는다. Phase 2 §2.6/§3.3."""
    if not session.execute(text("SELECT COUNT(*) FROM training_run WHERE run_id=:id AND status IN ('succeeded','evaluated')"),{"id":training_run_id}).scalar(): raise ValueError("성공한 학습 실행이 필요합니다")
    rid=str(uuid4()); now=datetime.now(timezone.utc).replace(tzinfo=None); flags=gate_flags or {}
    session.execute(text("INSERT INTO model_release(release_id,training_run_id,golden_version_id,artifact_hash,status,created_at) VALUES(:id,:run,:golden,:hash,:status,:now)"),{"id":rid,"run":training_run_id,"golden":golden_version_id,"hash":artifact_hash,"status":status,"now":now})
    session.execute(text("INSERT INTO release_meta(release_id,preprocess_contract_hash,label_map_hash,device_matrix_version,gate_flags,policy_version) VALUES(:id,:contract,:labels,:matrix,:flags,1)"),{"id":rid,"contract":preprocess_contract_hash,"labels":label_map_hash,"matrix":device_matrix_version_id,"flags":json.dumps(flags)})
    return rid
def check_gates(session:Session,release_id:str)->dict:
    """평가 완전성·기기 동의·커버리지 Gate를 합산한다. Phase 2 §2.6/§4.8."""
    completeness=calculate_release_gate_completeness(session,release_id)
    row=ReleaseRepository(session).get(release_id)
    if not row: raise ValueError("릴리스를 찾을 수 없습니다")
    existing = json.loads(row["gate_flags"]) if isinstance(row["gate_flags"], str) else row["gate_flags"]
    coverage = existing.get("coverage_mismatch", False)
    quality_failed = not all(existing.get(key) is True for key in (
        "c1_passed", "c2_passed", "min_class_count_passed"
    )) or bool(existing.get("bleed_classes_pending"))
    flags={**existing,**completeness,"coverage_mismatch":coverage,
           "failed":completeness["evaluation_gate_failed"] or coverage or quality_failed}
    session.execute(text("UPDATE release_meta SET gate_flags=:flags WHERE release_id=:id"),{"id":release_id,"flags":json.dumps(flags)})
    if flags["failed"]: session.execute(text("UPDATE model_release SET status='blocked' WHERE release_id=:id AND status='candidate'"),{"id":release_id})
    return flags
def approve(session:Session,release_id:str,decision:str,approver_id:str,reason:str,exception_scope:dict|None=None,exclusion_strategy:str|None=None,exclusion_target_class_ids:list[str]|None=None)->str:
    """승인 이벤트와 릴리스 승인 행을 함께 쓴다. Phase 2 §3.3/§9.1/§9.5."""
    if decision not in {"approve","reject","exception"}: raise ValueError("승인 결정이 올바르지 않습니다")
    if decision=="exception" and not exception_scope: raise ValueError("예외 승인에는 범위가 필요합니다")
    release = ReleaseRepository(session).get(release_id)
    if release is None or (decision in {"approve", "exception"} and release["status"] != "candidate"):
        raise ValueError("a release candidate is required for approval")
    now=datetime.now(timezone.utc).replace(tzinfo=None); event=str(uuid4()); rid=str(uuid4())
    session.execute(text("INSERT INTO approval_event(approval_event_id,approval_type,subject_type,subject_id,actor_id,decision,reason,evidence_refs,created_at) VALUES(:event,'release','model_release',:release,:actor,:decision,:reason,:evidence,:now)"),{"event":event,"release":release_id,"actor":approver_id,"decision":"approve" if decision in {"approve","exception"} else "reject","reason":reason,"evidence":json.dumps({"exception_scope":exception_scope}),"now":now})
    session.execute(text("INSERT INTO release_approval(release_approval_id,release_id,approval_event_id,decision,exception_scope,exclusion_strategy,exclusion_target_class_ids,created_at) VALUES(:id,:release,:event,:decision,:scope,:strategy,:targets,:now)"),{"id":rid,"release":release_id,"event":event,"decision":decision,"scope":json.dumps(exception_scope) if exception_scope else None,"strategy":exclusion_strategy,"targets":json.dumps(exclusion_target_class_ids) if exclusion_target_class_ids else None,"now":now})
    if decision in {"approve","exception"}: session.execute(text("UPDATE model_release SET status='approved' WHERE release_id=:id AND status IN ('candidate','blocked')"),{"id":release_id})
    return event
def activate(session:Session,release_id:str,approval_event_id:str)->None:
    """승인된 후보를 활성화하고 기존 활성 릴리스는 폐기 상태로 바꾼다. Phase 2 §2.6/§9.7."""
    if not session.execute(text("SELECT COUNT(*) FROM release_approval WHERE release_id=:id AND approval_event_id=:event AND decision IN ('approve','exception')"),{"id":release_id,"event":approval_event_id}).scalar(): raise ValueError("유효한 승인 이벤트가 없습니다")
    if check_gates(session,release_id).get("failed"): raise ValueError("필수 gate가 실패했습니다")
    now=datetime.now(timezone.utc).replace(tzinfo=None)
    session.execute(text("UPDATE model_release SET status='deprecated',deprecated_at=:now WHERE status='active'"),{"now":now})
    result=session.execute(text("UPDATE model_release SET status='active',activated_at=:now WHERE release_id=:id AND status='approved'"),{"now":now,"id":release_id})
    if result.rowcount!=1: raise ValueError("승인 상태 릴리스가 아닙니다")
def get_applicability(session:Session,release_id:str,device_cert_id:str,requested_class_ids:list[str]|None=None,now:datetime|None=None)->dict:
    """기기·클래스 예외를 적용해 minimal DTO와 정책 ETag를 만든다. Phase 2 §2.6/§9.5."""
    row=ReleaseRepository(session).get(release_id)
    if not row: raise ValueError("릴리스를 찾을 수 없습니다")
    scope=row["exception_scope"]; scope=json.loads(scope) if isinstance(scope,str) else scope or {}
    status=row["status"]; devices=scope.get("device_certification_ids",[]); classes=scope.get("class_version_ids",[])
    # revoked가 먼저이며, 예외 범위 밖의 기기/클래스는 제한 상태다.
    applicable=status!="revoked" and (not devices or device_cert_id in devices) and (not requested_class_ids or not classes or set(requested_class_ids)<=set(classes))
    etag='"'+hashlib.sha256(f"{release_id}:{row['policy_version']}".encode()).hexdigest()+'"'
    return {"release_id":release_id,"applicable":applicable,"status":status,"model_hash":row["artifact_hash"],"label_map_hash":row["label_map_hash"],"preprocess_contract_hash":row["preprocess_contract_hash"],"policy_version":row["policy_version"],"etag":etag,"recheck_after_seconds":max(300,3600+random.randint(-600,600))}
