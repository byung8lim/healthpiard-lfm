from fastapi.testclient import TestClient
from app.main import app

def test_session_verifier_replaces_static_token(monkeypatch):
    monkeypatch.setenv("BEARER_TOKEN","old")
    app.state.services["verify_token"] = lambda token: "operator-1" if token == "valid" else None
    try:
        client=TestClient(app)
        assert client.get("/admin-api/field-feedback/e/for-verification",headers={"Authorization":"Bearer old"}).status_code==401
        from fastapi import Depends
        from app.api.middleware.auth import principal
        @app.get("/test-auth")
        def endpoint(operator_id=Depends(principal)): return {"operator_id":operator_id}
        response=client.get("/test-auth",headers={"Authorization":"Bearer valid"})
        assert response.json()=={"operator_id":"operator-1"}
        app.router.routes.pop()
    finally: app.state.services.pop("verify_token",None)
