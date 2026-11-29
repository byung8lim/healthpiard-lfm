"""릴리스 gate·승인·적용 정책; Phase 2 §2.6/§3.3/§9.1·§9.5·§9.7, P1/P2/P4/P8."""
import json,hashlib,random
from datetime import datetime,timezone
from uuid import uuid4
from sqlalchemy import text
from sqlalchemy.orm import Session
from .repository import ReleaseRepository
from ..evaluation.orchestration import calculate_release_gate_completeness
def build_candidate(session:Session,training_run_id:str,golden_version_id:str,device_matrix_version_id:int,artifact_hash:str,preprocess_contract_hash:str,label_map_hash:str,gate_flags:dict|None=None)->str:
    """학습 산출물·Golden 평가를 릴리스 후보로 묶는다. Phase 2 §2.6/§3.3."""
    if not session.execute(text("SELECT COUNT(*) FROM training_run WHERE run_id=:id AND status IN ('succeeded','evaluated')"),{"id":training_run_id}).scalar(): raise ValueError("성공한 학습 실행이 필요합니다")
    rid=str(uuid4()); now=datetime.now(timezone.utc).replace(tzinfo=None); flags=gate_flags or {}
    session.execute(text("INSERT INTO model_release(release_id,training_run_id,golden_version_id,artifact_hash,status,created_at) VALUES(:id,:run,:golden,:hash,'candidate',:now)"),{"id":rid,"run":training_run_id,"golden":golden_version_id,"hash":artifact_hash,"now":now})
    session.execute(text("INSERT INTO release_meta(release_id,preprocess_contract_hash,label_map_hash,device_matrix_version,gate_flags,policy_version) VALUES(:id,:contract,:labels,:matrix,:flags,1)"),{"id":rid,"contract":preprocess_contract_hash,"labels":label_map_hash,"matrix":device_matrix_version_id,"flags":json.dumps(flags)})
    return rid
def check_gates(session:Session,release_id:str)->dict:
    """평가 완전성·기기 동의·커버리지 Gate를 합산한다. Phase 2 §2.6/§4.8."""
    completeness=calculate_release_gate_completeness(session,release_id)
    row=ReleaseRepository(session).get(release_id)
    if not row: raise ValueError("릴리스를 찾을 수 없습니다")
    coverage=bool(json.loads(row["gate_flags"]) if isinstance(row["gate_flags"],str) else row["gate_flags"])
    flags={**completeness,"coverage_mismatch":coverage,"failed":completeness["evaluation_gate_failed"] or coverage}
    session.execute(text("UPDATE release_meta SET gate_flags=:flags WHERE release_id=:id"),{"id":release_id,"flags":json.dumps(flags)})
    if flags["failed"]: session.execute(text("UPDATE model_release SET status='blocked' WHERE release_id=:id AND status='candidate'"),{"id":release_id})
    return flags
def approve(session:Session,release_id:str,decision:str,approver_id:str,reason:str,exception_scope:dict|None=None,exclusion_strategy:str|None=None,exclusion_target_class_ids:list[str]|None=None)->str:
    """승인 이벤트와 릴리스 승인 행을 함께 쓴다. Phase 2 §3.3/§9.1/§9.5."""
    if decision not in {"approve","reject","exception"}: raise ValueError("승인 결정이 올바르지 않습니다")
    if decision=="exception" and not exception_scope: raise ValueError("예외 승인에는 범위가 필요합니다")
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
