"""스냅샷 모델; Phase 2 §3.2/§9, P1/P2/P8."""
from datetime import datetime
from typing import Any
from pydantic import BaseModel, ConfigDict, Field

class DatasetSnapshot(BaseModel):
    """불변 데이터 분할 묶음이다. Phase 2 §3.2."""
    model_config=ConfigDict(frozen=True)
    snapshot_id:str; state:str; split_seed:int; config_version_id:str; preprocess_contract_id:str
    class_map_hash:str; item_count:int=0; created_by:str; created_at:datetime
    manifest_hash:str|None=None; state_changed_at:datetime|None=None

class DatasetSnapshotItem(BaseModel):
    """스냅샷 내 이미지와 할당의 분할이다. Phase 2 §3.2."""
    model_config=ConfigDict(frozen=True)
    item_id:str; snapshot_id:str; image_id:str; assignment_id:str; split:str; item_hash:str

class PreprocessContract(BaseModel):
    """모델 입력 전처리의 버전 계약이다. Phase 2 §3.2."""
    model_config=ConfigDict(frozen=True)
    contract_id:str; contract_version:str; spec_json:dict[str,Any]; spec_hash:str; state:str="draft"; created_at:datetime

class ModelMeta(BaseModel):
    """모델 아티팩트의 전처리·라벨맵 메타데이터다. Phase 2 §3.2."""
    model_config=ConfigDict(frozen=True)
    model_meta_id:str; artifact_hash:str; preprocess_contract_id:str; preprocess_contract_hash:str
    class_map_hash:str; runtime_requirements:dict[str,Any]; created_at:datetime
