import asyncio
from fastapi import FastAPI
from fastapi.testclient import TestClient
from app.api.middleware.rate_limit import RateLimitMiddleware
from app.api.middleware.cors import configure_cors

def test_rate_limit_returns_429_on_next_request():
    app=FastAPI(); app.add_middleware(RateLimitMiddleware,per_minute=60)
    @app.get("/")
    def home(): return {"ok":True}
    client=TestClient(app)
    assert all(client.get("/").status_code==200 for _ in range(60))
    assert client.get("/").status_code==429

def test_cors_preflight_returns_200(monkeypatch):
    monkeypatch.setenv("CORS_ALLOW_ORIGINS","https://admin.example")
    app=FastAPI(); configure_cors(app)
    @app.get("/")
    def home(): return {"ok":True}
    response=TestClient(app).options("/",headers={"Origin":"https://admin.example","Access-Control-Request-Method":"GET"})
    assert response.status_code==200
