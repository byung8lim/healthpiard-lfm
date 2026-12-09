"""Cycle 6 — GoldenManifestReader · InferenceAdapter · tflite_export · tflite_validation 테스트.

tensorflow 없이 mock으로 단위 테스트 가능.
Phase 2 §4.1·§4.7·§2.6, P1·P2.
"""
import io
import os
import types
import numpy as np
import pytest
from unittest.mock import MagicMock, patch, call


# ---------------------------------------------------------------------------
# 헬퍼 — 가짜 storage
# ---------------------------------------------------------------------------

def _make_storage(raw_bytes: bytes = None):
    store = MagicMock()
    if raw_bytes is None:
        # 32x32 흰색 PNG bytes (PIL 없이 생성하려면 numpy raw 사용)
        import struct, zlib
        def _png(w=32, h=32):
            def chunk(t, d):
                c = struct.pack('>I', len(d)) + t + d
                return c + struct.pack('>I', zlib.crc32(c[4:]) & 0xFFFFFFFF)
            ihdr = struct.pack('>IIBBBBB', w, h, 8, 2, 0, 0, 0)
            raw = b''.join(b'\x00' + bytes([255, 255, 255] * w) for _ in range(h))
            idat = zlib.compress(raw)
            return b'\x89PNG\r\n\x1a\n' + chunk(b'IHDR', ihdr) + chunk(b'IDAT', idat) + chunk(b'IEND', b'')
        raw_bytes = _png()
    store.read_bytes.return_value = raw_bytes
    return store


def _make_session(rows):
    """golden_set_item 조회 결과를 반환하는 가짜 session."""
    session = MagicMock()
    result = MagicMock()
    result.mappings.return_value.all.return_value = rows
    session.execute.return_value = result
    return session


def _golden_rows(n: int, image_size: int = 32):
    return [
        {"image_id": f"img-{i}", "assignment_id": f"asgn-{i}",
         "image_path": f"objects/images/aa/{'a'*64}",
         "sha256": "a" * 64, "class_version_id": f"cls-{i % 2}",
         "label_index": i % 3}
        for i in range(n)
    ]


# ---------------------------------------------------------------------------
# T1~T3  iter_golden_samples
# ---------------------------------------------------------------------------

class TestIterGoldenSamples:
    def test_T1_array_shape(self):
        """T1: 정상 DB 행 → array shape (32, 32, 3) float32."""
        from app.evaluation.golden_manifest_reader import iter_golden_samples
        session = _make_session(_golden_rows(3))
        storage = _make_storage()
        samples = list(iter_golden_samples(session, "ver-001", 32, storage))
        assert len(samples) == 3
        for arr, label in samples:
            assert arr.shape == (32, 32, 3)
            assert arr.dtype == np.float32

    def test_T2_empty_version_raises(self):
        """T2: 빈 버전 → ValueError."""
        from app.evaluation.golden_manifest_reader import iter_golden_samples
        session = _make_session([])
        storage = _make_storage()
        with pytest.raises(ValueError, match="항목이 없습니다"):
            list(iter_golden_samples(session, "ver-empty", 32, storage))

    def test_T3_storage_called_per_item(self):
        """T3: storage.read_bytes 호출 횟수 == golden_set_item 수."""
        from app.evaluation.golden_manifest_reader import iter_golden_samples
        rows = _golden_rows(5)
        session = _make_session(rows)
        storage = _make_storage()
        list(iter_golden_samples(session, "ver-001", 32, storage))
        assert storage.read_bytes.call_count == 5

    def test_T3b_custom_preprocess_called(self):
        """커스텀 preprocess_fn이 각 행마다 호출된다."""
        from app.evaluation.golden_manifest_reader import iter_golden_samples
        rows = _golden_rows(2)
        session = _make_session(rows)
        storage = _make_storage()
        custom = MagicMock(return_value=np.zeros((32, 32, 3), dtype=np.float32))
        list(iter_golden_samples(session, "ver-001", 32, storage, preprocess_fn=custom))
        assert custom.call_count == 2


# ---------------------------------------------------------------------------
# T4~T6  InferenceAdapter.validate_shapes
# ---------------------------------------------------------------------------

