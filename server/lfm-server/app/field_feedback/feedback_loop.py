"""검증·승인된 현장 피드백을 Loading 재진입 후보로 변환한다."""
import json
from uuid import uuid4
from sqlalchemy import text

class FeedbackLoopService:
    """현장 피드백과 학습 입력 사이의 승인된 폐곡선을 제공한다."""
    def __init__(self,session,storage=None): self.session,self.storage=session,storage

    def eligible_events(self)->list:
        """검증 결과가 확정되고 승인 이벤트가 연결된 피드백만 조회한다."""
        return list(self.session.execute(text("SELECT f.*,v.verified_class_version_id,v.verification_id FROM field_feedback_event f JOIN field_feedback_verification v ON v.event_id=f.event_id AND v.decision IN ('agree','disagree') AND v.verified_class_version_id IS NOT NULL JOIN approval_event a ON a.subject_id=f.event_id AND a.decision='approve' WHERE f.retention_state='held' ORDER BY f.created_at" )).mappings().all())

    def convert_to_loading_candidate(self,event_id:str,target_class_version_id:str,approval_event_id:str)->str:
        """피드백 이미지 객체를 복제하고 승인된 class_assignment를 생성한다."""
        row=self.session.execute(text("SELECT f.*,v.verified_class_version_id FROM field_feedback_event f JOIN field_feedback_verification v ON v.event_id=f.event_id AND v.verified_class_version_id IS NOT NULL WHERE f.event_id=:id ORDER BY v.created_at DESC LIMIT 1"),{"id":event_id}).mappings().first()
        if not row: raise LookupError("검증 완료된 피드백을 찾을 수 없습니다")
        approval=self.session.execute(text("SELECT approval_event_id FROM approval_event WHERE approval_event_id=:id AND subject_id=:event AND decision='approve'"),{"id":approval_event_id,"event":event_id}).scalar()
        if not approval: raise ValueError("피드백 재학습 승인 이벤트가 유효하지 않습니다")
        if target_class_version_id!=row["verified_class_version_id"]: raise ValueError("대상 클래스가 검증 결과와 일치하지 않습니다")
        source_key=row["verification_image_object_key"] or row["object_key"]
        if not source_key: raise ValueError("피드백 이미지 객체가 없습니다")
        if not self.storage: raise ValueError("이미지 복제를 위해 storage adapter가 필요합니다")
        data=self.storage.get(source_key)
        digest=__import__('hashlib').sha256(data).hexdigest(); object_key=f"objects/images/{digest[:2]}/{digest}.bin"; self.storage.put(object_key,data)
        image_id=str(uuid4()); assignment_id=str(uuid4())
        self.session.execute(text("INSERT INTO image_object(image_id,sha256,object_key,source_type,mime_type,byte_size,capture_metadata) VALUES(:id,:hash,:key,'feedback-derived','application/octet-stream',:size,:metadata)"),{"id":image_id,"hash":digest,"key":object_key,"size":len(data),"metadata":json.dumps({"source_feedback_event_id":event_id})})
        self.session.execute(text("INSERT INTO class_assignment(assignment_id,image_id,class_version_id,valid_from,label_source,approval_event_id) VALUES(:id,:image,:class,NOW(),'operator',:approval)"),{"id":assignment_id,"image":image_id,"class":target_class_version_id,"approval":approval_event_id})
        return {"candidate_image_id":image_id,"assignment_id":assignment_id}
