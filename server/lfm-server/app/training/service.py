"""학습 실행 생성·계보 트리거; Phase 2 §2.5/§3.3/§4.8/§9.1·§9.7, P2/P4/P5/P8."""
import json
from datetime import datetime,timezone
from uuid import uuid4
from sqlalchemy import text
from sqlalchemy.orm import Session
from .repository import TrainingRepository


class TrainingConflict(ValueError):
    """The requested snapshot already has a conflicting run."""


def cancel_run(session, run_id, actor):
    now = datetime.now(timezone.utc).replace(tzinfo=None)
    row = session.execute(text("""
        SELECT status, failure_code FROM training_run WHERE run_id=:id FOR UPDATE
    """), {"id": run_id}).mappings().first()
    if row is None:
        raise LookupError(run_id)
    if row["status"] == "failed" and row["failure_code"] == "cancelled":
        return
    if row["status"] not in {"queued", "running"}:
        raise TrainingConflict("only queued or running training can be cancelled")
    session.execute(text("""
        UPDATE training_run SET status='failed', failure_code='cancelled', finished_at=:now
        WHERE run_id=:id
    """), {"id": run_id, "now": now})
    session.execute(text("""
        INSERT INTO pipeline_run_ledger
          (ledger_id,run_id,entity_type,entity_id,from_state,to_state,event_type,
           trigger_reason,actor_type,trigger_name,occurred_at)
        VALUES (:ledger,:id,'training_run',:id,:status,'failed','state_transition',
                'cancelled','user',:actor,:now)
    """), {"ledger": str(uuid4()), "id": run_id, "status": row["status"], "actor": actor, "now": now})


def restart_run(session, run_id, actor):
    row = session.execute(text("""
        SELECT * FROM training_run WHERE run_id=:id FOR UPDATE
    """), {"id": run_id}).mappings().first()
    if row is None:
        raise LookupError(run_id)
    if row["status"] != "failed" or row["cycle_id"] is not None:
        raise TrainingConflict("restart requires a failed standalone training run")
    targets = row["target_class_version_ids"]
    return create_run(
        session, row["snapshot_id"], row["config_version_id"], row["phase_plan"],
        row["trigger_reason"], row["source_run_id"], row["exclusion_approval_event_id"],
        json.loads(targets) if isinstance(targets, str) else targets, 42, actor,
        f"restart:{run_id}", parent_run_id=run_id,
        source_merge_version_id=row["source_merge_version_id"],
        source_impact_report_id=row["source_impact_report_id"],
    )


def queue_training_request(session, snapshot_id, config_version_id, phase_plan, actor):
    state = session.execute(text(
        "SELECT state FROM dataset_snapshot WHERE snapshot_id=:id FOR UPDATE"
    ), {"id": snapshot_id}).scalar()
    if state != "frozen":
        raise ValueError("a frozen snapshot is required")

    conflict = session.execute(text("""
        SELECT run_id FROM training_run
        WHERE snapshot_id=:snapshot AND (config_version_id=:config OR status='running')
        LIMIT 1 FOR UPDATE
    """), {"snapshot": snapshot_id, "config": config_version_id}).scalar()
    if conflict is not None:
        raise TrainingConflict("a conflicting training run already exists")

    targets = session.execute(text("""
        SELECT DISTINCT assignment.class_version_id
        FROM dataset_snapshot_item AS item
        JOIN class_assignment AS assignment ON item.assignment_id=assignment.assignment_id
        WHERE item.snapshot_id=:snapshot
        ORDER BY assignment.class_version_id
    """), {"snapshot": snapshot_id}).scalars().all()
    return create_run(
        session, snapshot_id, config_version_id, phase_plan, "user_request",
        None, None, list(targets), 42, actor, str(uuid4())
    )


