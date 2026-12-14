"""API 미들웨어용 권한 resolver."""
from sqlalchemy import inspect, text

from app.auth.role_service import has_capability
from app.config.repository import ConfigRepository


def capability_resolver(session):
    def resolve(operator_id, capability, scope=None):
        if not operator_id:
            return False

        schema = inspect(session.connection())
        if schema.has_table("operator_capability"):
            return session.execute(
                text("SELECT 1 FROM operator_capability WHERE operator_id=:operator_id AND capability=:capability"),
                {"operator_id": operator_id, "capability": capability},
            ).first() is not None

        has_config = schema.has_table("dynamic_config_entry")
        if has_config:
            config = ConfigRepository(session)
            version = config.latest("capability")
            if version is not None:
                for entry in config.entries(version.version_id):
                    if entry.namespace == "capability" and entry.key == capability:
                        return entry.value is True

        if schema.has_table("operator_role_assignment") and schema.has_table("operator_role"):
            return has_capability(session, operator_id, capability, scope)

        return not has_config

    return resolve

def install_auth_services(app, session):
    """애플리케이션 서비스 컨테이너에 세션·권한 resolver를 등록한다."""
    from app.auth.session_service import verify_token
    app.state.services["verify_token"] = lambda token: verify_token(session, token)
    app.state.services["capability_resolver"] = capability_resolver(session)
