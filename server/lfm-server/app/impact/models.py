"""영향 보고서 모델; Phase 2 §4.9/§9.7."""
from datetime import datetime
from pydantic import BaseModel,ConfigDict
class LabelChangeImpactReport(BaseModel):
    """클래스 변경 영향과 처리 상태다."""
    model_config=ConfigDict(frozen=True)
    report_id:str; change_type:str; source_class_version_ids:list[str]; target_class_version_id:str|None=None; label_mapping:dict|None=None
    affected_image_count:int; affected_golden_item_count:int; recommended_training_plan:str; resolved_state:str; assigned_to:str|None=None; last_state_changed_at:datetime
    assignment_id:str|None=None; scope_hash:str; affected_refs:dict; created_at:datetime
