"""역할 할당과 capability 평가."""
import uuid
from datetime import datetime, timezone
from app.auth.repository import AuthRepository

def _now(): return datetime.now(timezone.utc).replace(tzinfo=None)

class RoleService:
    def __init__(self, session): self.repo = AuthRepository(session)
    def assign_role(self, operator_id, role_id, granted_by, scope=None, expires_at=None):
        assignment_id = str(uuid.uuid4())
        self.repo.insert_assignment({"assignment_id": assignment_id, "operator_id": operator_id, "role_id": role_id, "scope": scope, "granted_by": granted_by, "granted_at": _now(), "expires_at": expires_at})
        return assignment_id
    def revoke_role(self, assignment_id): return self.repo.revoke_assignment(assignment_id, _now())
    def list_capabilities(self, operator_id):
        return {permission for permissions, _ in self.repo.active_permissions(operator_id, _now()) for permission in permissions}
    def has_capability(self, operator_id, capability, scope=None):
        for permissions, assigned_scope in self.repo.active_permissions(operator_id, _now()):
            if "*" not in permissions and capability not in permissions: continue
            if not assigned_scope or scope is None or all(scope.get(key) == value for key, value in assigned_scope.items()): return True
        return False

def has_capability(session, operator_id, capability, scope=None): return RoleService(session).has_capability(operator_id, capability, scope)
def list_capabilities(session, operator_id): return RoleService(session).list_capabilities(operator_id)
