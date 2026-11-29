"""영향 자동 분석·배정·상태 전이; Phase 2 §4.9/§9.7 쟁점-07, P3/P4/P7/P8."""
import hashlib,json
from datetime import datetime,timezone
from uuid import uuid4
from sqlalchemy import text
from sqlalchemy.orm import Session
from .repository import ImpactRepository
ALLOWED={"open":{"analysis_complete"},"analysis_complete":{"training_in_progress","release_approved"},"training_in_progress":{"release_approved"},"release_approved":{"user_transition_complete"},"user_transition_complete":set()}
def on_class_assignment_change(session:Session,assignment_id:str,change_type:str)->str:
    """할당 변경에 영향받는 이미지·Golden·릴리스 참조를 수집한다. Phase 2 §4.9/§9.7."""
    if change_type not in {"bleed_exclusion","class_merge"}:raise ValueError("변경 유형이 올바르지 않습니다")
    row=session.execute(text("SELECT image_id,class_version_id FROM class_assignment WHERE assignment_id=:id"),{"id":assignment_id}).mappings().first()
    if not row:raise ValueError("할당을 찾을 수 없습니다")
    refs={"image_id":row["image_id"],"release_ids":[],"evaluation_ids":[],"golden_item_ids":[]}
    golden=session.execute(text("SELECT golden_item_id FROM golden_set_item WHERE assignment_id=:id"),{"id":assignment_id}).scalars().all(); refs["golden_item_ids"]=list(golden)
    now=datetime.now(timezone.utc).replace(tzinfo=None); rid=str(uuid4()); scope=hashlib.sha256(json.dumps(refs,sort_keys=True,separators=(",",":")).encode()).hexdigest()
    ImpactRepository(session).create({"id":rid,"type":change_type,"sources":[row["class_version_id"]],"target":None,"mapping":None,"images":1,"golden":len(golden),"plan":"classifier_only_finetune" if change_type=="bleed_exclusion" else "merge_specific","now":now,"assignment":assignment_id,"scope":scope,"refs":refs})
    return rid
def on_class_merge_approval(session:Session,food_class_version_id:str,source_class_version_ids:list[str],target_class_version_id:str,label_mapping:dict)->str:
    """승인된 병합 정보를 영향 보고서로 묶는다. Phase 2 §9.7."""
    if not source_class_version_ids or not target_class_version_id:raise ValueError("병합 원본과 대상이 필요합니다")
    now=datetime.now(timezone.utc).replace(tzinfo=None); refs={"food_class_version_id":food_class_version_id,"release_ids":[],"evaluation_ids":[]}; rid=str(uuid4())
    scope=hashlib.sha256(json.dumps([source_class_version_ids,target_class_version_id,label_mapping],sort_keys=True,separators=(",",":")).encode()).hexdigest()
    ImpactRepository(session).create({"id":rid,"type":"class_merge","sources":source_class_version_ids,"target":target_class_version_id,"mapping":label_mapping,"images":0,"golden":0,"plan":"merge_specific","now":now,"assignment":None,"scope":scope,"refs":refs})
    return rid
def assign_to(session:Session,report_id:str,assignee_id:str)->None:
    """담당자를 지정한다. Phase 2 §9.7."""
    if not ImpactRepository(session).get(report_id):raise ValueError("영향 보고서를 찾을 수 없습니다")
    session.execute(text("UPDATE label_change_impact_report SET assigned_to=:actor,last_state_changed_at=:now WHERE report_id=:id"),{"actor":assignee_id,"now":datetime.now(timezone.utc).replace(tzinfo=None),"id":report_id})
def update_state(session:Session,report_id:str,new_state:str)->None:
    """정의된 5단계 순서로만 상태를 전이한다. Phase 2 §9.7."""
    row=ImpactRepository(session).get(report_id)
    if not row:raise ValueError("영향 보고서를 찾을 수 없습니다")
    if new_state not in ALLOWED.get(row["resolved_state"],set()):raise ValueError(f"허용되지 않은 상태 전이: {row['resolved_state']} → {new_state}")
    session.execute(text("UPDATE label_change_impact_report SET resolved_state=:state,last_state_changed_at=:now WHERE report_id=:id"),{"state":new_state,"now":datetime.now(timezone.utc).replace(tzinfo=None),"id":report_id})
