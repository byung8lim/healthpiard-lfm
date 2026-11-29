"""FastAPI app assembly; Phase 2 §2.6/§9, 쟁점-01~07, P8."""
from fastapi import FastAPI
from app.api.middleware.rate_limit import RateLimitMiddleware
from app.api.middleware.cors import configure_cors

app = FastAPI(title="Healthpiard LFM API", version="4.0.0")
app.state.services = {}
app.add_middleware(RateLimitMiddleware)
configure_cors(app)

from app.api.routes import health, applicability, field_feedback, isolation, cycle, golden, training, release, impact
for route_module in (health, applicability, field_feedback, isolation, cycle, golden, training, release, impact):
    app.include_router(route_module.router)
