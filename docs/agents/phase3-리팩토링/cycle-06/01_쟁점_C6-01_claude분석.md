# Phase 3 / Cycle 6 — 쟁점-C6-01 다각도 분석

> **담당**: Claude(Reviewer·Orchestrator) | **작성일**: 2026-12-10  
> **관련 P-ID**: P1 · P2 | **관련 완료 기준**: C1 · C2 · C7

---

## 1. 쟁점 정의

**"GoldenManifestReader · InferenceAdapter · Keras→TFLite Float32 변환 — 세 구성요소를 어느 범위로, 어떤 방식으로, 누가 담당하여 Cycle 6에서 구현하는가?"**

Phase 3 Cycle 5 종료 후 Phase 4 설계 사이클에서 Codex 검토(쟁점-P4-01)가 지적한 핵심 실행 누락:

| 누락 항목 | 현재 상태 | 아키텍처 근거 |
|---|---|---|
| `GoldenManifestReader` | 미구현 — golden_runner.py가 (label, prediction) 튜플만 받음 | Phase 2 §4.1 |
| `InferenceAdapter` | 미구현 — tflite_validation.py가 사전 추출 logits만 비교 | Phase 2 §4.1 · §4.7 |
| Keras→TFLite Float32 변환 | 미구현 — 변환·검증 로직 없음 | Phase 2 §2.6 |

**판정**: 사용자 "실행 누락" 확정 (2026-12-02) → §5.1 긴급 절차 미발동, Cycle 6 보완으로 처리

---

## 2. v3 기준선 조사

**참조**: `reference/healthpiard-lfm.v3/server/lfm-server/app/trainer/export.py:1-90`

v3가 이미 구현한 것:
- Keras 모델 로드 → Float32 TFLiteConverter 변환 → 임시 파일 write
- 입력 shape / dtype 검증
- Golden 샘플 순회 → Keras·TFLite 나란히 추론 → max_abs_error 측정
- per-class 정확도 집계, top-3 정확도, agreement_rate
- 환경변수 기반 품질 임계값(MIN_RELEASE_HOLDOUT_ACCURACY, MAX_TFLITE_ABSOLUTE_ERROR 등)
- 불일치 샘플 최대 100건 disagreement 로그

v4에서 **재사용 가능한 로직**:
- Float32 변환 + dtype/shape 검증 블록 (export.py:21-38)
- 추론 루프 + 오차 집계 (export.py:43-70)
- 환경변수 임계값 로드 패턴 (export.py:12-18)

v4에서 **보완해야 할 차이**:
- v3는 (numpy_array, label) 튜플을 직접 받음 → v4는 DB 기반 Golden 버전 ID로 이미지를 불러와야 함
- v3는 단일 함수 — v4는 아키텍처상 `GoldenManifestReader`(DB 조회·이미지 바이트 접근) + `InferenceAdapter`(모델 추론) 분리 필요
- v3는 config를 환경변수로 — v4는 `dynamic_config_version` DB 테이블 연동

---

## 3. 접근 방식 비교

### 접근 A — "완전 분리" (GoldenManifestReader + InferenceAdapter + ExportService 3계층)

```
GoldenManifestReader
  ├── golden_version_id → golden_set_item + image_object 조회
  ├── 이미지 바이트 → 전처리(resize/normalize) → numpy array
  └── (array, label) 이터레이터 반환

InferenceAdapter
  ├── load_keras(path) → tf.keras.Model
  ├── load_tflite(path) → tf.lite.Interpreter
  ├── infer_keras(model, array) → logits
  └── infer_tflite(interp, array) → logits

ExportService
  ├── convert_keras_to_float32_tflite(keras_path) → bytes
  ├── validate_conversion(reader, adapter, golden_version_id, config) → dict
  └── persist_artifact(bytes, snapshot_id, config_version_id) → artifact_id
```

**장점**: 계층별 단위 테스트 가능, 아키텍처 §4.1·§4.7 명세와 정확히 일치  
**단점**: 구현 범위가 넓어 Cycle 6 단일 사이클에서 완성 위험

### 접근 B — "v3 이식 + 최소 어댑터" (export.py 직접 이식, DB 어댑터만 추가)

```python
# golden_manifest_reader.py — DB에서 (array, label) 이터레이터 생성
def iter_golden_samples(session, golden_version_id, image_size, preprocess_fn) -> Iterable[tuple[np.ndarray, int]]:
    rows = session.execute(SQL_golden_items, {"id": golden_version_id}).mappings()
    for row in rows:
        raw = storage.read_bytes(row["image_path"])
        arr = preprocess_fn(raw, image_size)
        yield arr, int(row["label_index"])

# inference_adapter.py — v3 export.py 추론 블록 래핑
def run_float32_export_and_validate(keras_path, golden_version_id, session, config) -> dict:
    samples = list(iter_golden_samples(session, golden_version_id, ...))
    return export_and_compare(keras_path, temp_tflite_path, image_size=..., samples=samples, ...)
```

