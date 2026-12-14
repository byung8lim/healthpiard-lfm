from hashlib import sha256
from io import BytesIO
from unittest.mock import MagicMock

import numpy as np
import pytest
from PIL import Image

from app.evaluation.inference_adapter import InferenceAdapter
from app.golden.manifest_reader import GoldenItem
from app.storage.adapter import LocalFileSystemAdapter


@pytest.mark.parametrize("model_type", ["keras", "tflite"])
def test_predictions_and_golden_scores(monkeypatch, tmp_path, model_type):
    model = MagicMock()
    if model_type == "keras":
        model.return_value = np.asarray([[0.2, 0.8]])
    else:
        model.get_input_details.return_value = [{
            "dtype": np.uint8, "quantization": (1 / 255, 0), "index": 0,
        }]
        model.get_output_details.return_value = [{
            "dtype": np.uint8, "quantization": (0.01, 0), "index": 1,
        }]
        model.get_tensor.return_value = np.asarray([[20, 80]], dtype=np.uint8)
    monkeypatch.setattr(InferenceAdapter, f"load_{model_type}", staticmethod(lambda path: model))
    spec = {"input_size": [4, 6], "color_space": "RGB", "normalization": "0_1"}
    metadata = {"class_version_ids": ["a", "b"], "preprocess_contract": spec}
    storage = LocalFileSystemAdapter(tmp_path)
    image = BytesIO()
    Image.new("RGB", (3, 5), (255, 0, 0)).save(image, "PNG")
    data = image.getvalue()
    storage.put("image", data)
    golden = [GoldenItem("image", sha256(data).hexdigest(), "b")]
    adapter = InferenceAdapter("model", model_type, metadata=metadata, storage=storage)
    assert adapter.predict(data) == pytest.approx({"a": 0.2, "b": 0.8})
    result = adapter.run_golden_evaluation(golden, spec)
    assert (result.top1, result.top3, result.support) == (1, 1, 1)
    adapter = InferenceAdapter(
        "model", model_type, metadata=metadata, storage=storage,
        config={"confidence_threshold": 0.9},
    )
    assert adapter.run_golden_evaluation(golden, spec).top1 == 0
    storage.put("image", b"wrong")
    with pytest.raises(ValueError, match="hash mismatch"):
        adapter.run_golden_evaluation(golden, spec)
