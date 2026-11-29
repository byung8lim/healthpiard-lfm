"""초기 admin 운영자와 첫 세션을 구성한다."""
import os
import uuid
from datetime import datetime, timezone
from sqlalchemy import text
from sqlalchemy.orm import Session
from app.db.session import create_db_engine
from app.auth.session_service import SessionService
from scripts.bootstrap_roles import bootstrap_roles

def bootstrap_operators(session, email, display_name="Bootstrap Admin"):
    now = datetime.now(timezone.utc).replace(tzinfo=None)
    row = session.execute(text("SELECT operator_id FROM operator WHERE external_id=:external_id"), {"external_id":email}).first()
    if row: operator_id = row[0]
    else:
        operator_id = str(uuid.uuid4())
        session.execute(text("INSERT INTO operator(operator_id,external_id,display_name,email,state,created_at,updated_at) VALUES(:id,:external_id,:name,:email,'active',:now,:now)"), {"id":operator_id,"external_id":email,"name":display_name,"email":email,"now":now})
    roles = bootstrap_roles(session); role_id = roles["admin"]
    assigned = session.execute(text("SELECT assignment_id FROM operator_role_assignment WHERE operator_id=:operator_id AND role_id=:role_id AND revoked_at IS NULL"), {"operator_id":operator_id,"role_id":role_id}).first()
    if not assigned:
        session.execute(text("INSERT INTO operator_role_assignment(assignment_id,operator_id,role_id,granted_by,granted_at) VALUES(:id,:operator_id,:role_id,:by,:now)"), {"id":str(uuid.uuid4()),"operator_id":operator_id,"role_id":role_id,"by":operator_id,"now":now})
    token = SessionService(session).issue_token(operator_id)
    return {"operator_id":operator_id,"token":token}

if __name__ == "__main__":
    email = os.environ.get("BOOTSTRAP_ADMIN_EMAIL")
    if not email: raise SystemExit("BOOTSTRAP_ADMIN_EMAIL is required")
    with Session(create_db_engine()) as db:
        result = bootstrap_operators(db,email); db.commit()
    print(f"operator_id={result['operator_id']}\nbearer_token={result['token']}")