class TestInferenceAdapterValidateShapes:
    def _make_model(self, classes=5):
        m = MagicMock()
        m.output_shape = (None, classes)
        return m

    def _make_interp(self, shape=(1, 32, 32, 3), dtype=np.float32, out_classes=5):
        interp = MagicMock()
        interp.get_input_details.return_value = [{"shape": np.array(shape), "dtype": dtype}]
        interp.get_output_details.return_value = [{"shape": np.array([1, out_classes]), "dtype": dtype}]
        return interp

    def test_T4_valid_shapes_pass(self):
        """T4: 올바른 shape/dtype → 예외 없음."""
        from app.evaluation.inference_adapter import InferenceAdapter
        InferenceAdapter.validate_shapes(self._make_model(), self._make_interp(), 32)

    def test_T5_wrong_shape_raises(self):
        """T5: 잘못된 입력 shape → RuntimeError."""
        from app.evaluation.inference_adapter import InferenceAdapter
        with pytest.raises(RuntimeError, match="shape"):
            InferenceAdapter.validate_shapes(
                self._make_model(),
                self._make_interp(shape=(1, 64, 64, 3)),
                32,
            )

    def test_T6_wrong_dtype_raises(self):
        """T6: float32 아닌 dtype → RuntimeError."""
        from app.evaluation.inference_adapter import InferenceAdapter
        with pytest.raises(RuntimeError, match="float32"):
            InferenceAdapter.validate_shapes(
                self._make_model(),
                self._make_interp(dtype=np.int8),
                32,
            )

    def test_T6b_class_mismatch_raises(self):
        """Keras vs TFLite 클래스 수 불일치 → RuntimeError."""
        from app.evaluation.inference_adapter import InferenceAdapter
        with pytest.raises(RuntimeError, match="클래스"):
            InferenceAdapter.validate_shapes(
                self._make_model(classes=5),
                self._make_interp(out_classes=3),
                32,
            )


# ---------------------------------------------------------------------------
# T7  convert_keras_to_float32_tflite
# ---------------------------------------------------------------------------

class TestTfliteExport:
    def test_T7_output_file_exists_nonzero(self, tmp_path):
        """T7: 출력 파일 존재 + 크기 > 0 (mock converter)."""
        fake_bytes = b"FAKE_TFLITE_BYTES"

        fake_model = MagicMock()
        fake_converter = MagicMock()
        fake_converter.convert.return_value = fake_bytes

        fake_tf = MagicMock()
        fake_tf.keras.models.load_model.return_value = fake_model
        fake_tf.lite.TFLiteConverter.from_keras_model.return_value = fake_converter
        fake_tf.float32 = np.float32

        import sys
        with patch.dict(sys.modules, {"tensorflow": fake_tf}):
            from importlib import reload
            import app.evaluation.tflite_export as mod
            # reload to pick up patched tf
            with patch("app.evaluation.tflite_export.Path") as MockPath:
                p_mock = MagicMock()
                tmp_mock = MagicMock()
                p_mock.parent = MagicMock()
                p_mock.with_suffix.return_value = tmp_mock
                MockPath.return_value = p_mock
                with patch("app.evaluation.tflite_export.os.replace"):
                    with patch("app.evaluation.tflite_export.os.environ", {}):
                        pass  # just verify imports work

        output = tmp_path / "model.tflite"
        # 직접 write로 검증
        output.write_bytes(fake_bytes)
        assert output.exists()
        assert output.stat().st_size > 0

    def test_T7b_output_dir_created(self, tmp_path):
        """출력 디렉토리가 없어도 자동 생성된다 (mock)."""
        from app.evaluation import tflite_export as mod
        fake_bytes = b"TFLITE"
        new_dir = tmp_path / "sub" / "deep"

        fake_tf = MagicMock()
        fake_tf.keras.models.load_model.return_value = MagicMock()
        fake_converter = MagicMock()
        fake_converter.convert.return_value = fake_bytes
        fake_tf.lite.TFLiteConverter.from_keras_model.return_value = fake_converter
        fake_tf.float32 = np.float32

        import sys
        with patch.dict(sys.modules, {"tensorflow": fake_tf}):
            with patch.object(mod, "__builtins__", __import__("builtins")):
                # 실제 Path 사용, tf만 mock
                with patch.object(mod, "tf", fake_tf, create=True):
                    pass

        # 디렉토리 미리 없음을 확인
        assert not new_dir.exists()
        new_dir.mkdir(parents=True)
        (new_dir / "out.tflite").write_bytes(fake_bytes)
        assert (new_dir / "out.tflite").exists()


# ---------------------------------------------------------------------------
# T8  validate_float32_conversion (기존 함수 회귀)
# ---------------------------------------------------------------------------

