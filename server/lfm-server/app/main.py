"""FastAPI app assembly; Phase 2 §2.6/§9, 쟁점-01~07, P8."""
from fastapi import FastAPI
from app.api.middleware.rate_limit import RateLimitMiddleware
from app.api.middleware.cors import configure_cors
from app.auth.capability_resolver import capability_resolver

app = FastAPI(title="Healthpiard LFM API", version="4.0.0")


def resolve_capability(operator_id, capability, scope=None):
    session = app.state.services.get("session")
    return session is not None and capability_resolver(session)(operator_id, capability, scope)


app.state.services = {"capability_resolver": resolve_capability}
app.add_middleware(RateLimitMiddleware)
configure_cors(app)

from app.api.routes import health, applicability, field_feedback, isolation, cycle, golden, training, release, impact
for route_module in (health, applicability, field_feedback, isolation, cycle, golden, training, release, impact):
    app.include_router(route_module.router)
