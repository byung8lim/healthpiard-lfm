"""해시된 Bearer 세션 발급·검증·폐기."""
import hashlib
import secrets
import uuid
from datetime import datetime, timedelta, timezone
from app.auth.repository import AuthRepository

def _now(): return datetime.now(timezone.utc).replace(tzinfo=None)
def _digest(token): return hashlib.sha256(token.encode("utf-8")).hexdigest()

class SessionService:
    def __init__(self, session): self.repo = AuthRepository(session)
    def issue_token(self, operator_id, ttl_hours=24):
        token = secrets.token_urlsafe(32); now = _now()
        self.repo.insert_session({"session_id": str(uuid.uuid4()), "operator_id": operator_id, "token_hash": _digest(token), "issued_at": now, "expires_at": now + timedelta(hours=ttl_hours), "last_seen_at": now})
        return token
    def verify_token(self, raw_token):
        if not raw_token: return None
        row = self.repo.find_session(_digest(raw_token)); now = _now()
        if not row or row["operator_state"] != "active" or row["revoked_at"] is not None or row["expires_at"] <= now: return None
        self.repo.touch_session(row["session_id"], now)
        return row["operator_id"]
    def revoke(self, raw_token): return self.repo.revoke_session(_digest(raw_token), _now()) if raw_token else False
    def purge_expired(self): return self.repo.purge_expired(_now())

def issue_token(session, operator_id, ttl_hours=24): return SessionService(session).issue_token(operator_id, ttl_hours)
def verify_token(session, raw_token): return SessionService(session).verify_token(raw_token)
def revoke(session, raw_token): return SessionService(session).revoke(raw_token)
def purge_expired(session): return SessionService(session).purge_expired()
