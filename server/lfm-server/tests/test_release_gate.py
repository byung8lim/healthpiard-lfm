"""TC-REL-01, TC-REL-02 and TC-CFG-02 release gate boundaries."""
from contextlib import nullcontext

import pytest
from contextlib import nullcontext

from fastapi.testclient import TestClient

from app.api.routes import release
from app.main import app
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

    def queue(session, run, actor):
        assert (session, run, actor) == (db, "source", "operator")
        return "rebuild"

    monkeypatch.setattr(release.service, "queue_exclusion_rebuild", queue)

    # When the operator requests a rebuild
    response = TestClient(app).post("/api/v1/releases/build", headers={"Authorization": "Bearer test"},
                                    json={"training_run_id": "source", "golden_version_id": "golden",
                                          "trigger_reason": "bleed_exclusion"})

    # Then the API returns the new training run for tracking
    assert response.status_code == 202
    assert response.json() == {"run_id": "rebuild", "status": "queued"}
def test_approved_bleed_rebuild_is_queued_through_build_api(monkeypatch):
    # Given a release builder and a source run with an approved exclusion.
    session = object()
    recorded = []
    monkeypatch.setattr(app.state, "services", {
        "engine": object(),
        "verify_token": lambda _: "operator",
        "capability_resolver": lambda actor, capability, scope: capability == "release.build",
    })
    monkeypatch.setattr(release, "transaction", lambda _: nullcontext(session))

    def queue_rebuild(db, run_id, actor):
        recorded.append((db, run_id, actor))
        return "rebuild-run"

    monkeypatch.setattr(release.service, "queue_exclusion_rebuild", queue_rebuild)

    # When the caller requests a rebuild for an exclusion.
    response = TestClient(app).post(
        "/api/v1/releases/build", headers={"Authorization": "Bearer test"},
        json={"training_run_id": "source-run", "golden_version_id": "golden",
              "trigger_reason": "bleed_exclusion"},
    )

    # Then the build delegates to retraining and reports the queued run.
    assert response.status_code == 202
    assert response.json() == {"run_id": "rebuild-run", "status": "queued"}
    assert recorded == [(session, "source-run", "operator")]
