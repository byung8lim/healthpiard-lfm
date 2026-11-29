"""학습 실행 저장소; Phase 2 §3.3/§9.1·§9.7."""
import json
from sqlalchemy import text
from sqlalchemy.orm import Session
class TrainingRepository:
    """학습 실행을 저장하고 계보를 조회한다."""
    def __init__(self,session:Session): self.session=session
    def create(self,v:dict)->None:
        """실행을 저장한다. Phase 2 §3.3."""
        self.session.execute(text("INSERT INTO training_run(run_id,snapshot_id,config_version_id,config_version_bound_at,cycle_id,iteration_no,parent_run_id,phase_statuses,checkpoint_refs,status,phase_plan,trigger_reason,source_run_id,source_artifact_hash,backbone_hash,exclusion_approval_event_id,target_class_version_ids,source_merge_version_id,source_impact_report_id) VALUES(:id,:snapshot,:config,:bound,:cycle,:iteration,:parent,:phases,:checkpoints,'queued',:plan,:trigger,:source_run,:source_hash,:backbone,:approval,:targets,:merge,:impact)"),{**v,"phases":json.dumps(v["phases"]),"checkpoints":json.dumps(v["checkpoints"]),"targets":json.dumps(v["targets"])})
    def get(self,run_id:str):
        """실행 한 건을 조회한다. Phase 2 §3.3."""
        return self.session.execute(text("SELECT * FROM training_run WHERE run_id=:id"),{"id":run_id}).mappings().first()
