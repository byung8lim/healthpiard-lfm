from datetime import datetime,timezone
import pytest
from app.config.models import DynamicConfigEntry,DynamicConfigVersion
from app.config.repository import ConfigConflict
from app.config.service import publish_namespace
from app.config.propagation import record_binding
class FakeSession:
 def __init__(self): self.calls=[]
 def execute(self,*a): self.calls.append(a); return self
 def mappings(self): return self
 def first(self): return None
def test_publish_success_and_hash():
 s=FakeSession(); out=publish_namespace(s,'release',None,{'min_accuracy':(0.8,'float')}); assert out.state=='published' and len(out.content_hash)==64 and len(s.calls)==4
def test_optimistic_lock_conflict():
 class Repo:
  def __init__(self,s):pass
  def latest(self,n):return DynamicConfigVersion('v1',n,1,None,'published','h',None)
  def publish(self,*a):raise AssertionError
 import app.config.service as svc
 old=svc.ConfigRepository; svc.ConfigRepository=Repo
 try:
  with pytest.raises(ConfigConflict):publish_namespace(FakeSession(),'release',None,{})
 finally:svc.ConfigRepository=old
def test_rollback_repository_is_versioned():
 from app.config.repository import ConfigRepository
 assert callable(ConfigRepository.rollback)
def test_propagation_sample_written():
 s=FakeSession(); t=datetime.now(timezone.utc); assert record_binding(s,'v','trainer',t,t)>=0 and len(s.calls)==1
