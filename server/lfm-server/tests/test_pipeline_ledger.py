import pytest
from app.ledger.service import record_transition
class Repo:
 def __init__(self):self.entries={};self.session=self
 def insert(self,e):
  k=(e.run_id,e.idempotency_key)
  if k in self.entries:return False
  self.entries[k]=e;return True
 def execute(self,*a,**kw):return self
 def scalar_one(self):return next(iter(self.entries.values())).ledger_id
def test_transition_and_idempotency():
 r=Repo(); a=record_transition(r,'r','ingest','e',None,'received','service','upload','k'); b=record_transition(r,'r','ingest','e',None,'received','service','upload','k'); assert a==b and len(r.entries)==1
def test_invalid_transition():
 with pytest.raises(ValueError):record_transition(Repo(),'','','',None,'','robot','','k')
