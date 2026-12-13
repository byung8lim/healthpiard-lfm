import hashlib
import json
from io import BytesIO
from unittest.mock import MagicMock

import pytest
from fastapi.testclient import TestClient
from PIL import Image

from app.cycle.service import CycleService, completion_reason
from app.evaluation.preprocess_contract import verify_contract_match
from app.field_feedback.service import _strip_exif, get_for_verification, get_full_view
from app.main import app
from app.release.service import activate
from app.training.service import TrainingConflict, cancel_run, restart_run


@pytest.mark.parametrize(("quality", "iteration", "reason"), [
    (0.7, 2, None), (0.7, 3, "max_iterations"), (0.8, 3, "quality_reached"),
])
def test_auto_cycle_completion(quality, iteration, reason):
    assert completion_reason(quality, 0.8, iteration, 3) == reason


def test_auto_cycle_records_exhausted_budget(monkeypatch):
    session = MagicMock()
    cycle_result, run_result, comparison = MagicMock(), MagicMock(), MagicMock()
    session.execute.side_effect = [cycle_result, run_result, comparison]
    cycle_result.mappings().first.return_value = {
        "state": "active", "active_phase": "running_training", "state_version": 3,
        "target_classes": ["a"], "quality_target": 0.8, "max_iterations": 2,
    }
    run_result.mappings().first.return_value = {
        "run_id": "parent", "status": "succeeded", "iteration_no": 2,
    }
    comparison.scalar.return_value = {"a": {"f1": 0.7}}
    service = CycleService(session)
    change = MagicMock()
    monkeypatch.setattr(service, "_change", change)
    assert service.advance("cycle", "snapshot", "config", "golden", "actor") is None
    change.assert_called_once_with(
        "cycle", "actor", 3, "completed", "max_iterations", completion_reason="max_iterations",
    )


def test_training_cancel_is_idempotent():
    session = MagicMock()
    row = session.execute.return_value.mappings().first
    row.return_value = {"status": "running", "failure_code": None}
    cancel_run(session, "run", "actor")
    assert "failure_code='cancelled'" in str(session.execute.call_args_list[1].args[0])
    row.return_value = {"status": "failed", "failure_code": "cancelled"}
    session.execute.reset_mock()
    cancel_run(session, "run", "actor")
    assert session.execute.call_count == 1


def test_restart_requires_failed_run():
    session = MagicMock()
    session.execute.return_value.mappings().first.return_value = {"status": "running"}
    with pytest.raises(TrainingConflict):
        restart_run(session, "run", "actor")


@pytest.mark.parametrize(("size", "matches"), [(16, True), ([12, 16], True), (True, False), ([0, 1], False)])
def test_preprocessing_contract(size, matches):
    spec = {"input_size": size, "color_space": "RGB", "normalization": "0-1"}
    digest = hashlib.sha256(json.dumps(spec, sort_keys=True, separators=(",", ":")).encode()).hexdigest()
    if matches:
        verify_contract_match(spec, digest, digest)
        with pytest.raises(ValueError, match="checksum"):
            verify_contract_match(spec, digest, "different")
    else:
        with pytest.raises(ValueError, match="dimensions"):
            verify_contract_match(spec, digest, digest)


def test_release_activation_updates_policy_for_both_releases(monkeypatch):
    session = MagicMock()
    session.execute.return_value.scalar.side_effect = ["approved", 1]
    session.execute.return_value.rowcount = 1
    monkeypatch.setattr("app.release.service.check_gates", lambda *_: {"failed": False})
    activate(session, "new", "approved-event")
    queries = [str(call.args[0]) for call in session.execute.call_args_list]
    assert "release_activation_lock" in queries[0]
    assert "policy_version=policy_version+1" in queries[3]
    assert "status='active'" in queries[3] and "OR release_id=:id" in queries[3]
    assert "status='deprecated'" in queries[4]
    assert "status='active'" in queries[5]


def test_applicability_etag_invalidates_after_policy_change(monkeypatch):
    session = MagicMock()
    metadata = {
        "exception_scope": None, "status": "approved", "artifact_hash": "model",
        "label_map_hash": "labels", "preprocess_contract_hash": "contract", "policy_version": 1,
    }
    session.execute.return_value.mappings().first.return_value = metadata
    monkeypatch.setattr(app.state, "services", {"session": session})
    client = TestClient(app)
    path = "/api/v1/releases/release/applicability?device_cert_id=device"
    response = client.get(path)
    assert response.status_code == 200
    conditional = {"If-None-Match": response.headers["ETag"]}
    assert client.get(path, headers=conditional).status_code == 304
    metadata.update(status="active", policy_version=2)
    changed = client.get(path, headers=conditional)
    assert changed.status_code == 200
    assert changed.headers["ETag"] != conditional["If-None-Match"]
    assert changed.json()["status"] == "active"


def test_feedback_image_metadata_is_removed():
    exif = Image.Exif()
    exif[270] = "private description"
    exif[274] = 6
    original = BytesIO()
    Image.new("RGB", (8, 4)).save(original, format="JPEG", exif=exif)
    with Image.open(BytesIO(_strip_exif(original.getvalue()))) as image:
        assert not image.getexif()
        assert image.size == (4, 8)


def test_feedback_cannot_switch_from_full_to_blind_or_back():
    session = MagicMock()
    session.execute.return_value.mappings().first.return_value = {
        "retention_state": "held", "verification_image_object_key": "clean-image",
    }
    session.execute.return_value.scalar.return_value = 1
    with pytest.raises(PermissionError):
        get_for_verification(session, "event", "actor")
    with pytest.raises(PermissionError):
        get_full_view(session, "event", "actor", {"quality_owner"})
