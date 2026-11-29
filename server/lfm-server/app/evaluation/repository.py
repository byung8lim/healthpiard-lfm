"""평가 저장소 CRUD; Phase 2 §3.3/§4, P1/P3/P4."""
import json
from sqlalchemy import text
from sqlalchemy.orm import Session
class EvaluationRepository:
    """평가 실행과 혼동 행렬을 관리한다."""
    def __init__(self,session:Session): self.session=session
    def create(self,v:dict)->None:
        """평가 작업을 큐에 넣는다. Phase 2 §4.8."""
        self.session.execute(text("INSERT INTO evaluation_run(evaluation_id,training_run_id,release_id,evaluation_type,triggered_by,status,config_version_id) VALUES(:id,:run,:release,:type,:trigger,'queued',:config)"),v)
    def add_matrix(self,v:dict)->None:
        """혼동 행렬 집계를 저장한다. Phase 2 §4.2."""
        self.session.execute(text("INSERT INTO confusion_matrix_entry(entry_id,evaluation_id,scope_type,scope_id,true_class_version_id,predicted_class_version_id,`count`,sample_ref_hash) VALUES(:id,:evaluation,:scope_type,:scope_id,:true,:predicted,:count,:sample)"),v)
    def matrix(self,evaluation_id:str):
        """평가 행렬 항목을 반환한다. Phase 2 §4.2."""
        return list(self.session.execute(text("SELECT * FROM confusion_matrix_entry WHERE evaluation_id=:id"),{"id":evaluation_id}).mappings())