def create_run(session:Session,snapshot_id:str,config_version_id:str,phase_plan:str,trigger_reason:str,source_run_id:str|None,exclusion_approval_event_id:str|None,target_class_version_ids:list[str],seed:int,requested_by:str,idempotency_key:str,cycle_id:str|None=None,parent_run_id:str|None=None,source_merge_version_id:str|None=None,source_impact_report_id:str|None=None,iteration_no:int=1)->str:
    """불변 snapshot·공개 config를 바인딩하고 ledger에 run_created를 기록한다. Phase 2 §3.3/§9.1/§9.7."""
    if phase_plan not in {"full_pretrain_then_integrate","classifier_only_finetune"}: raise ValueError("지원하지 않는 학습 계획")
    if trigger_reason not in {"user_request","auto_pretrain_iteration","bleed_exclusion","class_merge"}: raise ValueError("지원하지 않는 실행 사유")
    snap=session.execute(text("SELECT state FROM dataset_snapshot WHERE snapshot_id=:id"),{"id":snapshot_id}).scalar()
    if snap!="frozen": raise ValueError("학습 snapshot은 frozen 상태여야 합니다")
    cfg=session.execute(text("SELECT published_at FROM dynamic_config_version WHERE version_id=:id AND state='published'"),{"id":config_version_id}).scalar()
    if cfg is None: raise ValueError("공개 config 버전이 필요합니다")
    if trigger_reason=="bleed_exclusion" and not exclusion_approval_event_id: raise ValueError("Bleed 제외 승인이 필요합니다")
    if trigger_reason=="class_merge" and not (source_merge_version_id and source_impact_report_id): raise ValueError("병합 출처와 영향 보고서가 필요합니다")
    now=datetime.now(timezone.utc).replace(tzinfo=None); rid=str(uuid4())
    prior=session.execute(text("SELECT entity_id FROM pipeline_run_ledger WHERE idempotency_key=:key AND entity_type='training_run' LIMIT 1"),{"key":idempotency_key}).scalar()
    if prior:return prior
    TrainingRepository(session).create({"id":rid,"snapshot":snapshot_id,"config":config_version_id,"bound":now,"cycle":cycle_id,"iteration":iteration_no,"parent":parent_run_id,"phases":{"pretrain":"pending","integrate":"pending"},"checkpoints":{},"plan":phase_plan,"trigger":trigger_reason,"source_run":source_run_id,"source_hash":None,"backbone":None,"approval":exclusion_approval_event_id,"targets":target_class_version_ids,"merge":source_merge_version_id,"impact":source_impact_report_id})
    session.execute(text("INSERT INTO config_version_propagation_sample(sample_id,version_id,consumer_type,bound_at,propagation_seconds) VALUES(:id,:version,'trainer',:bound,:seconds)"),{"id":str(uuid4()),"version":config_version_id,"bound":now,"seconds":max((now-cfg).total_seconds(),0)})
    session.execute(text("INSERT INTO pipeline_run_ledger(ledger_id,run_id,entity_type,entity_id,from_state,to_state,event_type,trigger_reason,actor_type,trigger_name,occurred_at,idempotency_key) VALUES(:id,:run,'training_run',:entity,NULL,'queued','run_created',:reason,'user',:trigger,:now,:key)"),{"id":str(uuid4()),"run":rid,"entity":rid,"reason":trigger_reason,"trigger":requested_by,"now":now,"key":idempotency_key})
    return rid
def trigger_bleed_exclusion_retrain(session:Session,exclusion_approval_event_id:str,phase_plan:str="classifier_only_finetune",**kwargs)->str:
    """승인된 Bleed 제외를 새 학습으로 잇는다. Phase 2 §4.3/§9.1."""
    if phase_plan not in {"classifier_only_finetune","full_pretrain_then_integrate"}: raise ValueError("허용되지 않는 제외 재학습 계획")
    return create_run(session,trigger_reason="bleed_exclusion",exclusion_approval_event_id=exclusion_approval_event_id,phase_plan=phase_plan,**kwargs)
def trigger_class_merge_retrain(session:Session,source_merge_version_id:str,source_impact_report_id:str,phase_plan:str,**kwargs)->str:
    """병합 승인·영향 보고서를 새 학습 계보에 연결한다. Phase 2 §9.7."""
    return create_run(session,trigger_reason="class_merge",source_merge_version_id=source_merge_version_id,source_impact_report_id=source_impact_report_id,phase_plan=phase_plan,**kwargs)
