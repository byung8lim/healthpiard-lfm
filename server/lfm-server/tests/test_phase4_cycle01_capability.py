"""Phase 4 Cycle 1 — capability 미들웨어 + bootstrap 검증 테스트.

require_capability 의존성이 올바르게 403/401을 반환하는지 확인한다.
Phase 2 §2.6, P2/P8, C3·C8.
"""
import pytest
from fastapi.testclient import TestClient
from fastapi import FastAPI, Depends
from unittest.mock import MagicMock


# ---------------------------------------------------------------------------
# 헬퍼
# ---------------------------------------------------------------------------

def _make_app(has_cap: bool, cap_resolver_missing: bool = False):
    """capability_resolver 설정을 다르게 한 미니 앱을 반환한다."""
    from app.api.middleware.capability import require_capability
    mini = FastAPI()

    def _setup_state():
        mini.state.services = {}
        mini.state.services["verify_token"] = lambda token: "op-1" if token == "valid" else None
        if not cap_resolver_missing:
            mini.state.services["capability_resolver"] = lambda actor, cap, scope=None: has_cap
        return mini

    _setup_state()

    @mini.get("/guarded")
    def guarded(actor: str = Depends(require_capability("some.cap"))):
        return {"actor": actor}

    return mini


# ---------------------------------------------------------------------------
# require_capability 단위 테스트
# ---------------------------------------------------------------------------

class TestRequireCapability:
    def test_allows_when_capability_held(self):
        """capability 보유 → 200 통과."""
        client = TestClient(_make_app(has_cap=True))
        r = client.get("/guarded", headers={"Authorization": "Bearer valid"})
        assert r.status_code == 200
        assert r.json()["actor"] == "op-1"

    def test_forbids_when_capability_missing(self):
        """capability 미보유 → 403."""
        client = TestClient(_make_app(has_cap=False))
        r = client.get("/guarded", headers={"Authorization": "Bearer valid"})
        assert r.status_code == 403

    def test_401_when_no_token(self):
        """Bearer 토큰 없음 → 401."""
        client = TestClient(_make_app(has_cap=True))
        r = client.get("/guarded")
        assert r.status_code == 401

    def test_401_when_invalid_token(self):
        """잘못된 토큰 → 401."""
        client = TestClient(_make_app(has_cap=True))
        r = client.get("/guarded", headers={"Authorization": "Bearer wrong"})
        assert r.status_code == 401

    def test_passes_when_resolver_missing(self):
        """capability_resolver 미등록(개발 환경) → 인증만으로 통과."""
        client = TestClient(_make_app(has_cap=False, cap_resolver_missing=True))
        r = client.get("/guarded", headers={"Authorization": "Bearer valid"})
        assert r.status_code == 200


# ---------------------------------------------------------------------------
# 실제 라우트 capability 체크 연기 테스트
# ---------------------------------------------------------------------------

