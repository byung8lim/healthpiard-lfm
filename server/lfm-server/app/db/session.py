"""?? SQLAlchemy ?? ??; Phase 2 ?3, P2/P6/P8."""
import os
from sqlalchemy import create_engine
from sqlalchemy.engine import Engine

def create_db_engine(url: str | None = None) -> Engine:
    """??? URL? ?????? ?? ??? ???."""
    database_url = url or os.environ.get("DATABASE_URL")
    if not database_url:
        raise RuntimeError("DATABASE_URL is required")
    return create_engine(database_url, pool_pre_ping=True)
