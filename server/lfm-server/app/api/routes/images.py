"""F-INGEST-02 directory and ZIP uploads."""
from io import BytesIO
from pathlib import PurePosixPath
from typing import Annotated, Literal
from zipfile import BadZipFile, ZipFile

from fastapi import APIRouter, Depends, File, Form, HTTPException, Request, UploadFile
from PIL import Image
from pydantic import UUID4
from sqlalchemy.exc import IntegrityError, OperationalError

from app.api.middleware.auth import principal
from app.api.middleware.capability import require_capability
from app.db.transactions import transaction
from app.pipeline.loading import LoadingService

router = APIRouter(prefix="/api/v1/images")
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
