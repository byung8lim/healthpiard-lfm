"""TC-EVAL-01 and TC-EVAL-04: same labeled samples for both runtimes."""
import pytest

from app.evaluation.golden_runner import evaluate_golden
from app.evaluation.tflite_validation import compare_golden_logits


def test_golden_matrix_includes_unobserved_model_class():
    # Given a model class with no samples or predictions
    # When the Golden predictions are evaluated
    result = evaluate_golden([("a", "a"), ("b", "a")], class_ids=["a", "b", "c"])

    # Then every class is retained and the matrix is square
    assert len(result["confusion_matrix"]) == 9
    assert result["per_class"]["a"]["precision"] == 0.5
    assert result["per_class"]["b"]["recall"] == 0
    assert result["per_class"]["c"]["support"] == 0


@pytest.mark.parametrize("errors, expected", [(0, True), (10, False)])
def test_conversion_compares_f1_against_truth(errors, expected):
    # Given identical Golden inputs with two balanced labels
    truth = ["a"] * 50 + ["b"] * 50
    reference = [[1, 0]] * 50 + [[0, 1]] * 50
    converted = [[0, 1]] * errors + reference[errors:]

    # When the converted logits are compared with the original
    result = compare_golden_logits(truth, ["a", "b"], reference, converted)

    # Then conversion quality uses the per-class F1 drop
    assert result["c1_passed"] is True
    assert result["c2_passed"] is expected
    assert result["accuracy_drop_per_class"]["a"] == pytest.approx(errors / (100 - errors))
