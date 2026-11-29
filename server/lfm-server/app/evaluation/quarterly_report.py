"""분기 운영 리포트 구조 생성; Phase 2 §4.6/§9.7, P1/P3/P4/P5/P6/P8."""
from datetime import date
from uuid import uuid4
from sqlalchemy import text
from sqlalchemy.orm import Session
REQUIRED_METRICS=("lab_field_delta","bleed_candidates","isolation_reuse_rate","iteration_trajectory","approval_block_events","label_change_impact")
def generate(session:Session,period_start:date,period_end:date,scope_hash:str)->dict:
    """가용 지표를 조회하고 값이 없는 항목은 사유와 함께 null로 둔다. Phase 2 §4.6/§9.2/§9.4/§9.7."""
    if period_end<period_start: raise ValueError("기간 끝은 시작보다 빠를 수 없습니다")
    impact=session.execute(text("SELECT change_type,resolved_state,COUNT(*) AS n,MAX(TIMESTAMPDIFF(HOUR,created_at,NOW())) AS oldest_hours FROM label_change_impact_report WHERE created_at>=:start AND created_at<DATE_ADD(:end,INTERVAL 1 DAY) GROUP BY change_type,resolved_state"),{"start":period_start,"end":period_end}).mappings().all()
    payload={k:None for k in REQUIRED_METRICS}; missing={k:"해당 지표 집계 연결은 후속 어댑터가 필요합니다" for k in REQUIRED_METRICS}
    payload["label_change_impact"]={"groups":[dict(x) for x in impact],"total":sum(x["n"] for x in impact)}; missing.pop("label_change_impact")
    return {"report_id":str(uuid4()),"period_start":period_start,"period_end":period_end,"scope_hash":scope_hash,"schema_version":"cycle2-v1","metric_payload":payload,"missingness":missing}
