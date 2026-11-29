"""5단계 중 Loading부터 Train까지 호출을 조율한다; Phase 2 §2/§3, P5/P8."""
from .loading import LoadingService
from .processing import ProcessingService
from .state_sync import record_state
from ..snapshot.service import create_snapshot
from ..training.service import create_run

class PipelineOrchestrator:
    """저장소와 DB 세션에 결합된 파이프라인 진입점."""
    def __init__(self, session, storage):
        self.session, self.storage = session, storage
        self.loading = LoadingService(session, storage); self.processing = ProcessingService(session)

    def ingest_image(self, upload_item: dict) -> dict:
        return self.loading.ingest_image(upload_item)

    def evaluate_quality(self, image_id: str, policy_version: str, metrics: dict, decision: str, reason_codes: list[str], run_id: str | None = None) -> dict:
        return self.processing.evaluate_quality(image_id, policy_version, metrics, decision, reason_codes, run_id)

    def trigger_snapshot(self, snapshot_request: dict) -> str:
        snapshot_id = create_snapshot(self.session, **snapshot_request)
        record_state(self.session, snapshot_id, "dataset_snapshot", snapshot_id, "draft", "validating", "snapshot_requested", snapshot_request.get("idempotency_key"))
        return snapshot_id

    def trigger_training(self, snapshot_id: str, config_version_id: str, **kwargs) -> str:
        run_id = create_run(self.session, snapshot_id=snapshot_id, config_version_id=config_version_id, **kwargs)
        record_state(self.session, run_id, "training_run", run_id, None, "queued", kwargs.get("trigger_reason", "user_request"), kwargs.get("idempotency_key"))
        return run_id
