"""training_run 모델; Phase 2 §3.3/§9.1·§9.7."""
from datetime import datetime
from pydantic import BaseModel,ConfigDict
class TrainingRun(BaseModel):
    """학습 계보·계획·상태를 보존한다."""
    model_config=ConfigDict(frozen=True)
    run_id:str; snapshot_id:str; config_version_id:str; config_version_bound_at:datetime; status:str; phase_plan:str; trigger_reason:str
    cycle_id:str|None=None; iteration_no:int=1; parent_run_id:str|None=None; phase_statuses:dict; checkpoint_refs:dict
    model_artifact_hash:str|None=None; started_at:datetime|None=None; finished_at:datetime|None=None; failure_code:str|None=None
    source_run_id:str|None=None; source_artifact_hash:str|None=None; backbone_hash:str|None=None
    exclusion_approval_event_id:str|None=None; target_class_version_ids:list[str]; source_merge_version_id:str|None=None; source_impact_report_id:str|None=None
