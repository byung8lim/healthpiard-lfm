"""Keras → Float32 TFLite 변환; Phase 2 §2.6, P1.

v3 reference/healthpiard-lfm.v3/server/lfm-server/app/trainer/export.py:21-30 블록 이식.
양자화 없이 Float32 타입으로만 변환한다.
"""
from __future__ import annotations
import os
from pathlib import Path


def convert_keras_to_float32_tflite(keras_path: str, output_path: str) -> int:
    """Keras 모델을 Float32 TFLite로 변환해 output_path에 저장하고 파일 크기를 반환한다.

    - 임시 .tmp 파일에 먼저 write 후 원자적 rename
    - output_path 상위 디렉토리 자동 생성
    - quantization 없음: converter.target_spec.supported_types = [tf.float32]
    """
    try:
        import tensorflow as tf
    except ImportError as e:
        raise ImportError("tensorflow가 필요합니다") from e

    os.environ.setdefault("CUDA_VISIBLE_DEVICES", "-1")

    model = tf.keras.models.load_model(keras_path, compile=False)
    converter = tf.lite.TFLiteConverter.from_keras_model(model)
    converter.target_spec.supported_types = [tf.float32]
    tflite_bytes = converter.convert()

    p = Path(output_path)
    p.parent.mkdir(parents=True, exist_ok=True)
    temp = p.with_suffix(".tmp")
    temp.write_bytes(tflite_bytes)
    os.replace(temp, p)

    source_metadata = Path(f"{keras_path}.json")
    if source_metadata.is_file():
        Path(f"{output_path}.json").write_bytes(source_metadata.read_bytes())
    return len(tflite_bytes)
