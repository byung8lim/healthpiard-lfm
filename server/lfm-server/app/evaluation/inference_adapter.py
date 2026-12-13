"""Keras 모델을 TFLite 로 변환하고 양쪽 추론 결과를 반환한다. Phase 3 §C1·C2, P1."""


class InferenceAdapter:
    def __init__(self, model_path: str):
        self._model_path = model_path

    def run(
        self,
        class_ids: list[str],
        samples: list[tuple[str, list]],
    ) -> tuple[bytes, list[str], list[list[float]], list[list[float]]]:
        """
        tflite_validation.infer_float32_models 를 호출하여
        (tflite_bytes, truth_labels, float32_logits, tflite_logits) 를 반환한다.
        """
        from .tflite_validation import infer_float32_models

        tflite_bytes, truth, float32_logits, tflite_logits = infer_float32_models(
            self._model_path, class_ids, samples
        )
        return tflite_bytes, truth, float32_logits, tflite_logits
