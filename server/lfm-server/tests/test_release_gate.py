"""TC-REL-01, TC-REL-02 and TC-CFG-02 release gate boundaries."""
from contextlib import nullcontext

import pytest

from fastapi.testclient import TestClient

from app.api.routes import release
from app.main import app

from app.release.service import quality_gate


@pytest.mark.parametrize(
    ("config", "bleed", "c1", "c2", "class_count", "pending"),
    [
        ({}, [], True, True, True, []),
        ({"min_class_accuracy": 0.90}, [], False, True, True, []),
        ({"max_tflite_accuracy_drop": 0.02}, [], True, False, True, []),
        ({"min_release_class_count": 3}, [], True, True, False, []),
        ({}, ["b", "b"], True, True, True, ["b"]),
    ],
)
def test_gate_applies_configuration_to_evaluation_evidence(config, bleed, c1, c2, class_count, pending):
    # Given completed evidence for two Golden classes
    metrics = {"a": {"support": 10, "f1": 0.85, "accuracy_drop": 0.03},
               "b": {"support": 10, "f1": 0.95, "accuracy_drop": 0.0}}

    # When the release uses its current policy
    flags = quality_gate(metrics, config, bleed)

    # Then each quality condition is reported independently
    assert flags == {"c1_passed": c1, "c2_passed": c2,
                     "min_class_count_passed": class_count, "bleed_classes_pending": pending}


def test_exclusion_endpoint_returns_queued_rebuild(monkeypatch):
    # Given a release operator and an approved exclusion that can be queued
    db = object()
    monkeypatch.setattr(app.state, "services", {
        "engine": object(), "verify_token": lambda _: "operator",
        "capability_resolver": lambda actor, capability, scope: capability == "release.build",
    })
    monkeypatch.setattr(release, "transaction", lambda _: nullcontext(db))

    def queue(session, run, golden, actor):
        assert (session, run, golden, actor) == (db, "source", "golden", "operator")
        return "rebuild"

    monkeypatch.setattr(release.service, "queue_exclusion_rebuild", queue)

    # When the operator requests a rebuild
    response = TestClient(app).post("/api/v1/releases/build", headers={"Authorization": "Bearer test"},
                                    json={"training_run_id": "source", "golden_version_id": "golden",
                                          "trigger_reason": "bleed_exclusion"})

    # Then the API returns the new training run for tracking
    assert response.status_code == 202
    assert response.json() == {"run_id": "rebuild", "status": "queued"}


def test_bleed_exclusion_records_operator_approval(monkeypatch):
    # Given a release approver and a detected candidate.
    session = object()
    recorded = []
    monkeypatch.setattr(app.state, "services", {
        "engine": object(),
        "verify_token": lambda _: "operator",
        "capability_resolver": lambda actor, capability, scope: capability == "release.approve",
    })
    monkeypatch.setattr(release, "transaction", lambda _: nullcontext(session))

    def approve(db, candidate, actor, reason):
        recorded.append((db, candidate, actor, reason))
        return "approval-event"

    monkeypatch.setattr(release.service, "approve_bleed_exclusion", approve)

    # When the approver confirms the exclusion.
    response = TestClient(app).post(
        "/admin-api/releases/bleed/candidate/exclude",
        headers={"Authorization": "Bearer test"}, json={"reason": "Reviewed confusion matrix"},
    )

    # Then the API returns the durable approval reference.
    assert response.status_code == 201
    assert response.json() == {"approval_event_id": "approval-event"}
    assert recorded == [(session, "candidate", "operator", "Reviewed confusion matrix")]
