"""TFLite Float32 정확도 측정 CLI; Phase 4 Cycle 3, P1·C1·C2.

사용법:
  python -m ops.measure_tflite_accuracy \\
      --golden-version-id <id> \\
      --keras-path /path/to/model.keras \\
      --tflite-path /path/to/model.tflite \\
      --image-size 224 \\
      [--db-url mysql+pymysql://...] \\
      [--output-json /path/out.json]

기준 출처:
  Phase 2 §4.7 (C1: class accuracy ≥ 80%, C2: accuracy_drop ≤ 3%)
"""
from __future__ import annotations
import argparse
import json
import os
import sys
from datetime import datetime, timezone
from pathlib import Path


def _build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(description="Keras vs TFLite float32 정확도 측정")
    p.add_argument("--golden-version-id", required=True, help="golden_set_version.id")
    p.add_argument("--keras-path", required=True, help="Keras 모델 경로 (.keras / SavedModel)")
    p.add_argument("--tflite-path", required=True, help="TFLite 모델 경로 (.tflite)")
    p.add_argument("--image-size", type=int, default=224, help="입력 이미지 한 변 픽셀 (기본 224)")
    p.add_argument("--db-url", default=None, help="DATABASE_URL 오버라이드")
    p.add_argument("--output-json", default=None, help="결과 JSON 저장 경로")
    p.add_argument("--max-accuracy-drop", type=float, default=0.03,
                   help="C2 허용 최대 정확도 하락 (기본 0.03=3%%)")
    p.add_argument("--min-accuracy", type=float, default=0.80,
                   help="C1 최소 클래스 정확도 (기본 0.80=80%%)")
    return p


def _get_engine(db_url: str | None):
    from sqlalchemy import create_engine
    url = db_url or os.environ.get("DATABASE_URL")
    if not url:
        print("ERROR: --db-url 또는 DATABASE_URL 환경변수가 필요합니다.", file=sys.stderr)
        sys.exit(1)
    return create_engine(url)


def _record_evaluation_run(session, golden_version_id: str, result: dict) -> None:
    """evaluation_run 테이블에 결과를 기록한다."""
    try:
        session.execute(
            "INSERT INTO evaluation_run "
            "(golden_version_id, run_type, top1_accuracy, accuracy_drop, agreement_rate, "
            " numeric_pass, accuracy_pass, run_at) "
            "VALUES (:gv, :rt, :top1, :drop, :agree, :npass, :apass, :ran_at)",
            {
                "gv": golden_version_id,
                "rt": "tflite_vs_keras",
                "top1": result.get("top1_accuracy"),
                "drop": result.get("accuracy_drop"),
                "agree": result.get("agreement_rate"),
                "npass": int(result.get("numeric_pass", False)),
                "apass": int(result.get("accuracy_pass", False)),
                "ran_at": datetime.now(timezone.utc),
            },
        )
        session.commit()
    except Exception as exc:  # noqa: BLE001
        # evaluation_run 테이블 미생성 환경에서도 측정 결과는 출력한다.
        print(f"WARNING: evaluation_run 기록 실패 (테이블 미존재 가능성): {exc}", file=sys.stderr)


def _print_report(result: dict, min_accuracy: float, max_drop: float) -> int:
    """측정 결과를 출력하고 종료 코드를 반환한다."""
    top1 = result.get("top1_accuracy")
    drop = result.get("accuracy_drop")
    agree = result.get("agreement_rate")
    n_pass = result.get("numeric_pass", False)
    a_pass = result.get("accuracy_pass", False)

    print("\n========== TFLite Float32 정확도 측정 결과 ==========")
    print(f"  TFLite top-1 정확도  : {top1:.4f} ({top1*100:.1f}%)  {'✓ PASS' if a_pass else '✗ FAIL'} (기준 ≥{min_accuracy*100:.0f}%)")
    print(f"  Keras 대비 하락폭    : {drop:.4f} ({drop*100:.2f}%)  {'✓ PASS' if n_pass else '✗ FAIL'} (기준 ≤{max_drop*100:.1f}%)")
    print(f"  Top-1 일치율         : {agree:.4f} ({agree*100:.1f}%)")

    per_class = result.get("per_class", {})
    if per_class:
        print("\n  클래스별 정확도:")
        for cls, m in sorted(per_class.items()):
            prec = m.get("precision", 0.0)
            flag = "✓" if prec >= min_accuracy else "✗"
            print(f"    {flag} {cls}: precision={prec:.3f}  recall={m.get('recall',0.):.3f}  f1={m.get('f1',0.):.3f}")

    overall = a_pass and n_pass
    print(f"\n  종합 판정: {'✓ PASS (C1·C2 충족)' if overall else '✗ FAIL (C1 또는 C2 미충족)'}")
    print("=" * 52)
    return 0 if overall else 1


def main(argv: list[str] | None = None) -> int:
    args = _build_parser().parse_args(argv)

    config = {
        "max_tflite_absolute_error": args.max_accuracy_drop,
        "min_release_holdout_accuracy": args.min_accuracy,
        "min_top1_agreement": 0.70,
    }

    engine = _get_engine(args.db_url)
    from sqlalchemy.orm import Session as _Session

    # storage: DB에서 bytes로 직접 읽는 단순 어댑터
    class _DBStorage:
        def __init__(self, sess):
            self._sess = sess

        def read_bytes(self, path: str) -> bytes:
            row = self._sess.execute(
                "SELECT raw_bytes FROM image_object WHERE storage_path = :p",
                {"p": path},
            ).first()
            if row is None:
                raise FileNotFoundError(f"image_object에서 찾을 수 없음: {path}")
            return bytes(row[0])

    with _Session(engine) as session:
        storage = _DBStorage(session)

        from app.evaluation.golden_runner import run_golden_evaluation_with_keras
        result = run_golden_evaluation_with_keras(
            session=session,
            golden_version_id=args.golden_version_id,
            keras_path=args.keras_path,
            tflite_path=args.tflite_path,
            config=config,
            storage=storage,
            image_size=args.image_size,
        )

        _record_evaluation_run(session, args.golden_version_id, result)

    if args.output_json:
        out_path = Path(args.output_json)
        out_path.parent.mkdir(parents=True, exist_ok=True)
        out_path.write_text(json.dumps(result, indent=2, default=str), encoding="utf-8")
        print(f"결과 저장: {out_path}")

    return _print_report(result, args.min_accuracy, args.max_accuracy_drop)


if __name__ == "__main__":
    sys.exit(main())
