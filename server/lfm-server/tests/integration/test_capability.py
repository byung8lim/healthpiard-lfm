from uuid import uuid4

import pytest
from fastapi.testclient import TestClient

from app.api.routes import field_feedback, training
from app.main import app


@pytest.fixture
def client(monkeypatch):
    operator_id = str(uuid4())
    services = {"verify_token": {operator_id: operator_id}.get, "session": object()}
    monkeypatch.setattr(app.state, "services", services)
    with TestClient(app, headers={"Authorization": f"Bearer {operator_id}"}) as client:
        yield client, services, operator_id


@pytest.mark.parametrize(
    "allowed, authorization, expected_status",
    [(None, True, 403), (False, True, 403), (True, True, 200), (True, False, 403)],
)
def test_training_create_capability(client, monkeypatch, allowed, authorization, expected_status):
    http, services, operator_id = client
    checks = []
    created = []

    def resolve(actor, capability, scope):
        checks.append((actor, capability, scope))
        return allowed

    def create_run(session, **kwargs):
        created.append((session, kwargs["requested_by"]))
        return "run-id"

    if allowed is not None:
        services["capability_resolver"] = resolve
    if not authorization:
        del http.headers["Authorization"]
    monkeypatch.setattr(training, "create_run", create_run)

    response = http.post("/admin-api/training-runs", json={
        "snapshot_id": "snapshot",
        "config_version_id": "config",
        "phase_plan": "plan",
        "trigger_reason": "manual",
        "target_class_version_ids": ["class-version"],
        "idempotency_key": "request-id",
    })

    assert response.status_code == expected_status
    expected_checks = [(operator_id, "training:create", None)] if authorization and allowed is not None else []
    assert checks == expected_checks
    if expected_status == 200:
        assert response.json() == {"run_id": "run-id"}
        assert created == [(services["session"], operator_id)]
    else:
        assert response.json() == {"detail": "capability denied"}
        assert not created


def test_admin_get_without_capability_resolver(client, monkeypatch):
    http, services, operator_id = client

    def get_for_verification(session, event_id, actor):
        assert session is services["session"]
        assert actor == operator_id
        return {"event_id": event_id}

    monkeypatch.setattr(field_feedback.service, "get_for_verification", get_for_verification)
    response = http.get("/admin-api/field-feedback/event-id/for-verification")

    assert response.status_code == 200
    assert response.json() == {"event_id": "event-id"}
