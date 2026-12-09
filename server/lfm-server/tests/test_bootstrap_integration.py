"""Exercise the bootstrap scripts against persisted rows (P2/P8)."""

import pytest
from sqlalchemy import create_engine, text
from sqlalchemy.orm import Session

from app.auth.role_service import RoleService
from scripts.bootstrap_all import bootstrap_all


EMAIL = "bootstrap@example.test"
# SQLite equivalents of the tables the scripts use from V001 and V005.
SCHEMA = (
    """CREATE TABLE operator (
        operator_id TEXT PRIMARY KEY, external_id TEXT NOT NULL UNIQUE,
        display_name TEXT NOT NULL, email TEXT, state TEXT NOT NULL,
        created_at DATETIME NOT NULL, updated_at DATETIME NOT NULL)""",
    """CREATE TABLE operator_role (
        role_id TEXT PRIMARY KEY, role_name TEXT NOT NULL UNIQUE,
        permissions JSON NOT NULL, description TEXT, created_at DATETIME NOT NULL)""",
    """CREATE TABLE operator_role_assignment (
        assignment_id TEXT PRIMARY KEY, operator_id TEXT REFERENCES operator(operator_id),
        role_id TEXT REFERENCES operator_role(role_id), scope JSON, granted_by TEXT NOT NULL,
        granted_at DATETIME NOT NULL, expires_at DATETIME, revoked_at DATETIME)""",
    """CREATE TABLE user_session (
        session_id TEXT PRIMARY KEY, operator_id TEXT REFERENCES operator(operator_id),
        token_hash TEXT NOT NULL UNIQUE, issued_at DATETIME NOT NULL, expires_at DATETIME NOT NULL,
        last_seen_at DATETIME, revoked_at DATETIME)""",
    """CREATE TABLE dynamic_config_version (
        version_id TEXT PRIMARY KEY, namespace TEXT NOT NULL, version_no INTEGER NOT NULL,
        base_version_id TEXT REFERENCES dynamic_config_version(version_id), state TEXT NOT NULL,
        content_hash TEXT NOT NULL, published_at DATETIME, UNIQUE(namespace, version_no))""",
    """CREATE TABLE dynamic_config_entry (
        entry_id TEXT PRIMARY KEY, namespace TEXT NOT NULL, key TEXT NOT NULL,
        value_json JSON NOT NULL, type TEXT NOT NULL,
        version_id TEXT REFERENCES dynamic_config_version(version_id),
        UNIQUE(namespace, key, version_id))""",
)


@pytest.fixture
def seeded_db():
    engine = create_engine("sqlite:///:memory:")
    try:
        with engine.begin() as connection:
            connection.execute(text("PRAGMA foreign_keys = ON"))
            for statement in SCHEMA:
                connection.execute(text(statement))
        with Session(engine) as session:
            result = bootstrap_all(session, EMAIL)
            session.commit()
        with Session(engine) as session:
            yield session, result
    finally:
        engine.dispose()


def test_bootstrap_persists_roles(seeded_db):
    session, _ = seeded_db
    roles = set(session.scalars(text("SELECT role_name FROM operator_role")))
    assert {"admin", "reviewer", "readonly"} <= roles


def test_bootstrap_publishes_default_config(seeded_db):
    session, _ = seeded_db
    rows = session.execute(text(
        "SELECT e.namespace, e.`key` FROM dynamic_config_entry e "
        "JOIN dynamic_config_version v ON v.version_id = e.version_id "
        "WHERE v.state = 'published'"
    ))
    keys = {tuple(row) for row in rows}
    assert len(keys) >= 5
    assert {("class", "min_accuracy"), ("class", "min_image_count"),
            ("release", "min_class_count")} <= keys


def test_bootstrap_persists_active_operator(seeded_db):
    session, result = seeded_db
    row = session.execute(text("SELECT operator_id, email, state FROM operator")).one()
    assert tuple(row) == (result["operator"]["operator_id"], EMAIL, "active")


def test_bootstrap_admin_has_release_permission(seeded_db):
    session, result = seeded_db
    assert RoleService(session).has_capability(result["operator"]["operator_id"], "release.activate")


def test_bootstrap_persists_only_token_hash(seeded_db):
    from hashlib import sha256

    session, result = seeded_db
    token = result["operator"]["token"]
    assert session.scalar(text("SELECT token_hash FROM user_session")) == sha256(token.encode()).hexdigest()


def test_bootstrap_reuses_operator_and_config_on_rerun(seeded_db):
    session, first = seeded_db
    second = bootstrap_all(session, EMAIL)
    session.commit()
    assert second["operator"]["operator_id"] == first["operator"]["operator_id"]
    assert second["roles"] == first["roles"]
    assert second["config"] == first["config"]
    assert session.scalar(text("SELECT COUNT(*) FROM operator")) == 1
    assert session.scalar(text("SELECT COUNT(*) FROM operator_role_assignment")) == 1
    assert session.scalar(text("SELECT COUNT(*) FROM dynamic_config_version")) == len(first["config"])
