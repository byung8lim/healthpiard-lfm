"""TC-CFG-01 and TC-CFG-02: published versions are read on each request."""
from contextlib import nullcontext
from types import SimpleNamespace
from uuid import uuid4

from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.pool import StaticPool

from app.api.routes import config
from app.main import app


def test_config_requests_read_latest_version(monkeypatch):
    # Given a published namespace and a reader with permission
    versions = [SimpleNamespace(version_id=str(uuid4()), version_no=1, published_at=None)]

    class Repository:
        def __init__(self, session):
            pass

        def latest(self, namespace):
            return versions[-1]

        def entries(self, version_id):
            version = next(item for item in versions if item.version_id == version_id)
            return [SimpleNamespace(key="min_class_accuracy", value=0.85 - 0.05 * version.version_no)]

    monkeypatch.setattr(config, "ConfigRepository", Repository)
    monkeypatch.setattr(config, "transaction", lambda _: nullcontext())
    monkeypatch.setattr(app.state, "services", {
        "engine": object(),
        "verify_token": lambda _: "operator",
        "capability_resolver": lambda actor, capability, scope: capability == "config.read",
    })
    client = TestClient(app)
    headers = {"Authorization": "Bearer test"}

    # When a version is published between requests
    first = client.get("/api/v1/config/release", headers=headers)
    versions.append(SimpleNamespace(version_id=str(uuid4()), version_no=2, published_at=None))
    second = client.get("/api/v1/config/release", headers=headers)

    # Then the second request reads the new version, preserving the first response
    assert first.status_code == second.status_code == 200
    assert first.json()["version_id"] == versions[0].version_id
    assert second.json()["version_id"] == versions[1].version_id


def test_publishing_keeps_previous_version_and_rejects_stale_updates(monkeypatch):
    # Given a database and an authorized configuration operator
    engine = create_engine("sqlite://", poolclass=StaticPool,
                           connect_args={"check_same_thread": False})
    with engine.begin() as db:
        db.exec_driver_sql("""
            CREATE TABLE dynamic_config_version (
                version_id TEXT PRIMARY KEY, namespace TEXT, version_no INT,
                base_version_id TEXT, state TEXT, content_hash TEXT, published_at TEXT,
                created_at TEXT DEFAULT CURRENT_TIMESTAMP, UNIQUE(namespace, version_no)
            )
        """)
        db.exec_driver_sql("""
            CREATE TABLE dynamic_config_entry (
                entry_id TEXT PRIMARY KEY, namespace TEXT, `key` TEXT,
                value_json TEXT, type TEXT, version_id TEXT
            )
        """)
    monkeypatch.setattr(app.state, "services", {
        "engine": engine,
        "verify_token": lambda _: "operator",
        "capability_resolver": lambda actor, capability, scope: True,
    })
    client = TestClient(app, headers={"Authorization": "Bearer test"})
    endpoint = "/api/v1/config/release"

    # When the operator publishes twice and retries against the original base
    first = client.put(endpoint, json={"base_version_id": None, "values": {
        "min_class_accuracy": 0.80, "min_release_class_count": 2,
    }})
    assert first.status_code == 200
    base = first.json()["version_id"]
    second = client.put(endpoint, json={"base_version_id": base, "values": {"min_class_accuracy": 0.90}})
    stale = client.put(endpoint, json={"base_version_id": base, "values": {"min_class_accuracy": 0.95}})

    # Then readers pick up the new setting, unchanged keys and historical values
    assert second.status_code == 200
    assert stale.status_code == 409
    assert client.get(endpoint).json()["values"] == {
        "min_class_accuracy": 0.90, "min_release_class_count": 2,
    }
    with config.transaction(engine) as session:
        old = {entry.key: entry.value for entry in config.ConfigRepository(session).entries(base)}
    assert old["min_class_accuracy"] == 0.80
    engine.dispose()
