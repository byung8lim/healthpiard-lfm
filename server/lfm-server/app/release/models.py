"""릴리스 도메인 모델; Phase 2 §3.3/§9.5."""
from datetime import datetime
from pydantic import BaseModel,ConfigDict
class ModelRelease(BaseModel):
    """모델 릴리스 상태다."""
    model_config=ConfigDict(frozen=True)
    release_id:str; training_run_id:str; golden_version_id:str; artifact_hash:str; status:str; created_at:datetime; activated_at:datetime|None=None; deprecated_at:datetime|None=None; revoked_at:datetime|None=None
class ReleaseMeta(BaseModel):
    """클라이언트 전달 메타와 예외 범위다."""
    model_config=ConfigDict(frozen=True)
    release_id:str; preprocess_contract_hash:str; label_map_hash:str; device_matrix_version:int; gate_flags:dict; exception_scope:dict|None=None; policy_version:int
class ReleaseApproval(BaseModel):
    """릴리스 승인 결정이다."""
    model_config=ConfigDict(frozen=True)
    release_approval_id:str; release_id:str; approval_event_id:str; decision:str; exception_scope:dict|None=None; exclusion_strategy:str|None=None; exclusion_target_class_ids:list[str]|None=None; created_at:datetime
