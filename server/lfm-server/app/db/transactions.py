"""???? ??; Phase 2 ?2.6/?3, P2."""
from contextlib import contextmanager
from collections.abc import Iterator
from sqlalchemy.engine import Engine
from sqlalchemy.orm import Session

@contextmanager
def transaction(engine: Engine) -> Iterator[Session]:
    """?? ? ??, ?? ?? ? ???? ?? ?? ??."""
    with Session(engine) as session, session.begin():
        yield session
