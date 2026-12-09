"""역할, 설정, 운영자 초기화를 순서대로 수행한다."""
import os
from sqlalchemy.orm import Session
from app.db.session import create_db_engine
from scripts.bootstrap_config import bootstrap_config
from scripts.bootstrap_roles import bootstrap_roles
from scripts.bootstrap_operators import bootstrap_operators

def bootstrap_all(session, email):
    roles = bootstrap_roles(session)
    config = bootstrap_config(session)
    operator = bootstrap_operators(session, email)
    return {"config":config,"roles":roles,"operator":operator}

if __name__ == "__main__":
    email = os.environ.get("BOOTSTRAP_ADMIN_EMAIL")
    if not email: raise SystemExit("BOOTSTRAP_ADMIN_EMAIL is required")
    with Session(create_db_engine()) as db:
        result = bootstrap_all(db,email); db.commit()
    print(f"operator_id={result['operator']['operator_id']}\nbearer_token={result['operator']['token']}")
