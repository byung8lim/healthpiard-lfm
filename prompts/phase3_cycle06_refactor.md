# Phase 3 / Cycle 6 — Codex 구현 지시서

> AGENTS.md의 모든 협업 규칙을 준수하여 작업합니다.  
> **브랜치**: `refactor/cycle-06` (main에서 분기)  
> **사이클**: 홀수 → Codex 구현, Claude 검토  
> **해결 P-ID**: P1 · P2 | **완료 기준**: C1 · C2 · C7

---

## 목적

Phase 3 Cycle 1~5에서 stub으로 남은 세 구성요소를 완전 구현한다.

| 구성요소 | 현재 상태 | 아키텍처 근거 |
|---|---|---|
| `GoldenManifestReader` | 미구현 | Phase 2 §4.1 |
| `InferenceAdapter` | 미구현 | Phase 2 §4.1 · §4.7 |
| Keras→TFLite Float32 변환 | 미구현 | Phase 2 §2.6 |

---

## 구현 범위 (5개 파일)

### 1. `server/lfm-server/app/evaluation/golden_manifest_reader.py` (신규)

DB에서 Golden 버전의 이미지를 로드해 `(numpy_array, label_index)` 이터레이터를 반환한다.

```python
"""Golden 버전 DB 조회 → 이미지 바이트 → (array, label) 이터레이터; Phase 2 §4.1, P1."""
from __future__ import annotations
import numpy as np
from sqlalchemy import text
from sqlalchemy.orm import Session

def iter_golden_samples(
    session: Session,
    golden_version_id: str,
    image_size: int,
    storage,           # storage 모듈의 read_bytes(path: str) -> bytes 인터페이스
    preprocess_fn=None # None이면 기본 resize+normalize 적용
) -> Iterable[tuple[np.ndarray, int]]:
    """golden_set_item → image_object → storage.read_bytes → array 이터레이터."""
    ...
```

**세부 요건**:
- SQL: `golden_set_item` JOIN `image_object` JOIN `class_assignment` JOIN `food_class_version`  
  → `image_path`(storage 경로), `sha256`, `label_index`(food_class_version.display_index 또는 순서) 조회
- `storage.read_bytes(image_path)` 호출 → bytes → PIL/numpy 변환 → `(image_size, image_size, 3)` float32 array
- `preprocess_fn`이 None이면 `resize → [0,1] normalize` 기본 적용
- 빈 버전이면 `ValueError` raise

### 2. `server/lfm-server/app/evaluation/inference_adapter.py` (신규)

Keras·TFLite 모델 로드 및 추론. v3 `export.py:21-38, 43-66` 로직을 클래스로 래핑.

```python
"""Keras·TFLite 모델 로드·추론 어댑터; Phase 2 §4.1·§4.7, P1."""
class InferenceAdapter:
    @staticmethod
    def load_keras(keras_path: str): ...          # tf.keras.models.load_model
    @staticmethod
    def load_tflite(tflite_path: str): ...        # tf.lite.Interpreter + allocate_tensors
    @staticmethod
    def infer_keras(model, array: np.ndarray) -> np.ndarray: ...
    @staticmethod
    def infer_tflite(interp, array: np.ndarray) -> np.ndarray: ...
    @staticmethod
    def validate_shapes(model, interp, image_size: int): ...  # shape/dtype 검증
```

**세부 요건**:
- v3 `export.py:31-38` shape/dtype 검증 블록을 `validate_shapes`로 이식
- `infer_keras`: `np.expand_dims(array, 0)` → `model(batch, training=False)` → `np.asarray`
- `infer_tflite`: `set_tensor` → `invoke()` → `get_tensor`
- tensorflow import 실패 시 `ImportError` with 명확한 메시지

### 3. `server/lfm-server/app/evaluation/tflite_export.py` (신규)

Keras → Float32 TFLite 변환. v3 `export.py:21-30` 블록 이식.

```python
"""Keras → Float32 TFLite 변환; Phase 2 §2.6, P1."""
def convert_keras_to_float32_tflite(keras_path: str, output_path: str) -> int:
    """변환 후 output_path에 저장, 파일 크기(bytes) 반환."""
    ...
```

**세부 요건**:
- `converter.target_spec.supported_types = [tf.float32]` (양자화 없음)
- 임시 `.tmp` 파일에 먼저 write 후 rename (원자적 교체)
- output_path 디렉토리 자동 생성(`mkdir -p`)
- 반환값: 저장된 파일 크기(int, bytes 단위)

