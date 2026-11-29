"""평가 엔진 자료 모델; Phase 2 §3.3/§4, P1/P3/P4."""
from datetime import datetime
from pydantic import BaseModel,ConfigDict,Field
class EvaluationRun(BaseModel):
    """평가 실행 상태다. Phase 2 §3.3/§4.8."""
    model_config=ConfigDict(frozen=True)
    evaluation_id:str; training_run_id:str; evaluation_type:str; triggered_by:str; status:str; config_version_id:str
    release_id:str|None=None; result_ref_hashes:list[str]|None=None; started_at:datetime|None=None; finished_at:datetime|None=None; error_code:str|None=None
class ConfusionMatrixEntry(BaseModel):
    """정답·예측 클래스별 집계다. Phase 2 §3.3/§4.2."""
    model_config=ConfigDict(frozen=True)
    entry_id:str; evaluation_id:str; scope_type:str; scope_id:str; true_class_version_id:str; predicted_class_version_id:str; count:int=Field(ge=0); sample_ref_hash:str|None=None
class BleedCandidate(BaseModel):
    """수식 A의 운영 검토 후보이며 자동 제외 결정이 아니다. Phase 2 §4.3/§9.1."""
    model_config=ConfigDict(frozen=True)
    candidate_id:str; evaluation_id:str; class_version_id:str; formula_version:str="A-v1"; score_f:float; contributing_classes:list[str]; operator_decision:str="pending"; hold_reason:str|None=None
class DeviceCertification(BaseModel):
    """검증된 기기·런타임 조합이다. Phase 2 §3.3/§4.4."""
    model_config=ConfigDict(frozen=True)
    certification_id:str; device_model:str; os_name:str; os_version_range:str; runtime_version:str; delegate:str; matrix_version:int; state:str; combination_hash:str
