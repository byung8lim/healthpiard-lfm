"""이미지 품질 신호를 측정하고 설정 정책에 따라 분류한다."""
import io
import numpy as np
from PIL import Image, ImageFilter

def _gray(image_bytes: bytes) -> np.ndarray:
    """입력 이미지를 정규화한 grayscale 배열로 연다."""
    with Image.open(io.BytesIO(image_bytes)) as image:
        return np.asarray(image.convert("L"), dtype=np.float32) / 255.0

def measure_blur(image_bytes: bytes) -> float:
    """Laplacian 분산을 반환한다. 값이 낮을수록 흐리다."""
    image=_gray(image_bytes)
    lap=np.zeros_like(image)
    lap[1:-1,1:-1]=(-4*image[1:-1,1:-1]+image[:-2,1:-1]+image[2:,1:-1]+image[1:-1,:-2]+image[1:-1,2:])
    return float(lap.var() * 1_000_000)

def measure_brightness(image_bytes: bytes) -> float:
    """평균 luminance를 0~1 범위로 반환한다."""
    return float(_gray(image_bytes).mean())

def measure_noise(image_bytes: bytes) -> float:
    """고주파 잔차의 평균 절대 크기를 정규화해 근사한다."""
    image=_gray(image_bytes)
    smooth=np.asarray(Image.fromarray((image*255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(radius=1)),dtype=np.float32)/255.0
    return float(np.clip(np.abs(image-smooth).mean()*4.0,0.0,1.0))

def classify_quality(image_bytes: bytes, policy: dict) -> tuple[str,list[str]]:
    """실측 지표와 policy로 accepted/review/isolate/rejected를 결정한다."""
    blur=measure_blur(image_bytes); brightness=measure_brightness(image_bytes); noise=measure_noise(image_bytes)
    low,high=policy.get("brightness_range",[0.15,0.95]); reasons=[]
    if blur<float(policy.get("min_blur_variance",50)): reasons.append("blur_below_minimum")
    if brightness<float(low): reasons.append("brightness_too_low")
    elif brightness>float(high): reasons.append("brightness_too_high")
    if noise>float(policy.get("max_noise",0.3)): reasons.append("noise_above_maximum")
    if any(x.startswith("brightness") for x in reasons): decision="review"
    elif "blur_below_minimum" in reasons: decision="isolate"
    elif "noise_above_maximum" in reasons: decision="isolate"
    else: decision="accepted"
    return decision,reasons
