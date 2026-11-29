"""인증 도메인 자료형."""
from dataclasses import dataclass
from datetime import datetime

@dataclass(frozen=True)
class Operator:
    operator_id: str
    external_id: str
    display_name: str
    email: str | None
    state: str

@dataclass(frozen=True)
class OperatorRole:
    role_id: str
    role_name: str
    permissions: list[str]
    description: str | None = None

@dataclass(frozen=True)
class OperatorRoleAssignment:
    assignment_id: str
    operator_id: str
    role_id: str
    scope: dict | None
    granted_by: str
    granted_at: datetime
    expires_at: datetime | None = None
    revoked_at: datetime | None = None

@dataclass(frozen=True)
class UserSession:
    session_id: str
    operator_id: str
    token_hash: str
    issued_at: datetime
    expires_at: datetime
    revoked_at: datetime | None = None
    last_seen_at: datetime | None = None
