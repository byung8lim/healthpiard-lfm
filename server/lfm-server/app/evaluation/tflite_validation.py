"""Float32 원본과 TFLite 결과 대조; Phase 2 §4.7, P1."""
from math import isclose, isfinite
import json

from sqlalchemy import text

from app.config.defaults import RUNTIME_KEYS
from app.config.repository import ConfigRepository
from .golden_runner import evaluate_golden


def infer_float32_models(model_path, class_ids, golden_samples):
    """Convert a Keras model and run both runtimes on identical preprocessed samples."""
    import numpy as np
    import tensorflow as tf

    model = tf.keras.models.load_model(model_path, compile=False)
    artifact = tf.lite.TFLiteConverter.from_keras_model(model).convert()
    interpreter = tf.lite.Interpreter(model_content=artifact, num_threads=1)
    interpreter.allocate_tensors()
    inputs = interpreter.get_input_details()
    outputs = interpreter.get_output_details()
    if len(inputs) != 1 or len(outputs) != 1:
        raise ValueError("expected one model input and one classifier output")
    input_spec, output_spec = inputs[0], outputs[0]
    if input_spec["dtype"] != np.float32 or output_spec["dtype"] != np.float32:
        raise ValueError("expected Float32 inference tensors")
    if tuple(output_spec["shape"]) != (1, len(class_ids)):
        raise ValueError("classifier output does not match the ordered label map")

    truth, original, converted = [], [], []
    for label, sample in golden_samples:
        tensor = np.asarray(sample, dtype=np.float32)[None, ...]
        if tuple(tensor.shape) != tuple(input_spec["shape"]) or not np.isfinite(tensor).all():
            raise ValueError("Golden input does not match the model input contract")
        output = np.asarray(model(tensor, training=False))
        if output.shape != (1, len(class_ids)):
            raise ValueError("Keras output does not match the ordered label map")
        original.append(output[0].tolist())
        interpreter.set_tensor(input_spec["index"], tensor)
        interpreter.invoke()
        converted.append(interpreter.get_tensor(output_spec["index"])[0].tolist())
        truth.append(label)
    return artifact, truth, original, converted


def compare_golden_logits(
    truth, class_ids, reference_logits, tflite_logits,
    *, min_class_accuracy=0.80, max_accuracy_drop=0.03,
):
    """Apply the C1 and C2 quality gates to the same labeled Golden samples."""
    if not truth or not class_ids or len(truth) != len(reference_logits) or len(truth) != len(tflite_logits):
        raise ValueError("both models require the same non-empty Golden Set")
    if not 0 <= min_class_accuracy <= 1 or not 0 <= max_accuracy_drop <= 1:
        raise ValueError("invalid Golden quality thresholds")

    def measure(logits):
        pairs = []
        for label, scores in zip(truth, logits):
            if len(scores) != len(class_ids) or not all(isfinite(score) for score in scores):
                raise ValueError("invalid model output for the Golden class map")
            index = max(range(len(class_ids)), key=scores.__getitem__)
            pairs.append((label, class_ids[index]))
        return evaluate_golden(pairs, class_ids=class_ids)

    reference = measure(reference_logits)
    converted = measure(tflite_logits)
    drops = {
        label: reference["per_class"][label]["f1"] - converted["per_class"][label]["f1"]
        for label in class_ids
    }
    return {
        "reference": reference,
        "tflite": converted,
        "accuracy_drop": reference["top1"] - converted["top1"],
        "accuracy_drop_per_class": drops,
        "c1_passed": all(
            metrics["support"] > 0 and metrics["f1"] >= min_class_accuracy
            for metrics in converted["per_class"].values()
        ),
        "c2_passed": all(
            drop <= max_accuracy_drop or isclose(drop, max_accuracy_drop, abs_tol=1e-12)
            for drop in drops.values()
        ),
    }


def validate_float32_conversion(reference_logits:list[list[float]],tflite_logits:list[list[float]],max_accuracy_drop:float=0.03)->dict:
    """고정 Golden logits에서 top-1 일치율 하락을 계산한다. Phase 2 §4.7."""
    if len(reference_logits)!=len(tflite_logits): raise ValueError("평가 표본 수가 다릅니다")
    if not reference_logits: return {"agreement":None,"accuracy_drop":None,"passed":False,"reason":"empty_golden_set"}
    if any(not a or not b or len(a)!=len(b) for a,b in zip(reference_logits,tflite_logits)):
        raise ValueError("logit 길이가 비어 있거나 서로 다릅니다")
    agree=sum(max(range(len(a)),key=a.__getitem__)==max(range(len(b)),key=b.__getitem__) for a,b in zip(reference_logits,tflite_logits))/len(reference_logits)
    return {"agreement":agree,"accuracy_drop":1-agree,"passed":1-agree<=max_accuracy_drop}


def record_golden_comparison(
    session, evaluation_id, golden_version_id, artifact_hash,
    truth, class_ids, reference_logits, tflite_logits, *, golden_evaluation_id,
):
    """Persist comparison evidence and finish the evaluation in one transaction."""
    evaluation = session.execute(text("""
        SELECT evaluation_type, status, config_version_id FROM evaluation_run
        WHERE evaluation_id=:id FOR UPDATE
    """), {"id": evaluation_id}).mappings().first()
    if (not evaluation or evaluation["evaluation_type"] != "tflite_consistency"
            or evaluation["status"] not in {"queued", "running"}):
        raise ValueError("an unfinished TFLite evaluation is required")
    config = {entry.key: entry.value for entry in
              ConfigRepository(session).entries(evaluation["config_version_id"])}
    result = compare_golden_logits(
        truth, class_ids, reference_logits, tflite_logits,
        min_class_accuracy=config.get("min_class_accuracy", RUNTIME_KEYS["release", "min_class_accuracy"][1]),
        max_accuracy_drop=config.get("max_tflite_accuracy_drop", RUNTIME_KEYS["release", "max_tflite_accuracy_drop"][1]),
    )
    per_class = {
        label: {**result["tflite"]["per_class"][label], "accuracy_drop": drop}
        for label, drop in result["accuracy_drop_per_class"].items()
    }
    session.execute(text("""
        INSERT INTO tflite_evaluation_result(evaluation_id,golden_version_id,golden_evaluation_id,artifact_hash,per_class)
        VALUES(:id,:golden,:golden_evaluation,:artifact,:metrics)
    """), {"id": evaluation_id, "golden": golden_version_id, "artifact": artifact_hash,
           "golden_evaluation": golden_evaluation_id, "metrics": json.dumps(per_class, allow_nan=False)})
    session.execute(text("""
        UPDATE evaluation_run SET status='succeeded',finished_at=CURRENT_TIMESTAMP
        WHERE evaluation_id=:id
    """), {"id": evaluation_id})
    return result