class TestRoutesRequireCapability:
    """실제 app의 각 라우트가 capability 없는 운영자를 차단하는지 확인한다."""

    def setup_method(self):
        from app.main import app
        self.app = app
        # verify_token: valid → op-no-cap
        self.app.state.services["verify_token"] = lambda token: "op-no-cap" if token == "valid" else None
        # capability_resolver: 모든 cap 거부
        self.app.state.services["capability_resolver"] = lambda actor, cap, scope=None: False
        self.client = TestClient(self.app, raise_server_exceptions=False)

    def teardown_method(self):
        self.app.state.services.pop("verify_token", None)
        self.app.state.services.pop("capability_resolver", None)

    def _auth(self):
        return {"Authorization": "Bearer valid"}

    def test_cycle_pause_requires_capability(self):
        r = self.client.post("/admin-api/cycles/c1/pause", json={"state_version": 1}, headers=self._auth())
        assert r.status_code == 403

    def test_cycle_resume_requires_capability(self):
        r = self.client.post("/admin-api/cycles/c1/resume", json={"state_version": 1}, headers=self._auth())
        assert r.status_code == 403

    def test_cycle_abort_requires_capability(self):
        r = self.client.post("/admin-api/cycles/c1/abort", json={"state_version": 1}, headers=self._auth())
        assert r.status_code == 403

    def test_release_build_requires_capability(self):
        r = self.client.post("/admin-api/releases/build", json={
            "training_run_id": "t1", "golden_version_id": "g1",
            "device_matrix_version_id": 1, "artifact_hash": "a" * 64,
            "preprocess_contract_hash": "b" * 64, "label_map_hash": "c" * 64,
        }, headers=self._auth())
        assert r.status_code == 403

    def test_release_approve_requires_capability(self):
        r = self.client.post("/admin-api/releases/r1/approvals",
                             json={"decision": "approve", "reason": "ok"}, headers=self._auth())
        assert r.status_code == 403

    def test_release_activate_requires_capability(self):
        r = self.client.post("/admin-api/releases/r1/activate",
                             json={"approval_event_id": "ev1"}, headers=self._auth())
        assert r.status_code == 403

    def test_golden_candidates_requires_capability(self):
        r = self.client.post("/admin-api/golden-sets/candidates",
                             json={"class_version_id": "cv1", "image_ids": ["i1"]}, headers=self._auth())
        assert r.status_code == 403

    def test_golden_versions_requires_capability(self):
        r = self.client.post("/admin-api/golden-sets/versions",
                             json={"candidate_ids": ["c1"], "reason": "ok", "idempotency_key": "k1"}, headers=self._auth())
        assert r.status_code == 403

    def test_isolation_bulk_approval_requires_capability(self):
        r = self.client.post("/admin-api/isolation/bulk-approvals",
                             json={"mode": "hash", "payload": {}, "reason": "r", "idempotency_key": "k"}, headers=self._auth())
        assert r.status_code == 403

    def test_training_create_requires_capability(self):
        r = self.client.post("/admin-api/training-runs", json={
            "snapshot_id": "s1", "config_version_id": "c1", "phase_plan": "pretrain",
            "trigger_reason": "manual", "target_class_version_ids": ["cv1"],
            "idempotency_key": "k1",
        }, headers=self._auth())
        assert r.status_code == 403

    def test_field_feedback_for_verification_requires_capability(self):
        r = self.client.get("/admin-api/field-feedback/ev1/for-verification", headers=self._auth())
        assert r.status_code == 403

    def test_field_feedback_full_view_requires_capability(self):
        r = self.client.get("/admin-api/field-feedback/ev1/full-view", headers=self._auth())
        assert r.status_code == 403

    def test_field_feedback_blind_verification_requires_capability(self):
        r = self.client.post("/admin-api/field-feedback/ev1/blind-verifications",
                             json={"decision": "accept"}, headers=self._auth())
        assert r.status_code == 403

    def test_impact_view_requires_capability(self):
        r = self.client.get("/admin-api/impact-reports", headers=self._auth())
        assert r.status_code == 403

    def test_impact_assign_requires_capability(self):
        r = self.client.patch("/admin-api/impact-reports/r1/assign",
                              json={"assignee_id": "op1"}, headers=self._auth())
        assert r.status_code == 403

    def test_no_capability_routes_without_token_return_401(self):
        """토큰 없이 보호 라우트 접근 → 401."""
        r = self.client.post("/admin-api/cycles/c1/pause", json={"state_version": 1})
        assert r.status_code == 401


# ---------------------------------------------------------------------------
# T1-3: bootstrap_all 단위 검증 (mock DB)
# ---------------------------------------------------------------------------

class TestBootstrapAll:
    def _make_session(self):
        """bootstrap_roles/config/operators가 SELECT → 없음 → INSERT 흐름을 거치는 mock."""
        session = MagicMock()
        # SELECT → 없음 (first() = None)
        result_none = MagicMock()
        result_none.first.return_value = None
        result_none.scalar.return_value = None
        session.execute.return_value = result_none
        return session

    def test_bootstrap_all_runs_without_error(self):
        """bootstrap_all이 예외 없이 완료되고 config·roles·operator 키를 반환한다."""
        from scripts.bootstrap_all import bootstrap_all
        session = self._make_session()
        result = bootstrap_all(session, "admin@example.com")
        assert "config" in result
        assert "roles" in result
        assert "operator" in result

    def test_bootstrap_all_calls_commit_candidate(self):
        """bootstrap_all 호출 시 session.execute가 최소 1회 호출된다."""
        from scripts.bootstrap_all import bootstrap_all
        session = self._make_session()
        bootstrap_all(session, "admin@example.com")
        assert session.execute.call_count >= 1

    def test_bootstrap_roles_idempotent(self):
        """이미 등록된 역할은 INSERT 없이 기존 role_id를 반환한다."""
        from scripts.bootstrap_roles import bootstrap_roles, SEED_ROLES
        session = MagicMock()
        existing_id = "existing-role-id"
        result_row = MagicMock()
        result_row.first.return_value = (existing_id,)
        session.execute.return_value = result_row
        result = bootstrap_roles(session)
        for role in SEED_ROLES:
            assert result[role["role_name"]] == existing_id

    def test_bootstrap_config_returns_dict(self):
        """bootstrap_config가 딕셔너리를 반환한다."""
        from scripts.bootstrap_config import bootstrap_config
        session = MagicMock()
        result_none = MagicMock()
        result_none.scalar.return_value = None
        result_none.first.return_value = None
        session.execute.return_value = result_none
        result = bootstrap_config(session)
        assert isinstance(result, dict)
