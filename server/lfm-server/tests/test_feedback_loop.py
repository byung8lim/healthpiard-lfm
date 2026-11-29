from app.field_feedback.feedback_loop import FeedbackLoopService
import pytest

class Result:
    def scalar(self): return None
    def mappings(self): return self
    def first(self): return None
    def all(self): return []
class Session:
    def execute(self,query,*args,**kwargs):
        if 'approval_event' in str(query): return Result()
        if 'SELECT f.*,v.verified_class_version_id' in str(query):
            return type('RowResult',(),{'mappings':lambda self:self,'first':lambda self:{'event_id':'e','verified_class_version_id':'c','object_key':'key','verification_image_object_key':None}})()
        return Result()

def test_unverified_event_is_not_eligible():
    assert FeedbackLoopService(Session()).eligible_events()==[]

def test_conversion_rejects_missing_verified_event():
    class Missing(Session):
        def execute(self,query,*args,**kwargs): return Result()
    with pytest.raises(LookupError): FeedbackLoopService(Missing()).convert_to_loading_candidate('e','c','a')

def test_feedback_loop_requires_storage():
    assert FeedbackLoopService(Session()).storage is None

def test_feedback_loop_has_candidate_conversion_entrypoint():
    with pytest.raises(ValueError,match='승인 이벤트'):
        FeedbackLoopService(Session(),object()).convert_to_loading_candidate('e','c','invalid')
