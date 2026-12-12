"""Cycle 3 migration structural checks; Phase 2 §3, P8."""
from pathlib import Path
from db.scripts.validate_migration import validate_migrations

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