### 4. `server/lfm-server/app/evaluation/tflite_validation.py` (기존 확장)

기존 `validate_float32_conversion` 유지 + 새 함수 추가.

```python
def validate_tflite_accuracy(
    session: Session,
    golden_version_id: str,
    tflite_path: str,
    config: dict,       # dynamic_config_version 조회값 우선, 없으면 환경변수 fallback
    storage,
    image_size: int
) -> dict:
    """DB Golden 버전 기준 TFLite top-1 정확도와 오차를 측정한다. Phase 2 §4.7."""
    ...
```

**반환 dict 구조** (v3 `export_and_compare` 반환값 호환):
```json
{
  "top1_accuracy": float,
  "agreement_rate": float,
  "max_abs_error": float,
  "accuracy_drop": float,
  "numeric_pass": bool,
  "accuracy_pass": bool,
  "per_class": {"<class_version_id>": {"total": int, "correct": int, "accuracy": float}},
  "disagreements": [...],
  "support": int
}
```

**config 키 (DB 우선, 없으면 환경변수 fallback)**:
| config 키 | 환경변수 fallback | 기본값 |
|---|---|---|
| `max_tflite_absolute_error` | `MAX_TFLITE_ABSOLUTE_ERROR` | `0.03` |
| `min_release_holdout_accuracy` | `MIN_RELEASE_HOLDOUT_ACCURACY` | `0.80` |
| `min_top1_agreement` | `MIN_TOP1_AGREEMENT` | `0.70` |

### 5. `server/lfm-server/app/evaluation/golden_runner.py` (기존 확장)

기존 `evaluate_golden` 유지 + 오케스트레이션 함수 추가.

```python
def run_golden_evaluation(
    session: Session,
    golden_version_id: str,
    tflite_path: str,
    config: dict,
    storage,
    image_size: int
) -> dict:
    """Golden 버전 샘플로 TFLite 정확도를 측정하고 완전한 결과 dict를 반환한다."""
    ...
```

---

## 테스트 요건

`server/lfm-server/tests/test_cycle06_golden_inference.py` 신규 작성.  
최소 **15개** 테스트 케이스. 아래 항목 반드시 포함:

| # | 테스트 항목 |
|---|---|
| T1 | iter_golden_samples — 정상 DB 행 → array shape (image_size, image_size, 3) float32 |
| T2 | iter_golden_samples — 빈 버전 → ValueError |
| T3 | iter_golden_samples — storage.read_bytes 호출 횟수 == golden_set_item 수 |
| T4 | InferenceAdapter.validate_shapes — 올바른 shape 통과 |
| T5 | InferenceAdapter.validate_shapes — 잘못된 shape → RuntimeError |
| T6 | InferenceAdapter.validate_shapes — float32 아닌 dtype → RuntimeError |
| T7 | convert_keras_to_float32_tflite — 출력 파일 존재 + 크기 > 0 (mock converter) |
| T8 | validate_float32_conversion — 기존 테스트 그대로 통과 |
| T9 | validate_tflite_accuracy — config DB 값 우선 적용 확인 |
| T10 | validate_tflite_accuracy — DB config 없을 때 환경변수 fallback 동작 |
| T11 | validate_tflite_accuracy — accuracy_pass=True 케이스 |
| T12 | validate_tflite_accuracy — accuracy_pass=False 케이스 (임계값 미달) |
| T13 | run_golden_evaluation — 정상 흐름 통합 테스트 (mock TFLite) |
| T14 | run_golden_evaluation — 빈 Golden → ValueError 전파 |
| T15 | disagreements 목록 — 불일치 최대 100건 상한 준수 |

---

## 완료 조건

- [ ] 5개 파일 구현 완료
- [ ] 기존 테스트 96개 모두 통과 유지
- [ ] 신규 테스트 15개 이상 통과
- [ ] `tflite_validation.py` 기존 `validate_float32_conversion` 시그니처 변경 없음
- [ ] tensorflow import 없이도 단위 테스트 가능 (mock 사용)

## 투명 보고 요건

구현 완료 후 아래 항목을 명시적으로 보고한다:
1. 각 파일별 구현 완료 여부
2. 테스트 통과 수
3. tensorflow 미설치 환경에서 단위 테스트 가능 여부
4. 미완료 항목 및 이관 사항 (있으면)