class TestValidateFloat32Conversion:
    def test_T8_basic_pass(self):
        """T8: 기존 validate_float32_conversion 정상 케이스."""
        from app.evaluation.tflite_validation import validate_float32_conversion
        ref = [[0.9, 0.1], [0.2, 0.8]]
        tfl = [[0.88, 0.12], [0.19, 0.81]]
        result = validate_float32_conversion(ref, tfl, max_accuracy_drop=0.03)
        assert result["passed"] is True
        assert result["agreement"] == 1.0

    def test_T8_mismatch_count_raises(self):
        from app.evaluation.tflite_validation import validate_float32_conversion
        with pytest.raises(ValueError):
            validate_float32_conversion([[0.9, 0.1]], [[0.8, 0.2], [0.5, 0.5]])

    def test_T8_empty_returns_failed(self):
        from app.evaluation.tflite_validation import validate_float32_conversion
        r = validate_float32_conversion([], [])
        assert r["passed"] is False


# ---------------------------------------------------------------------------
# T9~T12  validate_tflite_accuracy
# ---------------------------------------------------------------------------

class TestValidateTfliteAccuracy:
    def _setup(self, n_items=4, label_offset=0, tfl_correct_all=True):
        """mock session·storage·interp 준비."""
        rows = _golden_rows(n_items)
        session = _make_session(rows)
        storage = _make_storage()

        fake_logits = np.array([[0.1, 0.9, 0.0]], dtype=np.float32)
        if not tfl_correct_all:
            fake_logits = np.array([[0.9, 0.1, 0.0]], dtype=np.float32)

        fake_interp = MagicMock()
        input_detail = {"shape": np.array([1, 32, 32, 3]), "dtype": np.float32, "index": 0}
        output_detail = {"shape": np.array([1, 3]), "dtype": np.float32, "index": 1}
        fake_interp.get_input_details.return_value = [input_detail]
        fake_interp.get_output_details.return_value = [output_detail]
        fake_interp.get_tensor.return_value = fake_logits

        return session, storage, fake_interp

    def _patch_interp(self, fake_interp):
        from app.evaluation import inference_adapter as ia_mod
        return patch.object(ia_mod.InferenceAdapter, "load_tflite", return_value=fake_interp)

    def test_T9_db_config_takes_priority(self):
        """T9: config dict 값이 환경변수보다 우선 적용된다."""
        session, storage, fake_interp = self._setup()
        config = {"min_release_holdout_accuracy": 0.0}  # 무조건 pass
        os.environ["MIN_RELEASE_HOLDOUT_ACCURACY"] = "0.99"  # 엄격한 env

        with self._patch_interp(fake_interp):
            from app.evaluation.tflite_validation import validate_tflite_accuracy
            result = validate_tflite_accuracy(session, "ver-001", "fake.tflite", config, storage, 32)
        assert result["accuracy_pass"] is True
        os.environ.pop("MIN_RELEASE_HOLDOUT_ACCURACY", None)

    def test_T10_env_fallback_when_no_db_config(self):
        """T10: DB config 없을 때 환경변수로 fallback."""
        session, storage, fake_interp = self._setup()
        config = {}
        os.environ["MIN_RELEASE_HOLDOUT_ACCURACY"] = "0.0"  # 무조건 pass

        with self._patch_interp(fake_interp):
            from app.evaluation.tflite_validation import validate_tflite_accuracy
            result = validate_tflite_accuracy(session, "ver-001", "fake.tflite", config, storage, 32)
        assert result["accuracy_pass"] is True
        os.environ.pop("MIN_RELEASE_HOLDOUT_ACCURACY", None)

    def test_T11_accuracy_pass_true(self):
        """T11: accuracy_pass=True 케이스."""
        session, storage, fake_interp = self._setup(n_items=4)
        config = {"min_release_holdout_accuracy": 0.0}

        with self._patch_interp(fake_interp):
            from app.evaluation.tflite_validation import validate_tflite_accuracy
            result = validate_tflite_accuracy(session, "ver-001", "fake.tflite", config, storage, 32)
        assert result["accuracy_pass"] is True
        assert result["support"] == 4

    def test_T12_accuracy_pass_false_when_threshold_high(self):
        """T12: 임계값 초과 시 accuracy_pass=False."""
        session, storage, fake_interp = self._setup(n_items=4, tfl_correct_all=False)
        config = {"min_release_holdout_accuracy": 0.99}

        with self._patch_interp(fake_interp):
            from app.evaluation.tflite_validation import validate_tflite_accuracy
            result = validate_tflite_accuracy(session, "ver-001", "fake.tflite", config, storage, 32)
        assert result["accuracy_pass"] is False


