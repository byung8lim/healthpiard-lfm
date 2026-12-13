"""Exercise the conversion and inference portion of detailed design §10.3."""
import numpy as np
import pytest

from app.evaluation.tflite_validation import compare_golden_logits, infer_float32_models


def test_keras_and_tflite_share_golden_inputs(tmp_path):
    tf = pytest.importorskip("tensorflow")
    if not hasattr(tf, "keras") or not hasattr(tf, "lite"):
        pytest.skip("TensorFlow installation does not provide Keras and TFLite")

    inputs = tf.keras.Input(batch_shape=(1, 2))
    model = tf.keras.Model(inputs, tf.keras.layers.Activation("softmax")(inputs))
    path = tmp_path / "classifier.keras"
    model.save(path)
    classes = ("a", "b")
    golden = [("a", np.array([3, 0], dtype=np.float32)), ("b", np.array([0, 3], dtype=np.float32))]

    artifact, labels, reference, tflite = infer_float32_models(path, classes, golden)
    result = compare_golden_logits(labels, classes, reference, tflite)
    assert artifact[4:8] == b"TFL3"
    assert result["c1_passed"] and result["c2_passed"]
    assert result["accuracy_drop"] == 0