**장점**: v3 로직 그대로 재사용, 최소 신규 코드, Cycle 6 범위 현실적  
**단점**: 계층 혼재(export_and_compare가 변환+검증 모두 담당), 추후 리팩 필요

### 접근 C — "logits 중심 + 변환 분리" (현행 tflite_validation.py 확장)

현재 `tflite_validation.py`의 logits 비교 함수를 유지하고, **변환 전용 모듈**만 추가:

```python
# tflite_export.py — Keras → Float32 TFLite bytes 변환만 담당
def convert_keras_to_float32_tflite(keras_path: str) -> bytes: ...

# golden_runner.py 확장 — DB에서 logits 추출 후 기존 validate 호출
def run_golden_evaluation(session, golden_version_id, tflite_path, config) -> dict:
    logits_ref, logits_tfl, labels = _extract_logits(session, golden_version_id, tflite_path, ...)
    return evaluate_golden(list(zip(labels, [argmax(l) for l in logits_tfl])))
```

**장점**: 현행 코드 최소 변경, tflite_validation의 순수 함수 테스트 그대로 유지  
**단점**: Golden 샘플 로딩 경로(DB+storage) 여전히 미구현, 아키텍처 §4.7과 계층 불일치

---

## 4. 추천 접근 및 근거

**추천: 접근 B (v3 이식 + 최소 어댑터)** — 단, 파일 구조는 접근 A의 명칭을 사용

**근거**:
1. v3 `export.py:1-90`이 이미 검증된 Float32 변환·추론·집계 로직을 포함하므로 재작성 위험 최소화  
   → 출처: `reference/healthpiard-lfm.v3/server/lfm-server/app/trainer/export.py` (읽기 전용 참조 허용)
2. 이미지 로딩 경로(DB golden_set_item + storage 바이트 접근)만 신규 작성 — 나머지는 v3 로직 이식  
3. 파일 명칭은 `golden_manifest_reader.py`, `inference_adapter.py`로 아키텍처 §4.1 준수  
4. Cycle 6 단일 사이클 완성 가능 범위

**최종 구현 범위**:

| 파일 | 위치 | 역할 |
|---|---|---|
| `golden_manifest_reader.py` | `server/lfm-server/app/evaluation/` | DB golden_set_item + image_object 조회 → (array, label) 이터레이터 |
| `inference_adapter.py` | `server/lfm-server/app/evaluation/` | Keras·TFLite 모델 로드 + 추론 (v3 블록 이식) |
| `tflite_export.py` | `server/lfm-server/app/evaluation/` | Keras → Float32 TFLite 변환 + 임시 파일 write (v3 이식) |
| `tflite_validation.py` | 기존 | 기존 logits 비교 유지 + validate_tflite_accuracy 함수 추가 |
| `golden_runner.py` | 기존 | run_golden_evaluation 추가 — 위 3 모듈 조합 |

**이관 사항 없음** — Cycle 6 내 완결 목표

---

## 5. 사용자 판단 요청 (Q1~Q3)

| Q | 질문 | 추천 ① | 대안 ② |
|---|---|---|---|
| Q1 | 이미지 바이트 접근 경로: storage 모듈(이미 Cycle 2 구현) vs. 파일 시스템 직접 경로 | ① storage 모듈(`storage.read_bytes`) 경유 | ② 파일시스템 경로 직접 (storage 모듈 생략) |
| Q2 | 변환 품질 임계값 소스: DB `dynamic_config_version` vs. 환경변수 fallback | ① DB 조회 우선, 없으면 환경변수 fallback | ② 환경변수만 (DB 연동 Phase 4로 이관) |
| Q3 | Cycle 6 담당: Codex 구현 (홀수 사이클 규칙) vs. Claude 구현 (짝수 사이클이라 Claude 담당) | ① 홀수 사이클(Cycle 6) 규칙대로 Codex 구현 | ② Claude 직접 구현 (빠른 완성 우선) |

---

*출처: `reference/healthpiard-lfm.v3/server/lfm-server/app/trainer/export.py` — 확인일: 2026-12-10*  
*출처: Phase 2 `docs/agents/phase2-아키텍처/cycle-02/03_cycle2보강_claude.md` §4.1 · §4.7*  
*해결: P1 (Lab→Field 격차), P2 (런타임 품질 임계값)*