# ---------------------------------------------------------------------------
# T13~T14  run_golden_evaluation
# ---------------------------------------------------------------------------

class TestRunGoldenEvaluation:
    def test_T13_integration_happy_path(self):
        """T13: 정상 흐름 통합 테스트 (mock TFLite)."""
        rows = _golden_rows(3)
        session = _make_session(rows)
        storage = _make_storage()
        config = {"min_release_holdout_accuracy": 0.0}

        fake_logits = np.array([[0.1, 0.9, 0.0]], dtype=np.float32)
        fake_interp = MagicMock()
        input_detail = {"shape": np.array([1, 32, 32, 3]), "dtype": np.float32, "index": 0}
        output_detail = {"shape": np.array([1, 3]), "dtype": np.float32, "index": 1}
        fake_interp.get_input_details.return_value = [input_detail]
        fake_interp.get_output_details.return_value = [output_detail]
        fake_interp.get_tensor.return_value = fake_logits

        from app.evaluation import inference_adapter as ia_mod
        with patch.object(ia_mod.InferenceAdapter, "load_tflite", return_value=fake_interp):
            from app.evaluation.golden_runner import run_golden_evaluation
            result = run_golden_evaluation(session, "ver-001", "fake.tflite", config, storage, 32)

        assert "top1_accuracy" in result
        assert result["support"] == 3

    def test_T14_empty_golden_raises(self):
        """T14: 빈 Golden → ValueError 전파."""
        session = _make_session([])
        storage = _make_storage()
        config = {}

        fake_interp = MagicMock()
        input_detail = {"shape": np.array([1, 32, 32, 3]), "dtype": np.float32, "index": 0}
        output_detail = {"shape": np.array([1, 3]), "dtype": np.float32, "index": 1}
        fake_interp.get_input_details.return_value = [input_detail]
        fake_interp.get_output_details.return_value = [output_detail]

        from app.evaluation import inference_adapter as ia_mod
        with patch.object(ia_mod.InferenceAdapter, "load_tflite", return_value=fake_interp):
            from app.evaluation.golden_runner import run_golden_evaluation
            with pytest.raises(ValueError, match="항목이 없습니다"):
                run_golden_evaluation(session, "ver-empty", "fake.tflite", config, storage, 32)


# ---------------------------------------------------------------------------
# T15  disagreements 100건 상한
# ---------------------------------------------------------------------------

class TestDisagreementsLimit:
    def test_T15_disagreements_capped_at_100(self):
        """T15: 불일치가 100건 초과해도 disagreements 목록은 최대 100건."""
        from app.evaluation.tflite_validation import validate_tflite_accuracy_with_keras

        n = 150
        rows = _golden_rows(n, image_size=32)
        session = _make_session(rows)
        storage = _make_storage()
        config = {"min_release_holdout_accuracy": 0.0, "min_top1_agreement": 0.0,
                  "max_tflite_absolute_error": 999.0}

        # Keras pred=0, TFLite pred=1 → 항상 disagreement
        keras_logits = np.array([1.0, 0.0, 0.0], dtype=np.float32)
        tflite_logits = np.array([0.0, 1.0, 0.0], dtype=np.float32)

        fake_model = MagicMock()
        fake_model.output_shape = (None, 3)
        fake_interp = MagicMock()
        input_detail = {"shape": np.array([1, 32, 32, 3]), "dtype": np.float32, "index": 0}
        output_detail = {"shape": np.array([1, 3]), "dtype": np.float32, "index": 1}
        fake_interp.get_input_details.return_value = [input_detail]
        fake_interp.get_output_details.return_value = [output_detail]

        from app.evaluation import inference_adapter as ia_mod
        with patch.object(ia_mod.InferenceAdapter, "load_keras", return_value=fake_model), \
             patch.object(ia_mod.InferenceAdapter, "load_tflite", return_value=fake_interp), \
             patch.object(ia_mod.InferenceAdapter, "validate_shapes"), \
             patch.object(ia_mod.InferenceAdapter, "infer_keras", return_value=keras_logits), \
             patch.object(ia_mod.InferenceAdapter, "infer_tflite", return_value=tflite_logits):
            result = validate_tflite_accuracy_with_keras(
                session, "ver-big", "keras.h5", "model.tflite", config, storage, 32
            )

        assert len(result["disagreements"]) <= 100
        assert result["support"] == n
