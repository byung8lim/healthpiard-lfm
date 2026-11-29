"""Golden 저장소; Phase 2 §3.2/§9.6, P1."""
import json
from sqlalchemy import text
from sqlalchemy.orm import Session
class GoldenRepository:
    """Golden 후보·버전·항목 CRUD."""
    def __init__(self,session:Session): self.session=session
    def candidate(self,row:dict):
        """후보를 저장한다. Phase 2 §9.6."""
        self.session.execute(text("INSERT INTO golden_set_candidate(candidate_id,golden_version_id,class_version_id,image_id,assignment_id,state,added_by,added_at) VALUES(:id,NULL,:class,:image,:assignment,'pending',:actor,:now)"),row)
    def get_candidate(self,candidate_id:str):
        """후보를 조회한다. Phase 2 §9.6."""
        return self.session.execute(text("SELECT * FROM golden_set_candidate WHERE candidate_id=:id"),{"id":candidate_id}).mappings().first()
    def version(self,values:dict):
        """불변 Golden 버전을 기록한다. Phase 2 §9.6."""
        self.session.execute(text("INSERT INTO golden_set_version(golden_version_id,version_no,state,creation_mode,derived_from_snapshot_id,source_manifest_hash,curation_policy_version,class_map_hash,preprocess_contract_hash,item_count_by_class,overlap_check_hash,development_exposure_status,created_by,approved_by,approval_event_id,created_at,approved_at) VALUES(:id,:version,'approved',:mode,:snapshot,:manifest,:policy,:class_hash,:contract_hash,:counts,:overlap,:exposure,:creator,:approver,:event,:now,:now)"),values)
