"""Cycle 3 migration structural checks; Phase 2 §3, P8."""
from contextlib import nullcontext
from pathlib import Path
from unittest.mock import Mock

import pytest

from db.scripts.validate_migration import validate_migrations
from ops import validate_migrations as mysql_validation

def test_migration_files_are_structurally_valid():
    root=Path(__file__).parents[1]/"db"/"migration"
    assert validate_migrations(root)==[]

def test_missing_migrations_reported(tmp_path):
    assert "expected V001~V004" in validate_migrations(tmp_path)[0]

def test_malformed_migration_is_reported(tmp_path):
    for version in ("V001","V002","V003","V004"):
        (tmp_path/f"{version}__test.sql").write_text("CREATE TABLE broken (id INT) ENGINE=InnoDB;",encoding="utf-8")
    errors=validate_migrations(tmp_path)
    assert any("no primary key" in error for error in errors)


@pytest.mark.parametrize("missing", [set(), {"user_session", "isolation_image"}])
def test_mysql_validator_runs_all_versions_before_show_tables(monkeypatch, missing):
    connection = Mock()
    connection.execute.return_value.scalars.return_value = mysql_validation.REQUIRED_TABLES - missing
    engine = Mock()
    engine.begin.return_value = nullcontext(connection)
    monkeypatch.setattr(mysql_validation, "create_engine", lambda *args, **kwargs: engine)

    result, status = mysql_validation.validate_migrations("mysql+pymysql://example/test")

    statements = [str(call.args[0]) for call in connection.execute.call_args_list]
    version_markers = (
        "CREATE TABLE food_class ",
        "CREATE TABLE isolation_bulk_manifest ",
        "CREATE TABLE preprocess_contract ",
        "ALTER TABLE dataset_snapshot",
        "CREATE TABLE operator ",
    )
    positions = [next(i for i, sql in enumerate(statements) if sql.startswith(marker))
                 for marker in version_markers]
    assert positions == sorted(positions)
    assert statements[-1] == "SHOW TABLES"
    engine.dispose.assert_called_once()
    if missing:
        assert (result, status) == ({"status": "missing", "missing": sorted(missing)}, 1)
    else:
        assert (result, status) == ({"status": "ok", "tables": sorted(mysql_validation.REQUIRED_TABLES)}, 0)
