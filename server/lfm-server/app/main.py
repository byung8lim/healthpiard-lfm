"""FastAPI app assembly; Phase 2 §2.6/§9, 쟁점-01~07, P8."""
from contextlib import asynccontextmanager
from os import environ

from fastapi import FastAPI
from app.api.middleware.rate_limit import RateLimitMiddleware
from app.api.middleware.cors import configure_cors
from app.auth.role_service import has_capability
from app.auth.session_service import verify_token
from app.db.session import create_db_engine
from app.db.transactions import transaction
from app.storage.adapter import LocalFileSystemAdapter


@asynccontextmanager
async def lifespan(application):
    if not environ.get("DATABASE_URL"):
        yield
        return

    engine = create_db_engine()
    services = application.state.services

    def verify(token):
        with transaction(engine) as session:
            return verify_token(session, token)

    def resolve(operator, capability, scope):
        with transaction(engine) as session:
            return has_capability(session, operator, capability, scope)

    configured = {"engine": engine, "verify_token": verify, "capability_resolver": resolve}
    try:
        if storage_root := environ.get("LFM_STORAGE_ROOT"):
            configured["storage"] = LocalFileSystemAdapter(storage_root)
        # in-place 업데이트: 테스트 monkeypatch 참조가 끊어지지 않도록 기존 dict 유지
        for k, v in configured.items():
            if k not in services:
                services[k] = v
        yield
    finally:
        for k in configured:
            services.pop(k, None)
        engine.dispose()

app = FastAPI(title="Healthpiard LFM API", version="4.0.0", lifespan=lifespan)
app.state.services = {}
app.add_middleware(RateLimitMiddleware)
configure_cors(app)

from app.api.routes import health, applicability, field_feedback, isolation, cycle, golden, training, release, impact, images, config, classes, operators, snapshots, evaluations, dashboard
for route_module in (health, applicability, field_feedback, isolation, cycle, golden, training, release, impact, images, classes, snapshots, evaluations, dashboard):
    app.include_router(route_module.router)
app.include_router(training.public_router)
app.include_router(release.public_router)
app.include_router(config.router)
app.include_router(operators.router)
app.include_router(operators.roles_router)
