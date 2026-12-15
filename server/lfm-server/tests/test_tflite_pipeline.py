"""Phase 3 Cycle 6 — C1·C2 단위 테스트 (TC-C1-01 ~ TC-TF-02)."""
import pytest
from unittest.mock import MagicMock

try:
    import tensorflow as tf
    # TF2 에서는 tf.keras, TF2.16+ 에서는 별도 keras 패키지
    try:
        _keras = tf.keras
    except AttributeError:
        import keras as _keras
        tf.keras = _keras  # type: ignore[attr-defined]
    HAS_TF = True
except ImportError:
    HAS_TF = False


# ---------------------------------------------------------------------------
# Fixtures
# ---------------------------------------------------------------------------

@pytest.fixture
def dummy_keras_model(tmp_path):
    if not HAS_TF:
        pytest.skip("TensorFlow not installed")
    keras = tf.keras
    model = keras.Sequential([
        keras.layers.Input(shape=(5, 5, 1)),
        keras.layers.Flatten(),
        keras.layers.Dense(3, activation="softmax"),
    ])
    path = str(tmp_path / "dummy_model.h5")
    model.save(path)
    return path, ["cat", "dog", "bird"]


def _make_logits(labels, class_ids, correct=True):
    """주어진 label 순서로 완벽(correct=True) 또는 틀린 logits를 생성한다."""
    result = []
    for label in labels:
        idx = class_ids.index(label)
        scores = [0.1] * len(class_ids)
        if correct:
            scores[idx] = 0.9
        else:
            # 항상 첫 번째 클래스로 예측
            scores[0] = 0.9 if idx != 0 else 0.1
        result.append(scores)
    return result


# ---------------------------------------------------------------------------
# TC-C1-01: 완벽 예측 → C1 통과
# ---------------------------------------------------------------------------

def test_c1_pass_perfect_logits():
    from app.evaluation.tflite_validation import compare_golden_logits

    class_ids = ["cat", "dog", "bird"]
    truth = ["cat", "dog", "bird", "cat", "dog"]
    logits = _make_logits(truth, class_ids, correct=True)

    result = compare_golden_logits(truth, class_ids, logits, logits)
    assert result["c1_passed"], "완벽 예측은 C1을 통과해야 한다"


# ---------------------------------------------------------------------------
# TC-C1-02: 클래스 정확도 0.79 → C1 실패
# ---------------------------------------------------------------------------

def test_c1_fail_low_accuracy():
    from app.evaluation.tflite_validation import compare_golden_logits

    class_ids = ["cat", "dog"]
    # cat 2개 중 1개만 맞춤 → cat F1 = 0.5 < 0.80
    truth = ["cat", "cat", "dog", "dog"]
    tflite_logits = [
        [0.9, 0.1],  # cat → cat (맞음)
        [0.1, 0.9],  # cat → dog (틀림)
        [0.1, 0.9],  # dog → dog (맞음)
        [0.1, 0.9],  # dog → dog (맞음)
    ]
    result = compare_golden_logits(truth, class_ids, tflite_logits, tflite_logits)
    assert not result["c1_passed"], "정확도 0.79 이하이면 C1이 실패해야 한다"


# ---------------------------------------------------------------------------
# TC-C2-01: F1 차이 ≤ 0.03 → C2 통과
# ---------------------------------------------------------------------------

def test_c2_pass_small_drop():
    from app.evaluation.tflite_validation import compare_golden_logits

    class_ids = ["cat", "dog"]
    truth = ["cat", "cat", "dog", "dog"]
    perfect = [[0.9, 0.1], [0.9, 0.1], [0.1, 0.9], [0.1, 0.9]]
    # TFLite도 동일하게 완벽 → drop = 0
    result = compare_golden_logits(truth, class_ids, perfect, perfect)
    assert result["c2_passed"], "drop=0 이면 C2를 통과해야 한다"


# ---------------------------------------------------------------------------
# TC-C2-02: F1 차이 0.04 → C2 실패
# ---------------------------------------------------------------------------

def test_c2_fail_large_drop():
    from app.evaluation.tflite_validation import compare_golden_logits

    class_ids = ["cat", "dog", "bird"]
    # reference: 완벽
    truth = ["cat"] * 5 + ["dog"] * 5 + ["bird"] * 5
    ref = _make_logits(truth, class_ids, correct=True)
    # tflite: cat 2개를 dog로 예측 → cat recall 하락
    tflite = list(ref)
    tflite[0] = [0.1, 0.9, 0.0]  # cat → dog
    tflite[1] = [0.1, 0.9, 0.0]  # cat → dog

    result = compare_golden_logits(truth, class_ids, ref, tflite, max_accuracy_drop=0.03)
    assert not result["c2_passed"], "drop > 0.03 이면 C2가 실패해야 한다"


# ---------------------------------------------------------------------------
# TC-TF-01: 더미 Keras 모델 → TFLite 변환 성공 (TF 필요)
# ---------------------------------------------------------------------------

def test_tf_keras_to_tflite_conversion(dummy_keras_model):
    import numpy as np
    from app.evaluation.tflite_validation import infer_float32_models

    model_path, class_ids = dummy_keras_model
    # 더미 샘플 3장
    samples = [
        ("cat", np.random.rand(5, 5, 1).tolist()),
        ("dog", np.random.rand(5, 5, 1).tolist()),
        ("bird", np.random.rand(5, 5, 1).tolist()),
    ]
    tflite_bytes, truth, float32_logits, tflite_logits = infer_float32_models(
        model_path, class_ids, samples
    )
    assert isinstance(tflite_bytes, bytes) and len(tflite_bytes) > 0
    assert len(truth) == len(samples)
    assert len(float32_logits) == len(samples)
    assert len(tflite_logits) == len(samples)


# ---------------------------------------------------------------------------
# TC-TF-02: GoldenManifestReader + InferenceAdapter 연결 (mock session)
# ---------------------------------------------------------------------------

def test_golden_manifest_inference_adapter_connection(tmp_path):
    """mock session 으로 GoldenManifestReader → InferenceAdapter 연결을 검증한다."""
    import numpy as np
    from app.evaluation.golden_manifest import GoldenManifestReader
    from app.evaluation.inference_adapter import InferenceAdapter

    # mock session: golden_set_version 존재, golden_image 2행
    session = MagicMock()
    session.execute.side_effect = [
        MagicMock(scalar=MagicMock(return_value=1)),       # EXISTS 쿼리
        MagicMock(fetchall=MagicMock(return_value=[       # JOIN 쿼리
            MagicMock(label="cat", pixel_data=np.zeros((5, 5, 1)).tolist()),
            MagicMock(label="dog", pixel_data=np.ones((5, 5, 1)).tolist()),
        ])),
    ]

    reader = GoldenManifestReader(session)
    samples = reader.load("v-001")
    assert len(samples) == 2
    assert samples[0][0] == "cat"
    assert samples[1][0] == "dog"

    # InferenceAdapter 는 TF 없으면 import 에러가 나므로 여기서는 경로만 확인
    dummy_meta = {"class_version_ids": ["cls-1", "cls-2"], "preprocess_contract": {"input_size": 224, "color_space": "RGB", "normalization": "0-1"}}
    from unittest.mock import patch
    with patch.object(InferenceAdapter, "load_keras", return_value=None):
        adapter = InferenceAdapter("dummy_path.h5", "keras", metadata=dummy_meta)
    assert adapter.model_type == "keras"
