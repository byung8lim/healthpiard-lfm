# Phase 3 Cycle 6 — GoldenManifestReader · InferenceAdapter · Keras→TFLite 보완

> AGENTS.md v8.1 준거 | Phase 3 Cycle 6 | 담당: Codex | 검토: Claude

---

## 배경

Phase 3 Cycle 1~5 에서 C1·C2(TFLite 정확도 검증) 가 "더미 모델 미구현" 상태로 남아 있다.
세 가지 조각을 구현하면 C1·C2 단위 테스트 통과 → Gate 3 준비 완료가 된다.

---

## 작업 범위 (3 조각)

### 조각 1 — GoldenManifestReader

**위치**: `server/lfm-server/app/evaluation/golden_manifest.py` (신규)

**역할**: Golden Set 버전 ID를 받아 해당 버전에 등록된 (label, pixel_array) 샘플 목록을 반환한다.

**계약**:
```python
class GoldenManifestReader:
    def __init__(self, session):
        """sqlalchemy Session을 주입받는다."""
        ...

    def load(self, golden_version_id: str) -> list[tuple[str, list]]:
        """
        golden_version_id 에 속한 모든 golden_image 행을 조회하여
        [(label_str, pixel_list), ...] 형태로 반환한다.

        - label_str: class_version 테이블의 label 컬럼 값 (문자열)
        - pixel_list: 저장된 pixel_data JSON 컬럼 값 (float 리스트 또는 중첩 리스트)
        - 행이 없으면 빈 리스트 반환
        - golden_version_id 가 존재하지 않으면 ValueError 발생
        """
        ...
```

**DB 참조 테이블** (상세설계서 §6.3):
- `golden_set_version` (golden_version_id PK)
- `golden_image` (golden_version_id FK, class_version_id FK, pixel_data JSON)
- `class_version` (class_version_id PK, label VARCHAR)

---

### 조각 2 — InferenceAdapter

**위치**: `server/lfm-server/app/evaluation/inference_adapter.py` (신규)

**역할**: `model_path`(Keras .h5 또는 SavedModel 디렉터리)를 받아 Float32 추론 결과와 TFLite 추론 결과를 함께 반환한다. 내부적으로 `tflite_validation.infer_float32_models` 를 호출한다.

**계약**:
```python
class InferenceAdapter:
    def __init__(self, model_path: str):
        """모델 경로를 저장한다. TensorFlow는 run() 호출 시 임포트한다."""
        ...

    def run(
        self,
        class_ids: list[str],
        samples: list[tuple[str, list]],
    ) -> tuple[bytes, list[str], list[list[float]], list[list[float]]]:
        """
        tflite_validation.infer_float32_models 를 호출하여
        (tflite_bytes, truth_labels, float32_logits, tflite_logits) 를 반환한다.

        - class_ids: 모델이 출력하는 클래스 순서 (label 문자열 리스트)
        - samples: GoldenManifestReader.load() 가 반환한 (label, pixel_list)
        - tflite_bytes: 변환된 TFLite 바이너리 (C2 증적 저장용)
        """
        ...
```

---

### 조각 3 — Keras → TFLite Float32 단위 테스트

**위치**: `server/lfm-server/tests/test_tflite_pipeline.py` (신규)

**목적**: TensorFlow 가 없는 환경에서도 나머지 로직을 검증하고,  
TensorFlow 가 있는 환경에서는 더미 Keras 모델로 C1·C2 수치를 확인한다.

**필수 테스트 케이스**:

| TC-ID | 설명 | TF 필요 |
|---|---|---|
| TC-C1-01 | `compare_golden_logits` 에 완벽 예측 logits 를 넣으면 C1 통과 | 불필요 |
| TC-C1-02 | 클래스별 정확도가 0.79 이면 C1 실패 (ValueError) | 불필요 |
| TC-C2-01 | Float32 F1 과 TFLite F1 차이 ≤ 0.03 이면 C2 통과 | 불필요 |
| TC-C2-02 | 차이가 0.04 이면 C2 실패 (ValueError) | 불필요 |
| TC-TF-01 | 더미 Keras 모델 (3클래스, 5×5 입력) → TFLite 변환 성공 | 필요 (skip if absent) |
| TC-TF-02 | GoldenManifestReader + InferenceAdapter 연결 경로 (mock session) | 불필요 |

**더미 모델 fixture**:
```python
import pytest
try:
    import tensorflow as tf
    HAS_TF = True
except ImportError:
    HAS_TF = False

@pytest.fixture
def dummy_keras_model(tmp_path):
    if not HAS_TF:
        pytest.skip("TensorFlow not installed")
    model = tf.keras.Sequential([
        tf.keras.layers.Input(shape=(5, 5, 1)),
        tf.keras.layers.Flatten(),
        tf.keras.layers.Dense(3, activation="softmax"),
    ])
    path = str(tmp_path / "dummy_model.h5")
    model.save(path)
    return path, ["cat", "dog", "bird"]
```

---

## 완료 기준

| C-ID | 항목 | 검증 |
|---|---|---|
| C1 | GoldenManifestReader.load() 단위 테스트 통과 | pytest |
| C2 | InferenceAdapter.run() mock 경로 통과 | pytest |
| C3 | TC-C1-01~TC-C2-02 (TF 없어도) 모두 통과 | pytest |
| C4 | TC-TF-01 TF 있으면 통과, 없으면 skip | pytest |

---

## 작업 규칙

1. `server/lfm-server/app/evaluation/` 현행 코드를 먼저 읽고 중복 구현을 피한다.
   - `tflite_validation.py` — `infer_float32_models`, `compare_golden_logits` 이미 있음
   - `golden_runner.py` — `evaluate_golden` 이미 있음
2. `reference/` 수정 금지. 비밀정보·토큰 코드 포함 금지.
3. 타임아웃 전에 작업한 내용을 반드시 커밋한다.
   - 커밋 메시지: `feat(phase3-c6): GoldenManifestReader + InferenceAdapter + TFLite 단위 테스트`

---

## 완료 보고 형식

`docs/agents/phase3/cycle-06/01_완료보고.md` 에 작성:

```markdown
# Phase 3 Cycle 6 완료 보고
담당: Codex | 날짜: YYYY-MM-DD

## 구현 파일
| 파일 | 설명 |
|---|---|

## 테스트 실행 결과
- 전체: N개 / 통과: N개 / 실패: N개 / 건너뜀: N개

## C1~C2 충족 여부
| C-ID | 충족 | 비고 |
|---|---|---|

## Gate 3 준비 상태
```
