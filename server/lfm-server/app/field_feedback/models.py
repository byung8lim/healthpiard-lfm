"""현장 피드백 모델; Phase 2 §3.4/§9.2."""
from datetime import datetime
from pydantic import BaseModel,ConfigDict
class FieldFeedbackEvent(BaseModel):
    """현장 추론 증거와 원본·EXIF 제거본 참조다."""
    model_config=ConfigDict(frozen=True)
    event_id:str; release_id:str; installation_token_hash:str; device_certification_id:str; contract_hash:str; input_sha256:str; predicted_class_version_id:str; score_vector:list[float]; retention_state:str; created_at:datetime
    golden_item_id:str|None=None; self_label_version_id:str|None=None; object_key:str|None=None; verification_image_object_key:str|None=None; tombstone_ref:str|None=None
class FieldFeedbackVerification(BaseModel):
    """맹검 판정 결과다."""
    model_config=ConfigDict(frozen=True)
    verification_id:str; event_id:str; verifier_id:str; verified_class_version_id:str|None=None; decision:str; blinded:bool; created_at:datetime
class FieldFeedbackTombstone(BaseModel):
    """삭제 증적을 보존한다."""
    model_config=ConfigDict(frozen=True)
    tombstone_id:str; original_object_key_hash:str; deleted_at:datetime; deleted_by:str; legal_basis_ref:str|None=None; consent_withdrawal_ref:str|None=None; backup_purged_at:datetime|None=None
