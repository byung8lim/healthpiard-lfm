"""운영자, 역할, 세션 SQL 저장소."""
import json
from datetime import datetime
from sqlalchemy import text

class AuthRepository:
    def __init__(self, session): self.session = session

    def insert_session(self, values):
        self.session.execute(text("INSERT INTO user_session (session_id,operator_id,token_hash,issued_at,expires_at,last_seen_at) VALUES (:session_id,:operator_id,:token_hash,:issued_at,:expires_at,:last_seen_at)"), values)

    def find_session(self, token_hash):
        return self.session.execute(text("SELECT s.*, o.state AS operator_state FROM user_session s JOIN operator o ON o.operator_id=s.operator_id WHERE s.token_hash=:token_hash"), {"token_hash": token_hash}).mappings().first()

    def touch_session(self, session_id, now):
        self.session.execute(text("UPDATE user_session SET last_seen_at=:now WHERE session_id=:id"), {"now": now, "id": session_id})

    def revoke_session(self, token_hash, now):
        return self.session.execute(text("UPDATE user_session SET revoked_at=:now WHERE token_hash=:token_hash AND revoked_at IS NULL"), {"now": now, "token_hash": token_hash}).rowcount > 0

    def purge_expired(self, now):
        return self.session.execute(text("DELETE FROM user_session WHERE expires_at<=:now OR revoked_at IS NOT NULL"), {"now": now}).rowcount

    def active_permissions(self, operator_id, now):
        rows = self.session.execute(text("""SELECT r.permissions, a.scope FROM operator_role_assignment a JOIN operator_role r ON r.role_id=a.role_id WHERE a.operator_id=:operator_id AND a.revoked_at IS NULL AND (a.expires_at IS NULL OR a.expires_at>:now)"""), {"operator_id": operator_id, "now": now}).mappings()
        return [(json.loads(row["permissions"]) if isinstance(row["permissions"], str) else row["permissions"], json.loads(row["scope"]) if isinstance(row["scope"], str) else row["scope"]) for row in rows]

    def insert_assignment(self, values):
        self.session.execute(text("INSERT INTO operator_role_assignment (assignment_id,operator_id,role_id,scope,granted_by,granted_at,expires_at) VALUES (:assignment_id,:operator_id,:role_id,:scope,:granted_by,:granted_at,:expires_at)"), {**values, "scope": json.dumps(values["scope"]) if values["scope"] is not None else None})

    def revoke_assignment(self, assignment_id, now):
        return self.session.execute(text("UPDATE operator_role_assignment SET revoked_at=:now WHERE assignment_id=:id AND revoked_at IS NULL"), {"now": now, "id": assignment_id}).rowcount > 0
