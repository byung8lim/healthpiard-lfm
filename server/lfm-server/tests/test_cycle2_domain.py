from datetime import datetime
from types import SimpleNamespace

import pytest

from app.evaluation.bleed_detector import compute_bleed_candidates
from app.evaluation.confusion_matrix import class_metrics, collect_confusion_matrix
from app.evaluation.golden_runner import evaluate_golden
from app.evaluation.preprocess_contract import validate_contract
from app.evaluation.tflite_validation import validate_float32_conversion
from app.evaluation.device_runtime import compare_device_outputs
from app.config.defaults import CYCLE2_DOMAIN_KEYS
from app.impact.service import ALLOWED
from app.evaluation.tflite_validation import validate_float32_conversion
from app.evaluation.preprocess_contract import validate_contract
from app.evaluation.device_runtime import compare_device_outputs


def test_bleed_formula_a_detects_two_contributors():
    rows = [
        SimpleNamespace(evaluation_id="e", true_class_version_id="A", predicted_class_version_id="A", count=70),
        SimpleNamespace(evaluation_id="e", true_class_version_id="A", predicted_class_version_id="X", count=30),
        SimpleNamespace(evaluation_id="e", true_class_version_id="B", predicted_class_version_id="B", count=70),
        SimpleNamespace(evaluation_id="e", true_class_version_id="B", predicted_class_version_id="X", count=30),
        SimpleNamespace(evaluation_id="e", true_class_version_id="X", predicted_class_version_id="X", count=40),
    ]
    found = compute_bleed_candidates(rows, tau_f=.2, tau_pair=.1, min_support=30)
    candidate = next(c for c in found if c.class_version_id == "X")
    assert candidate.score_f == pytest.approx(.3)
    assert candidate.contributing_classes == ["A", "B"]


def test_bleed_low_support_is_held():
    rows = [SimpleNamespace(evaluation_id="e", true_class_version_id="X", predicted_class_version_id="X", count=2)]
    c = compute_bleed_candidates(rows, min_support=30)[0]
    assert c.hold_reason == "insufficient_support"


def test_confusion_matrix_and_metrics():
    entries = collect_confusion_matrix([("a", "a"), ("a", "b"), ("b", "b")], "e", "release", "r")
    metrics = class_metrics(entries)
    assert metrics["a"]["recall"] == pytest.approx(.5)
    assert metrics["b"]["precision"] == pytest.approx(.5)


def test_golden_runner_empty_does_not_claim_accuracy():
    assert evaluate_golden([])["top1"] is None


def test_preprocess_contract_hash_and_required_fields():
    import hashlib, json
    spec = {"input_size": [224, 224], "color_space": "RGB", "normalization": "0-1"}
    digest = hashlib.sha256(json.dumps(spec, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode()).hexdigest()
    assert validate_contract(spec, digest)["valid"]
    assert not validate_contract({"input_size": 1}, digest)["valid"]


def test_tflite_conversion_checks_top1_agreement():
    result = validate_float32_conversion([[.9, .1], [.2, .8]], [[.8, .2], [.7, .3]])
    assert result["agreement"] == .5
    assert not result["passed"]


def test_device_runtime_rejects_length_mismatch():
    assert compare_device_outputs([1.], [1., 2.])["reason"] == "output_length_mismatch"


def test_cycle2_domain_config_defaults_are_present():
    keys = {(x["namespace"], x["key_name"]): x["default"] for x in CYCLE2_DOMAIN_KEYS}
    assert keys[("bleed", "formula_a.tau_f")] == .2
    assert keys[("release", "device_agreement_threshold")] == .95
    assert len(CYCLE2_DOMAIN_KEYS) == 9


def test_impact_state_machine_is_sequential():
    assert "analysis_complete" in ALLOWED["open"]
    assert "user_transition_complete" not in ALLOWED["open"]
    assert not ALLOWED["user_transition_complete"]


@pytest.mark.parametrize("truth,prediction,expected", [
    ([1., 0.], [1., 0.], 1.), ([0., 1.], [1., 0.], 0.),
    ([0., 1.], [0., 1.], 1.), ([.2, .8], [.9, .1], 0.),
])
def test_tflite_top1_agreement_cases(truth, prediction, expected):
    assert validate_float32_conversion([truth], [prediction])["agreement"] == expected


@pytest.mark.parametrize("reference,observed,expected", [
    ([.1], [.1], True), ([.1], [.2], False), ([0., 1.], [0., 1.], True),
])
def test_device_runtime_tolerance_cases(reference, observed, expected):
    assert compare_device_outputs(reference, observed)["compatible"] is expected


@pytest.mark.parametrize("spec,valid", [
    ({"input_size": 224, "color_space": "RGB", "normalization": "zero_one"}, True),
    ({"input_size": 224, "color_space": "RGB"}, False),
])
def test_preprocess_contract_required_fields(spec, valid):
    import hashlib, json
    digest = hashlib.sha256(json.dumps(spec, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode()).hexdigest()
    assert validate_contract(spec, digest)["valid"] is valid


@pytest.mark.parametrize("pairs,expected", [
    ([("a", "a")], 1.), ([("a", "b")], 0.),
    ([("a", "a"), ("b", "b")], 1.),
])
def test_golden_accuracy_cases(pairs, expected):
    assert evaluate_golden(pairs)["top1"] == expected


@pytest.mark.parametrize("key,expected", [
    ("formula_a.tau_f", .20), ("formula_a.tau_pair", .10),
    ("formula_a.min_support", 30), ("device_agreement_threshold", .95),
])
def test_domain_threshold_defaults(key, expected):
    assert expected in [x["default"] for x in CYCLE2_DOMAIN_KEYS if x["key_name"] == key]


def test_no_active_model_class_is_automatically_removed():
    candidates = compute_bleed_candidates([
        SimpleNamespace(evaluation_id="e", true_class_version_id="a", predicted_class_version_id="x", count=100),
        SimpleNamespace(evaluation_id="e", true_class_version_id="b", predicted_class_version_id="x", count=100),
        SimpleNamespace(evaluation_id="e", true_class_version_id="x", predicted_class_version_id="x", count=50),
    ], min_support=1)
    assert all(candidate.operator_decision == "pending" for candidate in candidates)
