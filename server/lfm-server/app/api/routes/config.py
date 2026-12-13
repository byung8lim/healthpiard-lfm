"""Versioned runtime configuration API."""
from fastapi import APIRouter, Depends, HTTPException, Request
from pydantic import BaseModel, JsonValue
from sqlalchemy.exc import IntegrityError, OperationalError

from app.api.middleware.auth import principal
from app.api.middleware.capability import require_capability
from app.config.defaults import RUNTIME_KEYS
from app.config.repository import ConfigConflict, ConfigRepository
from app.config.service import publish_namespace
from app.db.transactions import transaction

router = APIRouter()


class ConfigUpdate(BaseModel):
    base_version_id: str | None
    values: dict[str, JsonValue]


def config_engine(request, actor, capability, namespace=None):
    services = request.app.state.services
    require_capability(actor, capability, services, {"namespace": namespace} if namespace else {})
    if (engine := services.get("engine")) is None:
        raise HTTPException(503, "configuration database unavailable")
    return engine


@router.get("/admin-api/config/history")
def config_history(request: Request, namespace: str | None = None, actor: str = Depends(principal)):
    engine = config_engine(request, actor, "config.read", namespace)
    try:
        with transaction(engine) as session:
            return ConfigRepository(session).history(namespace)
    except OperationalError as exc:
        raise HTTPException(503, "configuration database unavailable") from exc


@router.get("/admin-api/config/{namespace}")
@router.get("/api/v1/config/{namespace}")
def read_config(namespace: str, request: Request, actor: str = Depends(principal)):
    engine = config_engine(request, actor, "config.read", namespace)
    try:
        with transaction(engine) as session:
            repo = ConfigRepository(session)
            version = repo.latest(namespace)
            if version is None:
                raise HTTPException(404, "published configuration not found")
            values = {entry.key: entry.value for entry in repo.entries(version.version_id)}
            return {"version_id": version.version_id, "version_no": version.version_no,
                    "published_at": version.published_at, "values": values}
    except OperationalError as exc:
        raise HTTPException(503, "configuration database unavailable") from exc


@router.put("/admin-api/config/{namespace}")
@router.put("/api/v1/config/{namespace}")
def update_config(namespace: str, body: ConfigUpdate, request: Request, actor: str = Depends(principal)):
    engine = config_engine(request, actor, "config.write", namespace)
    try:
        with transaction(engine) as session:
            repo = ConfigRepository(session)
            current = repo.latest(namespace)
            if (current.version_id if current else None) != body.base_version_id:
                raise ConfigConflict("base_version_id is stale")
            values = {entry.key: (entry.value, entry.value_type)
                      for entry in (repo.entries(current.version_id) if current else ())}
            if not body.values:
                raise ValueError("provide at least one configuration setting")
            for key, value in body.values.items():
                definition = RUNTIME_KEYS.get((namespace, key))
                if definition is None:
                    raise ValueError(f"unknown configuration setting: {key}")
                kind, _, minimum, maximum = definition
                types = (int,) if kind == "int" else (int, float)
                if type(value) not in types or not minimum <= value <= maximum:
                    raise ValueError(f"invalid value for {key}")
                values[key] = (value, kind)
            version = publish_namespace(session, namespace, body.base_version_id, values)
            return {"version_id": version.version_id, "version_no": version.version_no,
                    "published_at": version.published_at, "values": {key: value for key, (value, _) in values.items()}}
    except (ConfigConflict, IntegrityError) as exc:
        raise HTTPException(409, "configuration version changed") from exc
    except ValueError as exc:
        raise HTTPException(400, str(exc)) from exc
    except OperationalError as exc:
        raise HTTPException(503, "configuration database unavailable") from exc
