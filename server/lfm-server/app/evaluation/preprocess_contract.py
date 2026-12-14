"""전처리 계약 해시·필수 키 검증; Phase 2 §4.5, P1."""
import hashlib,json
def validate_contract(spec:dict,expected_hash:str)->dict:
    """계약 JSON의 canonical 해시와 입력 크기·색상·정규화 항목을 확인한다. Phase 2 §4.5."""
    digest=hashlib.sha256(json.dumps(spec,sort_keys=True,separators=(",",":"),ensure_ascii=False).encode()).hexdigest()
    required={"input_size","color_space","normalization"}; missing=sorted(required-set(spec))
    return {"valid":digest==expected_hash and not missing,"actual_hash":digest,"missing_fields":missing}


def preprocess_image(raw: bytes, spec: dict):
    """Decode and resize using the frozen training and inference contract."""
    from io import BytesIO

    import numpy as np
    from PIL import Image

    size = spec["input_size"]
    height, width = (size, size) if isinstance(size, int) else size
    color = spec["color_space"].upper()
    if color not in {"RGB", "BGR"} or min(height, width) <= 0:
        raise ValueError("Unsupported input size or color space")
    resize = Image.Resampling[spec.get("resize_method", "bicubic").upper()]
    with Image.open(BytesIO(raw)) as image:
        pixels = np.asarray(image.convert("RGB").resize((width, height), resize), dtype=np.float32)
    if color == "BGR":
        pixels = pixels[..., ::-1]
    normalization = spec["normalization"]
    if normalization in ("0_1", "[0,1]", "zero_to_one"):
        return pixels / 255
    if normalization in ("minus_one_to_one", "[-1,1]"):
        return pixels / 127.5 - 1
    if normalization == "none":
        return pixels
    if isinstance(normalization, dict):
        return (pixels - normalization["offset"]) / normalization["scale"]
    raise ValueError(f"Unsupported normalization: {normalization}")
