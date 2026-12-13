"""클래스 관리 API; P3/P8."""
import uuid
from datetime import datetime, timezone
from fastapi import APIRouter, HTTPException, Request, Depends
from pydantic import BaseModel
from sqlalchemy import text
from app.api.middleware.auth import principal
from app.db.transactions import transaction

router = APIRouter(prefix="/admin-api/classes")


def _engine(r):
    e = r.app.state.services.get("engine")
    if not e:
        raise HTTPException(503, "database unavailable")
    return e


def _now(): return datetime.now(timezone.utc).replace(tzinfo=None)


class ClassCreate(BaseModel):
    label: str
    display_name: str = ""


class ClassUpdate(BaseModel):
    display_name: str


@router.get("")
def list_classes(request: Request, actor: str = Depends(principal)):
    with transaction(_engine(request)) as session:
        rows = session.execute(text(
            "SELECT c.class_id, c.lifecycle_state, c.created_at, v.display_name, v.version_id"
            " FROM food_class c"
            " LEFT JOIN food_class_version v ON v.version_id = c.current_version_id"
            " ORDER BY c.created_at DESC LIMIT 500"
        )).mappings().all()
        return {"items": [dict(r) for r in rows]}


@router.get("/{class_id}")
def get_class(class_id: str, request: Request, actor: str = Depends(principal)):
    with transaction(_engine(request)) as session:
        row = session.execute(text(
            "SELECT c.class_id, c.lifecycle_state, c.created_at, c.updated_at,"
            " v.version_id, v.display_name, v.version_no, v.change_type"
            " FROM food_class c"
            " LEFT JOIN food_class_version v ON v.version_id = c.current_version_id"
            " WHERE c.class_id = :cid"
        ), {"cid": class_id}).mappings().first()
        if not row:
            raise HTTPException(404, "class not found")
        return dict(row)


@router.post("", status_code=201)
def create_class(body: ClassCreate, request: Request, actor: str = Depends(principal)):
    class_id = str(uuid.uuid4())
    version_id = str(uuid.uuid4())
    display_name = body.display_name or body.label
    now = _now()
    with transaction(_engine(request)) as session:
        session.execute(text(
            "INSERT INTO food_class (class_id, lifecycle_state, created_at, updated_at)"
            " VALUES (:cid, 'draft', :now, :now)"
        ), {"cid": class_id, "now": now})
        session.execute(text(
            "INSERT INTO food_class_version (version_id, class_id, version_no, display_name,"
            " change_type, created_at) VALUES (:vid, :cid, 1, :name, 'create', :now)"
        ), {"vid": version_id, "cid": class_id, "name": display_name, "now": now})
        session.execute(text(
            "UPDATE food_class SET current_version_id = :vid WHERE class_id = :cid"
        ), {"vid": version_id, "cid": class_id})
    return {"class_id": class_id, "version_id": version_id}


@router.patch("/{class_id}")
def update_class(class_id: str, body: ClassUpdate, request: Request, actor: str = Depends(principal)):
    new_version_id = str(uuid.uuid4())
    now = _now()
    with transaction(_engine(request)) as session:
        row = session.execute(text(
            "SELECT current_version_id, version_no FROM food_class c"
            " JOIN food_class_version v ON v.version_id = c.current_version_id"
            " WHERE c.class_id = :cid"
        ), {"cid": class_id}).mappings().first()
        if not row:
            raise HTTPException(404, "class not found")
        session.execute(text(
            "INSERT INTO food_class_version (version_id, class_id, version_no, display_name,"
            " change_type, created_at) VALUES (:vid, :cid, :vno, :name, 'rename', :now)"
        ), {"vid": new_version_id, "cid": class_id, "vno": row["version_no"] + 1,
            "name": body.display_name, "now": now})
        session.execute(text(
            "UPDATE food_class SET current_version_id = :vid, updated_at = :now WHERE class_id = :cid"
        ), {"vid": new_version_id, "cid": class_id, "now": now})
    return {"version_id": new_version_id}
