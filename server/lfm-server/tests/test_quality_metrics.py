from io import BytesIO
import numpy as np
from PIL import Image, ImageFilter
from app.pipeline.quality_metrics import measure_blur, measure_brightness, measure_noise, classify_quality

def encoded(array):
    out=BytesIO(); Image.fromarray(array.astype('uint8')).save(out,format='PNG'); return out.getvalue()

def test_blur_metric_separates_sharp_and_blurred_images():
    rng=np.random.default_rng(1); sharp=encoded(rng.integers(0,256,(128,128),dtype=np.uint8))
    image=Image.open(BytesIO(sharp)).filter(ImageFilter.GaussianBlur(5)); out=BytesIO(); image.save(out,format='PNG')
    assert measure_blur(sharp)>measure_blur(out.getvalue())

def test_brightness_metric_detects_dark_and_bright_images():
    assert measure_brightness(encoded(np.zeros((16,16)))) < .01
    assert measure_brightness(encoded(np.full((16,16),255))) > .99

def test_noise_measurement_is_nonnegative():
    assert measure_noise(encoded(np.random.default_rng(3).integers(0,256,(32,32)))) >= 0

def test_classify_isolates_blurry_image():
    data=encoded(np.full((32,32),120)); decision,reasons=classify_quality(data,{'min_blur_variance':50})
    assert decision=='isolate' and 'blur_below_minimum' in reasons

def test_classify_reviews_underexposed_image():
    data=encoded(np.zeros((32,32))); decision,reasons=classify_quality(data,{'min_blur_variance':1,'brightness_range':[.15,.95]})
    assert decision=='review' and 'brightness_too_low' in reasons

def test_classify_accepts_in_policy_image():
    rng=np.random.default_rng(8); data=encoded(rng.integers(40,220,(80,80)))
    decision,_=classify_quality(data,{'min_blur_variance':1,'brightness_range':[.1,.95],'max_noise':1})
    assert decision=='accepted'

def test_measurement_metrics_are_finite():
    data=encoded(np.full((16,16),128))
    assert all(np.isfinite(metric(data)) for metric in (measure_blur,measure_brightness,measure_noise))
