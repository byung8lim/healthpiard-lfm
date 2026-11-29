"""Golden Set 모델; Phase 2 §3.2/§9.6, P1."""
from datetime import datetime
from pydantic import BaseModel,ConfigDict,Field
class GoldenSetVersion(BaseModel):
    """불변 Golden 버전이다. Phase 2 §9.6."""
    model_config=ConfigDict(frozen=True)
    golden_version_id:str; version_no:int; state:str; creation_mode:str; derived_from_snapshot_id:str|None=None; source_manifest_hash:str
    curation_policy_version:str; class_map_hash:str; preprocess_contract_hash:str; item_count_by_class:dict[str,int]
    overlap_check_hash:str; development_exposure_status:str; created_by:str; approved_by:str|None=None; approval_event_id:str|None=None
    created_at:datetime; approved_at:datetime|None=None
class GoldenSetItem(BaseModel):
    """발행된 골든 이미지와 검증 라벨이다. Phase 2 §9.6."""
    model_config=ConfigDict(frozen=True)
    golden_item_id:str; golden_version_id:str; image_id:str; assignment_id:str; byte_hash:str; label_verification_state:str; label_verified_by:str|None=None; inclusion_reason:str|None=None
class GoldenSetCandidate(BaseModel):
    """큐레이션 대기 항목이다. Phase 2 §9.6."""
    model_config=ConfigDict(frozen=True)
    candidate_id:str; golden_version_id:str|None=None; class_version_id:str; image_id:str; assignment_id:str; state:str; added_by:str; added_at:datetime; reviewed_by:str|None=None; reviewed_at:datetime|None=None; rejection_reason:str|None=None
