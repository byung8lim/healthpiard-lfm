"""F-INGEST-02 directory and ZIP uploads."""
from io import BytesIO
from pathlib import PurePosixPath
from typing import Annotated, Literal
from zipfile import BadZipFile, ZipFile

from fastapi import APIRouter, Depends, File, Form, HTTPException, Request, UploadFile
from PIL import Image
from pydantic import UUID4
from sqlalchemy.exc import IntegrityError, OperationalError

from fastapi.responses import Response
from app.api.middleware.auth import principal
from app.api.middleware.capability import require_capability
from app.db.transactions import transaction
from app.pipeline.loading import LoadingService
from sqlalchemy import text

router = APIRouter(prefix="/api/v1/images")


def _engine(r):
    e = r.app.state.services.get("engine")
    if not e:
        raise HTTPException(503, "database unavailable")
    return e


@router.get("")
def list_images(request: Request, class_version_id: str = "", cursor: str = "", limit: int = 50, actor: str = Depends(principal)):
    with transaction(_engine(request)) as session:
        params: dict = {"limit": min(limit, 200)}
        where = []
        if class_version_id:
            where.append("a.class_version_id = :cvid")
            params["cvid"] = class_version_id
        if cursor:
            where.append("i.image_id > :cursor")
            params["cursor"] = cursor
        where_sql = ("WHERE " + " AND ".join(where)) if where else ""
        rows = session.execute(text(
            "SELECT i.image_id, i.sha256, i.mime_type, i.source_type, i.created_at,"
            " i.byte_size, a.class_version_id, a.label_source"
            " FROM image_object i"
            " LEFT JOIN class_assignment a ON a.image_id = i.image_id AND a.valid_to IS NULL"
            f" {where_sql}"
            " ORDER BY i.image_id LIMIT :limit"
        ), params).mappings().all()
        items = [dict(r) for r in rows]
        return {"items": items, "next_cursor": items[-1]["image_id"] if len(items) == params["limit"] else None}


@router.get("/quality")
def list_quality(request: Request, class_version_id: str = "", actor: str = Depends(principal)):
    with transaction(_engine(request)) as session:
        params: dict = {}
        where = "WHERE 1=1"
        if class_version_id:
            where += " AND iq.image_id IN (SELECT image_id FROM class_assignment WHERE class_version_id = :cvid AND valid_to IS NULL)"
            params["cvid"] = class_version_id
        rows = session.execute(text(
            "SELECT iq.quality_id, iq.image_id, iq.policy_version,"
            " iq.decision, iq.reason_codes, iq.created_at"
            " FROM image_quality iq"
            f" {where}"
            " ORDER BY iq.created_at DESC LIMIT 200"
        ), params).mappings().all()
        items = []
        for r in rows:
            d = dict(r)
            import json
            if isinstance(d.get("reason_codes"), str):
                d["reason_codes"] = json.loads(d["reason_codes"])
            items.append(d)
        return {"items": items}


@router.get("/{image_id}")
def get_image(image_id: str, request: Request, actor: str = Depends(principal)):
    with transaction(_engine(request)) as session:
        row = session.execute(text(
            "SELECT image_id, sha256, mime_type, source_type, byte_size, object_key, created_at"
            " FROM image_object WHERE image_id = :iid"
        ), {"iid": image_id}).mappings().first()
        if not row:
            raise HTTPException(404, "image not found")
        return dict(row)


@router.get("/{image_id}/file")
def get_image_file(image_id: str, request: Request, actor: str = Depends(principal)):
    with transaction(_engine(request)) as session:
        row = session.execute(text(
            "SELECT object_key, mime_type FROM image_object WHERE image_id = :iid"
        ), {"iid": image_id}).mappings().first()
    if not row:
        raise HTTPException(404, "image not found")
    storage = request.app.state.services.get("storage")
    if not storage:
        raise HTTPException(503, "storage unavailable")
    try:
        data = storage.get(row["object_key"])
    except FileNotFoundError:
        raise HTTPException(404, "image file not found in storage")
    return Response(content=data, media_type=row["mime_type"],
                    headers={"Cache-Control": "max-age=86400"})
MAX_FILES = 500
MAX_IMAGE_BYTES = 10 * 1024 * 1024
FORMATS = {".jpg": "JPEG", ".jpeg": "JPEG", ".png": "PNG", ".webp": "WEBP"}


def image_items(files, rejected):
    if len(files) > MAX_FILES:
        raise ValueError("maximum 500 images per import")
    if len(files) == 1 and PurePosixPath(files[0].filename or "").suffix.lower() == ".zip":
        try:
            with ZipFile(files[0].file) as archive:
                members = [member for member in archive.infolist() if not member.is_dir()]
                if len(members) > MAX_FILES:
                    raise ValueError("maximum 500 images per import")
                for member in members:
                    with archive.open(member) as stream:
                        yield from checked_image(member.filename, stream, rejected)
        except (BadZipFile, RuntimeError, NotImplementedError) as exc:
            raise ValueError("invalid or unsupported ZIP archive") from exc
    else:
        for file in files:
            yield from checked_image(file.filename or "", file.file, rejected)


def checked_image(name, stream, rejected):
    expected_format = FORMATS.get(PurePosixPath(name).suffix.lower())
    reason = "unsupported_image"
    if expected_format:
        data = stream.read(MAX_IMAGE_BYTES + 1)
        if len(data) > MAX_IMAGE_BYTES:
            reason = "file_too_large"
        else:
            reason = "invalid_image"
            try:
                with Image.open(BytesIO(data), formats=[expected_format]) as image:
                    image.verify()
            except (OSError, SyntaxError, ValueError, Image.DecompressionBombError):
                pass
            else:
                yield {"bytes": data, "mime_type": Image.MIME[expected_format], "source_type": "directory"}
                return
    rejected.append({"name": name, "reason": reason})


@router.post("/import", status_code=201)
def import_directory(
    request: Request,
    class_version_id: Annotated[UUID4, Form()],
    files: Annotated[list[UploadFile], File()],
    duplicate_policy: Annotated[Literal["skip", "overwrite"], Form()] = "skip",
    actor: str = Depends(principal),
):
    services = request.app.state.services
    require_capability(actor, "image.write", services, {"class_version_id": str(class_version_id)})
    storage = services.get("storage")
    engine = services.get("engine")
    if storage is None or engine is None:
        raise HTTPException(503, "image import storage or database unavailable")
    rejected = []
    try:
        with transaction(engine) as session:
            result = LoadingService(session, storage).import_images(
                str(class_version_id), image_items(files, rejected), duplicate_policy
            )
    except ValueError as exc:
        raise HTTPException(400, str(exc)) from exc
    except IntegrityError as exc:
        raise HTTPException(409, "concurrent image import; retry the request") from exc
    except OperationalError as exc:
        raise HTTPException(503, "image import database unavailable") from exc
    return {**result, "rejected": rejected}
