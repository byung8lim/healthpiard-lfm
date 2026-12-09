"""Cycle 3 HTTP route smoke tests; Phase 2 §2.6, P8."""
from fastapi.testclient import TestClient
from app.main import app

def test_health_route():
    assert TestClient(app).get("/health").json()=={"status":"ok"}

def test_openapi_contains_primary_routes():
    paths=app.openapi()["paths"]
    assert "/api/v1/releases/{release_id}/applicability" in paths
    assert "/admin-api/training-runs" in paths
    assert "/admin-api/impact-reports/{report_id}/state" in paths
    assert "/admin-api/isolation/bulk-approvals" in paths
    assert "/admin-api/golden-sets/bootstrap-from-hold-out-split" in paths

def test_cycle_control_routes_are_registered():
    paths=app.openapi()["paths"]
    assert "/admin-api/cycles/{cycle_id}/pause" in paths
    assert "/admin-api/cycles/{cycle_id}/resume" in paths
    assert "/admin-api/cycles/{cycle_id}/abort" in paths

def test_feedback_route_requires_bearer(monkeypatch):
    monkeypatch.setenv("BEARER_TOKEN","secret")
    response=TestClient(app).get("/admin-api/field-feedback/e/for-verification")
    assert response.status_code==401

def test_authenticated_route_rejects_bad_token(monkeypatch):
    monkeypatch.setenv("BEARER_TOKEN","correct")
    response=TestClient(app).get("/admin-api/field-feedback/e/for-verification",headers={"Authorization":"Bearer wrong"})
    assert response.status_code==401

def test_applicability_requires_database(monkeypatch):
    monkeypatch.setitem(app.state.services, "verify_token", lambda token: "operator" if token == "valid" else None)
    monkeypatch.setitem(app.state.services, "capability_resolver", lambda actor, capability: capability == "release.applicability.view")
    response=TestClient(app).get("/api/v1/releases/r/applicability?device_cert_id=d", headers={"Authorization":"Bearer valid"})
    assert response.status_code==503

def test_auth_not_configured_is_unavailable(monkeypatch):
    monkeypatch.delenv("BEARER_TOKEN",raising=False)
    response=TestClient(app).get("/admin-api/field-feedback/e/for-verification", headers={"Authorization": "Bearer unverified"})
    assert response.status_code==503

def test_missing_token_is_unauthorized_when_auth_not_configured(monkeypatch):
    monkeypatch.delenv("BEARER_TOKEN", raising=False)
    response = TestClient(app).get("/admin-api/field-feedback/e/for-verification")
    assert response.status_code == 401
