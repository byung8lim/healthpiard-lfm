"""운영자/역할 관리 API; P2/P8."""
import uuid
from datetime import datetime, timezone
from fastapi import APIRouter, HTTPException, Request, Depends
from pydantic import BaseModel
from sqlalchemy import text
from app.api.middleware.auth import principal
from app.db.transactions import transaction

router = APIRouter(prefix="/admin-api/operators")
roles_router = APIRouter(prefix="/admin-api/roles")


def _engine(r):
    e = r.app.state.services.get("engine")
    if not e:
        raise HTTPException(503, "database unavailable")
    return e


def _now(): return datetime.now(timezone.utc).replace(tzinfo=None)


class OperatorCreate(BaseModel):
    external_id: str
    display_name: str
    email: str | None = None


class OperatorUpdate(BaseModel):
    display_name: str | None = None
    state: str | None = None


@router.get("")
def list_operators(request: Request, actor: str = Depends(principal)):
    with transaction(_engine(request)) as session:
        rows = session.execute(text(
            "SELECT o.operator_id, o.external_id, o.display_name, o.email, o.state,"
            " GROUP_CONCAT(r.role_name ORDER BY r.role_name SEPARATOR ',') AS roles"
            " FROM operator o"
            " LEFT JOIN operator_role_assignment a ON a.operator_id = o.operator_id AND a.revoked_at IS NULL"
            " LEFT JOIN operator_role r ON r.role_id = a.role_id"
            " GROUP BY o.operator_id ORDER BY o.display_name LIMIT 500"
        )).mappings().all()
        return {"items": [dict(r) for r in rows]}


@router.get("/{operator_id}")
def get_operator(operator_id: str, request: Request, actor: str = Depends(principal)):
    with transaction(_engine(request)) as session:
        row = session.execute(text(
            "SELECT operator_id, external_id, display_name, email, state"
            " FROM operator WHERE operator_id = :oid"
        ), {"oid": operator_id}).mappings().first()
        if not row:
            raise HTTPException(404, "operator not found")
        return dict(row)


@router.post("", status_code=201)
def create_operator(body: OperatorCreate, request: Request, actor: str = Depends(principal)):
    op_id = str(uuid.uuid4())
    now = _now()
    try:
        with transaction(_engine(request)) as session:
            session.execute(text(
                "INSERT INTO operator (operator_id, external_id, display_name, email, state, created_at)"
                " VALUES (:oid, :eid, :name, :email, 'active', :now)"
            ), {"oid": op_id, "eid": body.external_id, "name": body.display_name,
                "email": body.email, "now": now})
    except Exception as exc:
        raise HTTPException(409, "external_id already exists") from exc
    return {"operator_id": op_id}


@router.patch("/{operator_id}")
def update_operator(operator_id: str, body: OperatorUpdate, request: Request, actor: str = Depends(principal)):
    updates = {k: v for k, v in body.model_dump().items() if v is not None}
    if not updates:
        raise HTTPException(400, "nothing to update")
    allowed = {"display_name", "state"}
    if not updates.keys() <= allowed:
        raise HTTPException(400, "unsupported field")
    sets = ", ".join(f"{k} = :{k}" for k in updates)
    with transaction(_engine(request)) as session:
        result = session.execute(text(
            f"UPDATE operator SET {sets} WHERE operator_id = :oid"
        ), {**updates, "oid": operator_id})
        if result.rowcount == 0:
            raise HTTPException(404, "operator not found")
    return {"operator_id": operator_id}


@roles_router.get("")
def list_roles(request: Request, actor: str = Depends(principal)):
    import json
    with transaction(_engine(request)) as session:
        rows = session.execute(text(
            "SELECT role_id, role_name, permissions, description FROM operator_role ORDER BY role_name"
        )).mappings().all()
        items = []
        for r in rows:
            d = dict(r)
            if isinstance(d.get("permissions"), str):
                d["permissions"] = json.loads(d["permissions"])
            items.append(d)
        return {"items": items}
