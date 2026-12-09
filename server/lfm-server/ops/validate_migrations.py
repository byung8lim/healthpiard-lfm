"""V001~V005 migration을 순서대로 실행하고 테이블 존재 여부를 확인한다."""

import json
import os
from pathlib import Path
import re
import sys

from sqlalchemy import create_engine, text
from sqlalchemy.exc import SQLAlchemyError


DEFAULT_DB_URL = "mysql+pymysql://root:root@localhost:3306/lfm_v4_test"
MIGRATION_DIR = Path(__file__).resolve().parents[1] / "db" / "migration"
REQUIRED_TABLES = {
    "food_class", "food_class_version", "image_object", "class_assignment",
    "dataset_snapshot", "golden_set_version", "golden_set_item", "evaluation_run",
    "dynamic_config_version", "operator", "operator_role", "user_session",
    "pipeline_run_ledger", "isolation_image",
}


def validate_migrations(db_url: str) -> tuple[dict, int]:
    migrations = []
    for version in range(1, 6):
        matches = list(MIGRATION_DIR.glob(f"V{version:03d}__*.sql"))
        if len(matches) != 1:
            raise ValueError(f"Expected one migration for V{version:03d}")
        migrations.append(matches[0])

    engine = create_engine(db_url, hide_parameters=True)
    try:
        with engine.begin() as connection:
            for path in migrations:
                sql = re.sub(r"^[ \t]*--[^\n]*", "", path.read_text(encoding="utf-8-sig"), flags=re.M)
                # V001–V005 contain no semicolons inside SQL literals.
                for statement in sql.split(";"):
                    if statement.strip():
                        connection.execute(text(statement.strip()))
            tables = set(connection.execute(text("SHOW TABLES")).scalars())
    finally:
        engine.dispose()

    missing = REQUIRED_TABLES - tables
    if missing:
        return {"status": "missing", "missing": sorted(missing)}, 1
    return {"status": "ok", "tables": sorted(tables)}, 0


def main() -> int:
    """Run against an existing, empty MySQL test database."""
    try:
        result, exit_code = validate_migrations(os.environ.get("LFM_DB_URL", DEFAULT_DB_URL))
    except (OSError, SQLAlchemyError, ValueError) as exc:
        detail = getattr(exc, "orig", exc)
        print(f"Migration validation failed: {detail}", file=sys.stderr)
        return 1
    print(json.dumps(result))
    return exit_code


if __name__ == "__main__":
    raise SystemExit(main())
