import pytest
from app.approval.models import ApprovalEvent
from app.approval.repository import ApprovalRepository
from app.approval.service import create_event,get_event
class Fake:
 def __init__(self):self.event=None
 def insert(self,e):self.event=e
 def get(self,i):return self.event if self.event and self.event.approval_event_id==i else None
def test_create_and_get():
 r=Fake(); i=create_event(r,'config','namespace','release','actor','approve','ok',[]); assert get_event(r,i).subject_id=='release'
def test_mutation_rejected():
 r=ApprovalRepository(None)
 with pytest.raises(PermissionError):r.update()
 with pytest.raises(PermissionError):r.delete()
