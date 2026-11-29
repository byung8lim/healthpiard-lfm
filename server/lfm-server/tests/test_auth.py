"""인증 도메인 단위 테스트."""
from datetime import datetime, timedelta
from app.auth.session_service import _digest
from app.auth.role_service import RoleService

class FakeRepo:
    def __init__(self): self.rows={}; self.permissions=[]
    def insert_session(self, row): self.rows[row["token_hash"]]={**row,"revoked_at":None,"operator_state":"active"}
    def find_session(self, digest): return self.rows.get(digest)
    def touch_session(self, sid, now): pass
    def revoke_session(self, digest, now):
        row=self.rows.get(digest)
        if not row or row["revoked_at"]: return False
        row["revoked_at"]=now; return True
    def purge_expired(self, now): return 0
    def active_permissions(self, operator_id, now): return self.permissions
    def insert_assignment(self, values): self.assignment=values
    def revoke_assignment(self, assignment_id, now): return True

def test_token_issue_verify_expire_and_revoke(monkeypatch):
    import app.auth.session_service as module
    now=datetime(2026,1,1); monkeypatch.setattr(module,"_now",lambda:now)
    service=module.SessionService.__new__(module.SessionService); service.repo=FakeRepo()
    # Exercise stored digest contract independently from a database driver.
    token="opaque-test-token"; service.repo.insert_session({"session_id":"s","operator_id":"o","token_hash":_digest(token),"issued_at":now,"expires_at":now+timedelta(hours=1)})
    assert service.verify_token(token)=="o"
    assert len(_digest(token))==64
    assert service.revoke(token) is True and service.verify_token(token) is None
    expired="expired"; service.repo.insert_session({"session_id":"e","operator_id":"o","token_hash":_digest(expired),"issued_at":now-timedelta(hours=2),"expires_at":now-timedelta(hours=1)})
    assert service.verify_token(expired) is None

def test_capability_scope_and_admin_wildcard():
    service=RoleService.__new__(RoleService); repo=FakeRepo(); service.repo=repo
    repo.permissions=[(["field_feedback.for_verification"],{"release_id":"r1"})]
    assert service.has_capability("o","field_feedback.for_verification",{"release_id":"r1"})
    assert not service.has_capability("o","field_feedback.for_verification",{"release_id":"r2"})
    repo.permissions=[(["*"],None)]
    assert service.has_capability("o","golden.version.approve")
