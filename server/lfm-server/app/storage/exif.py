"""이미지 메타데이터 정화; Phase 2 §3.1/§9.2, 쟁점-02, P6."""
from io import BytesIO

def strip_exif(image_bytes: bytes, mime_type: str) -> bytes:
    """JPEG/PNG 픽셀 데이터를 다시 인코딩해 EXIF 및 부가 메타데이터를 제거한다."""
    if mime_type not in {"image/jpeg", "image/png"}: raise ValueError("only JPEG and PNG are supported")
    try:
        from PIL import Image, ImageOps
    except ImportError as exc:
        raise ImportError("EXIF stripping requires Pillow; add 'Pillow>=10.0' to server/lfm-server/pyproject.toml") from exc
    with Image.open(BytesIO(image_bytes)) as source:
        image = ImageOps.exif_transpose(source)
        output = BytesIO()
        if mime_type == "image/jpeg": image.convert("RGB").save(output, format="JPEG", quality=95, optimize=True)
        else:
            image.save(output, format="PNG", optimize=True)
        return output.getvalue()
