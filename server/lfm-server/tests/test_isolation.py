from datetime import datetime,timezone,timedelta
import pytest
from app.isolation.service import check_access
class FakeSession:
 def __init__(self,allowed):self.allowed=allowed;self.audited=False
 def execute(self,*args):
  self.audited=True
  if 'SELECT 1' in str(args[0]): return self
  return self
 def first(self):return (1,) if self.allowed else None
def test_default_deny_and_audit():
 s=FakeSession(False)
 with pytest.raises(PermissionError):check_access(s,'p','i','inspect','h')
 assert s.audited
def test_valid_approval_scope_passes():check_access(FakeSession(True),'p','i','inspect','h')
def test_expired_scope_denied_by_query_predicate():
 from app.isolation.repository import IsolationRepository
 class S:
  def execute(self,query,params):self.query=str(query);return self
  def first(self):return None
 s=S(); assert not IsolationRepository(s).permits('p','i','inspect','h',datetime.now(timezone.utc)) and 'expires_at>:n' in s.query
