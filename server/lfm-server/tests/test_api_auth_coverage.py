"""Verify authentication and capability enforcement at real HTTP routes (P2/P8)."""

from unittest.mock import Mock

import pytest
from fastapi.testclient import TestClient

from app.api.routes import applicability, cycle, field_feedback, golden, impact, isolation, release, training
from app.main import app


REASON = {"reason": "test", "idempotency_key": "request"}
ROUTES = [
    ("GET", "/api/v1/releases/r/applicability?device_cert_id=d", "release.applicability.view", None, 200),
    ("POST", "/admin-api/cycles/c/pause", "cycle.control", {"state_version": 1}, 200),
    ("POST", "/admin-api/cycles/c/resume", "cycle.control", {"state_version": 1}, 200),
    ("POST", "/admin-api/cycles/c/abort", "cycle.control", {"state_version": 1}, 200),
    ("GET", "/admin-api/field-feedback/e/for-verification", "field_feedback.for_verification", None, 200),
    ("GET", "/admin-api/field-feedback/e/full-view", "field_feedback.full_view", None, 200),
    ("POST", "/admin-api/field-feedback/e/blind-verifications", "field_feedback.blind_verification_submit",
     {"decision": "accept"}, 200),
    ("POST", "/admin-api/field-feedback/e/retraining-candidates", "field_feedback.blind_verification_submit",
     {"target_class_id": "c", "approval_event_id": "a"}, 201),
    ("POST", "/admin-api/golden-sets/candidates", "golden.candidate.create",
     {"class_version_id": "c", "image_ids": ["i"]}, 200),
    ("POST", "/admin-api/golden-sets/versions", "golden.version.approve",
     {"candidate_ids": ["c"], **REASON}, 200),
    ("POST", "/admin-api/golden-sets/bootstrap-from-hold-out-split", "golden.version.approve",
     {"snapshot_id": "s", "development_exposure_status": "isolated"}, 201),
    ("GET", "/admin-api/classes/c/merge-impact", "impact.view", None, 200),
    ("GET", "/admin-api/impact-reports", "impact.view", None, 200),
    ("PATCH", "/admin-api/impact-reports/r/assign", "impact.manage", {"assignee_id": "o"}, 200),
    ("PATCH", "/admin-api/impact-reports/r/state", "impact.manage", {"resolved_state": "resolved"}, 200),
    ("POST", "/admin-api/isolation/bulk-approvals", "isolation.bulk_approve",
     {"mode": "hash", "payload": {}, **REASON}, 200),
    ("POST", "/admin-api/releases/build", "release.build",
     {"training_run_id": "t", "golden_version_id": "g", "device_matrix_version_id": 1,
      "artifact_hash": "a" * 64, "preprocess_contract_hash": "b" * 64, "label_map_hash": "c" * 64}, 200),
    ("POST", "/admin-api/releases/r/approvals", "release.approve", {"decision": "approve", "reason": "test"}, 200),
    ("POST", "/admin-api/releases/r/activate", "release.activate", {"approval_event_id": "a"}, 200),
    ("POST", "/admin-api/training-runs", "training.run.create",
     {"snapshot_id": "s", "config_version_id": "v", "phase_plan": "pretrain",
      "trigger_reason": "manual", "target_class_version_ids": ["c"], "idempotency_key": "request"}, 200),
]


@pytest.fixture
def http_client(monkeypatch):
    monkeypatch.setattr(app, "middleware_stack", None)
    session = Mock()
    session.execute.return_value.mappings.return_value.all.return_value = []
    monkeypatch.setattr(app.state, "services", {
        "session": session,
        "verify_token": {"allowed": "authorized", "denied": "unauthorized"}.get,
    })
    monkeypatch.setattr(applicability, "get_applicability", lambda *_: {"etag": '"model"', "applicable": True})
    monkeypatch.setattr(cycle, "CycleService", lambda _: Mock(pause=Mock(return_value=2),
                                                           resume=Mock(return_value=2),
                                                           abort=Mock(return_value=2)))
    monkeypatch.setattr(field_feedback.service, "get_for_verification", lambda *_: {})
    monkeypatch.setattr(field_feedback.service, "get_full_view", lambda *_: {})
    monkeypatch.setattr(field_feedback.service, "submit_blind_verification", lambda *_: "verification")
    feedback_loop = Mock()
    feedback_loop.convert_to_loading_candidate.return_value = {"candidate_id": "candidate"}
    monkeypatch.setattr(field_feedback, "FeedbackLoopService", lambda *_: feedback_loop)
    monkeypatch.setattr(golden.service, "add_candidate", lambda *_: ["candidate"])
    monkeypatch.setattr(golden.service, "publish_version", lambda *_: "golden")
    monkeypatch.setattr(golden.service, "bootstrap_from_hold_out_split", lambda *_: "golden")
    monkeypatch.setattr(impact, "assign_to", lambda *_: None)
    monkeypatch.setattr(impact, "update_state", lambda *_: None)
    bulk_approval = Mock()
    bulk_approval.create.return_value = {"approval_event_id": "approval"}
    monkeypatch.setattr(isolation, "BulkApprovalService", lambda _: bulk_approval)
    monkeypatch.setattr(release.service, "build_candidate", lambda *_, **__: "release")
    monkeypatch.setattr(release.service, "approve", lambda *_: "approval")
    monkeypatch.setattr(release.service, "activate", lambda *_: None)
    monkeypatch.setattr(training, "create_run", lambda *_, **__: "training")
    with TestClient(app) as client:
        yield client


@pytest.mark.parametrize("token,status", [(None, 401), ("denied", 403), ("allowed", None)],
                         ids=["missing-token", "missing-capability", "allowed"])
@pytest.mark.parametrize("method,path,capability,body,success", ROUTES,
                         ids=[f"{method} {path}" for method, path, *_ in ROUTES])
def test_route_authorization(http_client, method, path, capability, body, success, token, status):
    resolver = Mock(side_effect=lambda actor, requested: (actor, requested) == ("authorized", capability))
    app.state.services["capability_resolver"] = resolver
    headers = {"Authorization": f"Bearer {token}"} if token else {}
    response = http_client.request(method, path, headers=headers, json=body)
    assert response.status_code == (status if status is not None else success), response.text
    if token is None:
        resolver.assert_not_called()
    else:
        actor = "authorized" if token == "allowed" else "unauthorized"
        resolver.assert_called_once_with(actor, capability)
