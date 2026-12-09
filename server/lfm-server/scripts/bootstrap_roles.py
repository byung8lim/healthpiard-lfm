"""쟁점-02·06 기본 운영자 역할을 멱등하게 등록한다."""
import json
import uuid
from datetime import datetime, timezone
from sqlalchemy import text
from app.db.session import create_db_engine
from sqlalchemy.orm import Session

SEED_ROLES = [
    {"role_name":"feedback_verifier","permissions":["field_feedback.for_verification","field_feedback.blind_verification_submit"],"description":"현장 피드백 맹검 검증자 (쟁점-02)"},
    {"role_name":"quality_owner","permissions":["field_feedback.for_verification","field_feedback.full_view","field_feedback.blind_verification_submit","quarterly_report.accept"],"description":"품질 책임자 (쟁점-02 §9.2)"},
    {"role_name":"golden_set_curator","permissions":["golden.candidate.create","golden.candidate.review","golden.version.approve","golden.version.retire"],"description":"Golden Set 큐레이터 (쟁점-06 §9.6)"},
    {"role_name":"admin","permissions":["*"],"description":"플랫폼 관리자"},
    {"role_name":"reviewer","permissions":["field_feedback.for_verification","impact.view"],"description":"검토자"},
    {"role_name":"readonly","permissions":["impact.view","release.applicability.view"],"description":"조회 전용"},
]

def bootstrap_roles(session):
    result = {}
    for role in SEED_ROLES:
        row = session.execute(text("SELECT role_id FROM operator_role WHERE role_name=:name"), {"name":role["role_name"]}).first()
        if row: result[role["role_name"]] = row[0]; continue
        role_id = str(uuid.uuid4())
        session.execute(text("INSERT INTO operator_role(role_id,role_name,permissions,description,created_at) VALUES(:id,:name,:permissions,:description,:now)"), {"id":role_id,"name":role["role_name"],"permissions":json.dumps(role["permissions"]),"description":role["description"],"now":datetime.now(timezone.utc).replace(tzinfo=None)})
        result[role["role_name"]] = role_id
    return result

if __name__ == "__main__":
    with Session(create_db_engine()) as db: bootstrap_roles(db); db.commit()
