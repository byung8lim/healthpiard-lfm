"""TC-REL-03 릴리스 승인·활성화 엔드포인트 — engine 기반 transaction 사용 검증."""
from contextlib import nullcontext
import pytest
from fastapi.testclient import TestClient
from app.api.routes import release
from app.main import app


def _make_services(session, capability):
    return {
        "engine": object(),
        "verify_token": lambda _: "operator",
        "capability_resolver": lambda actor, cap, scope: cap == capability,
    }


def test_approve_uses_engine_transaction(monkeypatch):
    # Given a release operator and a candidate release
    db = object()
    monkeypatch.setattr(app.state, "services", _make_services(db, "release.approve"))
    monkeypatch.setattr(release, "transaction", lambda _: nullcontext(db))

    def approve(session, release_id, decision, actor, reason, exception_scope):
        assert session is db
        return "evt-001"

    monkeypatch.setattr(release.service, "approve", approve)

    response = TestClient(app).post(
        "/admin-api/releases/rel-001/approvals",
        headers={"Authorization": "Bearer test"},
        json={"decision": "approve", "reason": "LGTM"},
    )

    assert response.status_code == 201
    assert response.json() == {"approval_event_id": "evt-001"}


def test_activate_uses_engine_transaction(monkeypatch):
    # Given an approved release
    db = object()
    activated = []
    monkeypatch.setattr(app.state, "services", _make_services(db, "release.activate"))
    monkeypatch.setattr(release, "transaction", lambda _: nullcontext(db))

    def activate(session, release_id, approval_event_id):
        activated.append((session, release_id, approval_event_id))

    monkeypatch.setattr(release.service, "activate", activate)

    response = TestClient(app).post(
        "/admin-api/releases/rel-001/activate",
        headers={"Authorization": "Bearer test"},
        json={"approval_event_id": "evt-001"},
    )

    assert response.status_code == 200
    assert response.json() == {"status": "active"}
    assert activated == [(db, "rel-001", "evt-001")]


def test_approve_returns_503_when_engine_missing(monkeypatch):
    # Given no database engine configured
    monkeypatch.setattr(app.state, "services", {
        "verify_token": lambda _: "operator",
        "capability_resolver": lambda actor, cap, scope: True,
    })

    response = TestClient(app).post(
        "/admin-api/releases/rel-001/approvals",
        headers={"Authorization": "Bearer test"},
        json={"decision": "approve", "reason": "ok"},
    )

    assert response.status_code == 503
