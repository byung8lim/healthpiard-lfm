"""API 미들웨어용 권한 resolver."""
def capability_resolver(session):
    from app.auth.role_service import has_capability
    return lambda operator_id, capability, scope=None: has_capability(session, operator_id, capability, scope)

def install_auth_services(app, session):
    """애플리케이션 서비스 컨테이너에 세션·권한 resolver를 등록한다."""
    from app.auth.session_service import verify_token
    app.state.services["verify_token"] = lambda token: verify_token(session, token)
    app.state.services["capability_resolver"] = capability_resolver(session)
