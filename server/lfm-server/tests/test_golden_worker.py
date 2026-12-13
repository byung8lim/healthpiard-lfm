"""TC-EVAL-01, TC-EVAL-03 and TC-EVAL-04 worker contracts."""
from io import BytesIO

import numpy as np
from PIL import Image

from app.evaluation.bleed_detector import detect_bleed
from app.evaluation.golden_runner import evaluate_golden
from app.evaluation.golden_worker import preprocess_golden_image


def test_bleed_requires_multiple_incoming_classes_and_enough_target_samples():
    # Given two independently mislabeled classes and a supported target.
    pairs = [("a", "a")] * 10 + [("b", "a")] * 4 + [("c", "a")] * 4
    matrix = evaluate_golden(pairs, class_ids=("a", "b", "c"))["confusion_matrix"]

    # When the incoming false positives are evaluated against predictions of a.
    candidates = detect_bleed(matrix, fp_ratio_threshold=0.15, min_sample_count=10)

    # Then both contributors are counted in the candidate score.
    assert len(candidates) == 1
    assert candidates[0].class_version_id == "a"
    assert candidates[0].contributing_classes == ["b", "c"]
    assert candidates[0].score_f == 8 / 18
    assert detect_bleed(matrix, min_sample_count=11) == []


def test_golden_preprocessing_produces_float32_rgb():
    # Given a grayscale image and a rectangular RGB input contract.
    stream = BytesIO()
    Image.new("L", (2, 2), 128).save(stream, format="PNG")

    # When the worker prepares the shared inference tensor.
    tensor = preprocess_golden_image(
        stream.getvalue(), {"input_size": [3, 2], "color_space": "RGB", "normalization": "0-1"}
    )

    # Then the input shape and normalization match the model contract.
    assert tensor.shape == (2, 3, 3)
    assert tensor.dtype == np.float32
    np.testing.assert_allclose(tensor, 128 / 255)
