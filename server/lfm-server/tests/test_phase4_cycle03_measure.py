"""Phase 4 Cycle 3: measure_tflite_accuracy CLI 단위 테스트; P1·C1·C2."""
from __future__ import annotations
import json
from pathlib import Path
from unittest.mock import MagicMock, patch

import pytest


# ---------------------------------------------------------------------------
# 헬퍼
# ---------------------------------------------------------------------------

def _make_result(top1=0.85, drop=0.02, agree=0.90, n_pass=True, a_pass=True):
    return {
        "top1_accuracy": top1,
        "accuracy_drop": drop,
        "agreement_rate": agree,
        "numeric_pass": n_pass,
        "accuracy_pass": a_pass,
        "per_class": {
            "classA": {"precision": 0.90, "recall": 0.88, "f1": 0.89},
            "classB": {"precision": 0.75, "recall": 0.80, "f1": 0.77},
        },
        "max_abs_error": 0.015,
        "support": 50,
        "disagreements": [],
    }


# ---------------------------------------------------------------------------
# T1: 인수 파서 기본값 검증
# ---------------------------------------------------------------------------

def test_parser_defaults():
    from ops.measure_tflite_accuracy import _build_parser
    p = _build_parser()
    args = p.parse_args([
        "--golden-version-id", "v1",
        "--keras-path", "m.keras",
        "--tflite-path", "m.tflite",
    ])
    assert args.image_size == 224
    assert args.max_accuracy_drop == pytest.approx(0.03)
    assert args.min_accuracy == pytest.approx(0.80)
    assert args.output_json is None


# ---------------------------------------------------------------------------
# T2: _print_report PASS 경로 → 종료코드 0
# ---------------------------------------------------------------------------

def test_print_report_pass(capsys):
    from ops.measure_tflite_accuracy import _print_report
    code = _print_report(_make_result(), min_accuracy=0.80, max_drop=0.03)
    assert code == 0
    out = capsys.readouterr().out
    assert "PASS" in out


# ---------------------------------------------------------------------------
# T3: _print_report FAIL (accuracy_pass=False) → 종료코드 1
# ---------------------------------------------------------------------------

def test_print_report_fail_accuracy(capsys):
    from ops.measure_tflite_accuracy import _print_report
    code = _print_report(_make_result(top1=0.70, a_pass=False), min_accuracy=0.80, max_drop=0.03)
    assert code == 1
    out = capsys.readouterr().out
    assert "FAIL" in out


# ---------------------------------------------------------------------------
# T4: _print_report FAIL (numeric_pass=False) → 종료코드 1
# ---------------------------------------------------------------------------

def test_print_report_fail_numeric(capsys):
    from ops.measure_tflite_accuracy import _print_report
    code = _print_report(_make_result(drop=0.05, n_pass=False), min_accuracy=0.80, max_drop=0.03)
    assert code == 1


# ---------------------------------------------------------------------------
# T5: DB URL 없을 때 _get_engine → sys.exit(1)
# ---------------------------------------------------------------------------

def test_get_engine_no_url(monkeypatch):
    monkeypatch.delenv("DATABASE_URL", raising=False)
    from ops.measure_tflite_accuracy import _get_engine
    with pytest.raises(SystemExit) as exc:
        _get_engine(None)
    assert exc.value.code == 1


# ---------------------------------------------------------------------------
# T6: _record_evaluation_run — evaluation_run INSERT 호출 확인
# ---------------------------------------------------------------------------

def test_record_evaluation_run_called():
    from ops.measure_tflite_accuracy import _record_evaluation_run
    session = MagicMock()
    _record_evaluation_run(session, "v42", _make_result())
    session.execute.assert_called_once()
    call_sql = str(session.execute.call_args[0][0])
    assert "evaluation_run" in call_sql
    session.commit.assert_called_once()


# ---------------------------------------------------------------------------
# T7: _record_evaluation_run — 예외 발생 시 WARNING만 출력, 미전파
# ---------------------------------------------------------------------------

def test_record_evaluation_run_ignores_error(capsys):
    from ops.measure_tflite_accuracy import _record_evaluation_run
    session = MagicMock()
    session.execute.side_effect = Exception("no such table")
    _record_evaluation_run(session, "v1", _make_result())  # 예외 전파 없음
    err = capsys.readouterr().err
    assert "WARNING" in err


# ---------------------------------------------------------------------------
# T8: main() — 전체 흐름 mocking, PASS → 0
# ---------------------------------------------------------------------------

def test_main_pass_flow(tmp_path, monkeypatch):
    out_json = tmp_path / "result.json"
    result = _make_result()

    monkeypatch.setenv("DATABASE_URL", "sqlite:///:memory:")

    with (
        patch("ops.measure_tflite_accuracy._get_engine") as mock_engine,
        patch("ops.measure_tflite_accuracy._record_evaluation_run"),
        patch("app.evaluation.golden_runner.run_golden_evaluation_with_keras", return_value=result),
    ):
        mock_session = MagicMock()
        mock_engine.return_value.begin.return_value.__enter__ = MagicMock(return_value=mock_session)
        mock_engine.return_value.begin.return_value.__exit__ = MagicMock(return_value=False)

        # Session context manager
        import sqlalchemy.orm
        with patch.object(sqlalchemy.orm, "Session") as MockSession:
            MockSession.return_value.__enter__ = MagicMock(return_value=mock_session)
            MockSession.return_value.__exit__ = MagicMock(return_value=False)

            from ops.measure_tflite_accuracy import main
            code = main([
                "--golden-version-id", "v1",
                "--keras-path", "m.keras",
                "--tflite-path", "m.tflite",
                "--output-json", str(out_json),
            ])

    assert code == 0
    assert out_json.exists()
    data = json.loads(out_json.read_text())
    assert data["top1_accuracy"] == pytest.approx(0.85)


# ---------------------------------------------------------------------------
# T9: main() — FAIL 흐름 → 종료코드 1
# ---------------------------------------------------------------------------

def test_main_fail_flow(monkeypatch):
    result = _make_result(top1=0.60, drop=0.10, n_pass=False, a_pass=False)
    monkeypatch.setenv("DATABASE_URL", "sqlite:///:memory:")

    with (
        patch("ops.measure_tflite_accuracy._get_engine"),
        patch("ops.measure_tflite_accuracy._record_evaluation_run"),
        patch("app.evaluation.golden_runner.run_golden_evaluation_with_keras", return_value=result),
    ):
        import sqlalchemy.orm
        with patch.object(sqlalchemy.orm, "Session") as MockSession:
            MockSession.return_value.__enter__ = MagicMock(return_value=MagicMock())
            MockSession.return_value.__exit__ = MagicMock(return_value=False)

            from ops.measure_tflite_accuracy import main
            code = main([
                "--golden-version-id", "v1",
                "--keras-path", "m.keras",
                "--tflite-path", "m.tflite",
            ])

    assert code == 1
