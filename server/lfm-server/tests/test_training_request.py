"""TC-TRAIN-01: verify the versioned request contract."""
from contextlib import nullcontext
from uuid import uuid4

from fastapi.testclient import TestClient

from app.api.routes import training
from app.main import app


def test_training_request_returns_queued_run(monkeypatch):
    # Given a training operator and a published configuration
    snapshot_id, config_version_id, run_id = [str(uuid4()) for _ in range(3)]
    monkeypatch.setattr(app.state, "services", {
        "engine": object(),
        "verify_token": lambda _: "operator",
        "capability_resolver": lambda actor, capability, scope: capability == "training.start",
    })
    monkeypatch.setattr(training, "transaction", lambda _: nullcontext(object()))

    def enqueue(session, snapshot_id_arg, config_version_id_arg, phase_plan, actor):
        assert (snapshot_id_arg, config_version_id_arg) == (snapshot_id, config_version_id)
        assert actor == "operator"
        return run_id

    monkeypatch.setattr(training, "queue_training_request", enqueue, raising=False)

    # When a user requests training through the versioned endpoint
    response = TestClient(app).post(
        "/api/v1/training", headers={"Authorization": "Bearer test"}, json={
            "snapshot_id": snapshot_id, "config_version_id": config_version_id,
            "phase_plan": "full_pretrain_then_integrate", "trigger_reason": "user_request",
        }
    )

    # Then the API returns the queued run identifier
    assert response.status_code == 201
    assert response.json() == {"run_id": run_id, "status": "queued"}
