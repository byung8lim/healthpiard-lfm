"""스냅샷 관리 API; P8."""
import uuid
from datetime import datetime, timezone
from fastapi import APIRouter, HTTPException, Request, Depends
from pydantic import BaseModel
from sqlalchemy import text
from app.api.middleware.auth import principal
from app.db.transactions import transaction

router = APIRouter(prefix="/api/v1/snapshots")


def _engine(r):
    e = r.app.state.services.get("engine")
    if not e:
        raise HTTPException(503, "database unavailable")
    return e


def _now(): return datetime.now(timezone.utc).replace(tzinfo=None)


class SnapshotCreate(BaseModel):
    config_version_id: str
    split_seed: int = 42


@router.get("")
def list_snapshots(request: Request, actor: str = Depends(principal)):
    with transaction(_engine(request)) as session:
        rows = session.execute(text(
            "SELECT snapshot_id, state, item_count, split_seed, config_version_id,"
            " created_by, created_at, state_changed_at"
            " FROM dataset_snapshot ORDER BY created_at DESC LIMIT 200"
        )).mappings().all()
        return {"items": [dict(r) for r in rows]}


@router.get("/{snapshot_id}")
def get_snapshot(snapshot_id: str, request: Request, actor: str = Depends(principal)):
    with transaction(_engine(request)) as session:
        row = session.execute(text(
            "SELECT snapshot_id, state, item_count, split_seed, config_version_id,"
            " class_map_hash, manifest_hash, created_by, created_at, state_changed_at"
            " FROM dataset_snapshot WHERE snapshot_id = :sid"
        ), {"sid": snapshot_id}).mappings().first()
        if not row:
            raise HTTPException(404, "snapshot not found")
        d = dict(row)
        split = session.execute(text(
            "SELECT split, COUNT(*) AS cnt FROM dataset_snapshot_item"
            " WHERE snapshot_id = :sid GROUP BY split"
        ), {"sid": snapshot_id}).mappings().all()
        d["split_summary"] = {r["split"]: r["cnt"] for r in split}
        return d


@router.post("", status_code=201)
def create_snapshot(body: SnapshotCreate, request: Request, actor: str = Depends(principal)):
    sid = str(uuid.uuid4())
    now = _now()
    with transaction(_engine(request)) as session:
        contract = session.execute(text(
            "SELECT contract_id FROM preprocess_contract WHERE state = 'active'"
            " ORDER BY created_at DESC LIMIT 1"
        )).scalar()
        if not contract:
            raise HTTPException(422, "no active preprocess_contract found")
        session.execute(text(
            "INSERT INTO dataset_snapshot"
            " (snapshot_id, state, split_seed, config_version_id, preprocess_contract_id,"
            "  class_map_hash, item_count, created_by, created_at, state_changed_at)"
            " VALUES (:sid, 'draft', :seed, :cvid, :cid, 'pending', 0, :actor, :now, :now)"
        ), {"sid": sid, "seed": body.split_seed, "cvid": body.config_version_id,
            "cid": contract, "actor": actor, "now": now})
    return {"snapshot_id": sid, "state": "draft"}
