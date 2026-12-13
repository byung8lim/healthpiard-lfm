# Phase 3 Cycle 6 — 보완 사이클 설계서

> 작성: Claude (오케스트레이터 겸 설계) · 2026-12-09
> 사이클 방식: 짝수식 (Claude 설계 → Codex 실행 → Claude 검토)
> 사용자 사전 승인: 담당 ① / 범위 ② / 일정 ② (2026-12-09 승인)
> 브랜치(예정): `refactor/cycle-06`

---

## 1. 개요

Phase 3 Cycle 1~5 종료 후 남은 설계 공백 3개를 메꾸는 보완 사이클이다. 설계 공백은 "설계 일관성 결함"이 아니라 "실행 누락"으로 판정됐으므로 Phase 2 아키텍처 재설계 없이 Phase 3 안에서 끝낸다(2026-12-02 사용자 판정, AGENTS.md §5.1 긴급 절차 발동 안 함).

### 1.1 대상 3조각

| 번호 | 조각 | 위치(예정) | Phase 2 근거 |
|---|---|---|---|
| ① | GoldenManifestReader | `server/lfm-server/app/golden/manifest_reader.py` | §4.1 |
| ② | InferenceAdapter | `server/lfm-server/app/evaluation/inference_adapter.py` | §4.1·§4.7 |
| ③ | Keras→TFLite(Float32) 변환 | `server/lfm-server/app/release/tflite_exporter.py` | §2.6 |

### 1.2 현재 코드의 공백

| 파일 | 현재 상태 | 공백 |
|---|---|---|
| `evaluation/golden_runner.py` | predictions(튜플 리스트) → 지표 계산 | **predictions를 만드는 전 단계(이미지 읽기·추론)가 없음** |
| `evaluation/tflite_validation.py` | reference_logits·tflite_logits 두 리스트 → 대조 | **logits를 만드는 추론 실행이 없음** |
| `release/service.py` | 릴리스 상태·승인 처리 | **실제 `.tflite` 파일 생성 코드가 없음** |

### 1.3 참조 코드

v3 참고 코드가 확인되어 있어 설계 복잡도는 낮다.
- [reference/healthpiard-lfm.v3/server/lfm-server/app/trainer/export.py:22-38](reference/healthpiard-lfm.v3/server/lfm-server/app/trainer/export.py#L22-L38) — TFLite Float32 변환 핵심 10줄
- [reference/healthpiard-lfm.v3/server/lfm-server/app/trainer/export.py:43-72](reference/healthpiard-lfm.v3/server/lfm-server/app/trainer/export.py#L43-L72) — 변환 후 자체 검증 루프
- [server/lfm-server/app/evaluation/tflite_validation.py:1-9](server/lfm-server/app/evaluation/tflite_validation.py#L1-L9) — 현 v4의 대조 함수(연결 대상)

### 1.4 해결 매핑 (완료 판단 기준 C1~C9 역참조)

| 기준 | 현 상태 | 본 사이클 기여 |
|---|---|---|
| C1 TFLite 클래스별 정확도 | 미검증 | 조각 ②·③ 완료로 실제 측정 경로 확보 |
| C2 양자화 정밀도 하락 | 미검증 | 조각 ③ 완료로 변환 자체 성립 |
| C7 파이프라인 일치성 | 부분 | Phase 2 §4.1·§4.7·§2.6 공백 해소 |
| C8 테스트 통과 | 96 통과 | +9~12 추가 예정 (조각당 3~4) |

C3·C5·C6은 본 사이클 범위 밖(Phase 4로 이관).

---

## 2. 조각 ① GoldenManifestReader

### 2.1 책임

Golden 평가 묶음(한 버전)의 매니페스트를 읽어서, 평가 실행에 바로 쓸 수 있는 **(이미지 바이트, 정답 라벨, 샘플 식별자)** 튜플 묶음을 만들어 돌려준다.

- 저장소 참조 해석: `storage_ref` → 파일 경로 또는 객체 저장소 키
- 바이트 읽기: 로컬 파일·객체 저장소 공용 추상
- 라벨 정합: 매니페스트의 `label` ↔ `class_version.id` 대조
- 결측 처리: 파일 없음·해시 불일치는 즉시 중단(소리없이 건너뛰지 않는다)

### 2.2 인터페이스

```
class GoldenManifestReader:
    def __init__(self, storage: StorageBackend, class_version_id: str): ...
    def load(self, golden_version_id: str) -> GoldenSamples: ...

@dataclass
class GoldenSample:
    sample_id: str          # 매니페스트 기준 고유 식별자
    image_bytes: bytes      # 디코딩 전 원본 바이트
    label_id: str           # 정답 클래스
    ordinal: int            # 매니페스트 순서(재현용)

@dataclass
class GoldenSamples:
    version_id: str
    class_version_id: str
    manifest_hash: str      # 매니페스트 해시(§2.6 해시 대조에 씀)
    samples: list[GoldenSample]
    def __len__(self) -> int: ...
    def __iter__(self): ...
```

### 2.3 데이터 흐름

```
golden_version_id
      │
      ▼
GoldenVersionRepository.get(version_id)   ← 매니페스트 메타
      │
      ▼
매니페스트 해시 대조  ─── 실패 ──▶ GoldenManifestIntegrityError
      │ 통과
      ▼
각 샘플에 대해:
    storage.read(sample.storage_ref) → bytes
    label 대조 → label_id
      │
      ▼
GoldenSamples 반환
```

### 2.4 구현 노트 (Codex에 전달)

- `StorageBackend`는 Cycle 3에서 추가된 `storage` 모듈을 재사용한다. 신규 추상 금지.
- `image_bytes`는 디코딩 전 바이트로 보관한다. 디코딩은 조각 ② InferenceAdapter가 수행한다(책임 분리).
- 매니페스트 해시 대조 실패는 `GoldenManifestIntegrityError`로 즉시 중단, 호출자가 사용자에게 사유를 띄울 수 있도록 메시지에 `version_id`·기대 해시·실측 해시를 모두 담는다.
- 스트리밍 반환은 쓰지 않는다 — Golden 묶음은 수백 장 규모라 메모리 1회 적재가 단순하다.
- 예외: 파일 없음 → `FileNotFoundError`(원본 투과), 라벨 불일치 → `GoldenLabelMismatchError`(sample_id 포함).

### 2.5 단위 테스트 케이스 (3건)

| 번호 | 시나리오 | 기대 결과 |
|---|---|---|
| T1 | 정상 매니페스트 10샘플 로드 | `len(samples)==10`, 순서 보존, 해시 일치 |
| T2 | 매니페스트 해시 조작 | `GoldenManifestIntegrityError` 발생 |
| T3 | 1샘플 파일 결측 | `FileNotFoundError` 발생, 다른 샘플은 반환 안 함(묶음 단위 원자성) |

---

## 3. 조각 ② InferenceAdapter

### 3.1 책임

서버 쪽에서 Keras 모델과 TFLite 모델을 **같은 호출 창구**로 돌려주고, 바이트 → 모델 입력 변환(전처리) 책임까지 포함한다. 이 창구를 통해서만 추론을 돌려야 Golden 평가와 TFLite 검증이 같은 입력 규칙을 쓴 것임이 보장된다(§4.1 전처리 계약 일치).

- 모델 로드: Keras(`.keras` 또는 `.h5`), TFLite(`.tflite`)
- 전처리: 바이트 → `float32[H, W, 3]`, `image_size` 축소, 정규화(0~1)
- 추론: 단일 샘플·배치 모두 지원 (내부 구현은 배치 통일)
- 출력 통일: `np.ndarray[n_samples, n_classes]` 로짓(softmax 전)

### 3.2 인터페이스

```
class InferenceAdapter(Protocol):
    @property
    def n_classes(self) -> int: ...
    @property
    def image_size(self) -> int: ...
    def predict_logits(self, samples: Iterable[GoldenSample]) -> np.ndarray: ...

def load_keras_adapter(keras_path: str, *, image_size: int) -> InferenceAdapter: ...
def load_tflite_adapter(tflite_path: str, *, image_size: int) -> InferenceAdapter: ...
```

반환은 라이브러리에 상관없이 **같은 모양의 `np.ndarray`**. 호출자는 Keras인지 TFLite인지 신경 쓰지 않는다.

### 3.3 데이터 흐름

```
GoldenSamples ──▶ InferenceAdapter.predict_logits
                        │
                        ├─ 바이트 디코딩 (Pillow)
                        ├─ 크기 조정 (image_size × image_size × 3)
                        ├─ float32 정규화 (0~1)
                        ├─ 배치 묶기
                        │
                        ├─ Keras 어댑터:  model(batch, training=False)
                        │
                        └─ TFLite 어댑터: interpreter.set_tensor(..) → invoke() → get_tensor(..)
                        │
                        ▼
                  logits: np.ndarray[n_samples, n_classes]
```

### 3.4 구현 노트

- `image_size`는 모델 입력 모양에서 자동 추출한다. `(None, H, W, 3)` 형상 가정, 불일치면 `InferenceInputShapeError`.
- TFLite 어댑터 로드 시 입력·출력 dtype이 float32인지 확인한다(v3 export.py:37~38 가드 재현). Int8 양자화 모델은 **Cycle 6 범위 밖**이라 즉시 거부한다.
- Pillow는 Cycle 3 storage 모듈에 이미 의존성이 있다. 신규 라이브러리 추가 없음.
- 추론 스레드: TFLite `num_threads=2`로 고정(v3 기본값, 재현성 우선).
- 어댑터는 **상태 없음**이어야 한다. 모델은 생성자에서 1회 로드, 이후 불변.

### 3.5 단위 테스트 케이스 (4건)

| 번호 | 시나리오 | 기대 결과 |
|---|---|---|
| T1 | Keras 어댑터 3샘플 추론 | `logits.shape == (3, n_classes)`, dtype float32 |
| T2 | TFLite 어댑터 같은 3샘플 | Keras와 top-1 일치율 ≥ 95% (동일 모델에서 변환했을 때) |
| T3 | Int8 양자화 TFLite 로드 시도 | `InferenceInputShapeError` 또는 전용 예외로 거부 |
| T4 | 모델 입력 형상과 image_size 불일치 | 즉시 예외, 추론 시도 안 함 |

---

## 4. 조각 ③ Keras→TFLite(Float32) 변환

### 4.1 책임

학습이 끝난 Keras 모델(`.keras`)을 받아서 **Float32 TFLite** 파일(`.tflite`)을 만들고, 그 자리에서 변환 성공을 자체 검증한 뒤 지정 경로에 저장한다.

- 변환: `tf.lite.TFLiteConverter.from_keras_model`
- 지원 타입 고정: `[tf.float32]` (양자화는 Phase 4 이후)
- 입출력 형상·dtype 가드
- 임시 파일(`.tmp`)에 먼저 쓰고 성공 후 최종 경로로 원자 교체

### 4.2 인터페이스

```
@dataclass
class TFLiteExportResult:
    output_path: str
    file_size_bytes: int
    input_shape: tuple[int, int, int]   # (H, W, 3)
    n_classes: int
    sha256: str

def export_keras_to_tflite(
    keras_path: str,
    output_path: str,
    *,
    image_size: int,
) -> TFLiteExportResult: ...
```

변환 후의 **품질 대조**(Keras vs TFLite logits 비교)는 본 함수가 아니라 호출자가 `InferenceAdapter`로 두 모델을 올려 비교한다. 책임 분리.

### 4.3 데이터 흐름

```
keras_path
    │
    ▼
tf.keras.models.load_model(compile=False)
    │
    ▼
TFLiteConverter.from_keras_model
    │  target_spec.supported_types = [tf.float32]
    ▼
converter.convert() → bytes
    │
    ▼
Path(output_path).parent.mkdir(exist_ok=True)
    │
    ▼
tmp = output_path + '.tmp'
tmp.write_bytes(data)
    │
    ▼
Interpreter(tmp, num_threads=2) 로 열어서:
    - 입력 형상 == (1, H, W, 3)?       → 아니면 삭제·예외
    - 입출력 dtype == float32?          → 아니면 삭제·예외
    │
    ▼
os.replace(tmp, output_path)          ← 원자 교체
    │
    ▼
sha256 계산 → TFLiteExportResult
```

### 4.4 구현 노트

- CPU만 사용: `os.environ.setdefault('CUDA_VISIBLE_DEVICES','-1')` 서버 재현성 확보.
- 변환 실패 시 `.tmp` 파일을 반드시 지운다(finally).
- `output_path` 디렉터리가 없으면 만든다. 이미 파일이 있으면 **엎어쓴다**(원자 교체이므로 중간 상태 노출 없음).
- v3 export.py에 있던 **품질 임계값 검사(min_accuracy, agreement_rate 등)는 본 함수에 넣지 않는다**. 그건 Gate 책임이며 Phase 3의 다른 모듈(`release/service.py`)이 이미 담당한다. 본 함수는 "변환이 수치적으로 깨지지 않았는가"까지만 본다.
- 환경 변수 참조 금지. 모든 설정은 명시 인자로 받는다(테스트성 확보).

### 4.5 단위 테스트 케이스 (3건)

| 번호 | 시나리오 | 기대 결과 |
|---|---|---|
| T1 | 소형 Keras 모델(2~3 클래스) 변환 | `.tflite` 파일 생성, 파일 크기 > 0, sha256 계산됨 |
| T2 | 변환 중 Interpreter 로드 실패 시뮬레이션 | `.tmp` 파일 삭제됨, 원 경로에 파일 안 생김 |
| T3 | 변환 후 sha256 재계산 결과가 반환값과 동일 | 일치 |

---

## 5. 상호 연결

세 조각이 끝나면 Golden 평가와 TFLite 변환 검증이 **한 줄로 이어진다**:

```
Golden 버전 ─▶ GoldenManifestReader ─▶ GoldenSamples
                                            │
                       ┌────────────────────┤
                       ▼                    ▼
              load_keras_adapter   load_tflite_adapter
                       │                    │
                       ▼                    ▼
                Keras logits        TFLite logits
                       │                    │
                       └──────┬─────────────┘
                              ▼
              evaluation/tflite_validation.validate_float32_conversion
                              │
                              ▼
                 agreement · accuracy_drop · passed
```

호출 엮기 코드는 Cycle 6 범위에 없다 — 조각 셋이 각각 서면 다음 사이클(Phase 4) 또는 API 라우트에서 엮으면 된다.

---

## 6. 일정 (3~5일 · 범위 ②)

| 일차 | 담당 | 산출 | 완료 조건 |
|---|---|---|---|
| Day 1 | Claude | 본 설계서 + Codex 지시서(`prompts/phase3_cycle06_refactor.md`) | 사용자 승인 |
| Day 2 | Codex | 조각 ① + 테스트 3건 | 테스트 통과 · Claude 검토 |
| Day 3 | Codex | 조각 ② + 테스트 4건 | 테스트 통과 · Claude 검토 |
| Day 4 | Codex | 조각 ③ + 테스트 3건 | 테스트 통과 · Claude 검토 |
| Day 5 | Claude | 완료 판단서 · main 병합 PR | 사용자 (가) 승인 |

총 신규 테스트: **최소 10건** (96 → 106+).

### 6.1 지연 대응

- Codex가 한 조각에서 2배 이상 늘어지면 해당 조각을 축소(테스트 1건으로)하고 나머지 진행. 사용자 승인 필요.
- Pillow·TensorFlow 환경 설치가 Windows에서 꼬이면 Day 2 끝에 즉시 보고(해결책: WSL 또는 Docker 컨테이너).

---

## 7. 완료 판단 기준 (Cycle 6 전용)

본 사이클이 끝났다고 선언하려면 아래가 모두 충족되어야 한다.

| 번호 | 기준 | 검증 방법 |
|---|---|---|
| D1 | 조각 ①·②·③ 각각 파일이 존재하고 임포트 가능 | `python -c "from app.golden.manifest_reader import GoldenManifestReader"` 등 |
| D2 | 조각별 단위 테스트 전원 통과 | `pytest server/lfm-server/tests/test_cycle06_*.py` |
| D3 | 전체 테스트 회귀 없음 | `pytest` 전수 통과, 종전 96건 유지 |
| D4 | 조각 ③로 **실제 `.tflite` 파일을 만들 수 있다** | 수동 스모크 테스트(소형 모델 1개) |
| D5 | 조각 ①+② 조합으로 Golden 평가가 돌아간다 | 수동 스모크 테스트(모의 모델 + 10샘플 매니페스트) |
| D6 | Claude 검토서가 D1~D5 모두 ✅로 끝남 | `docs/agents/phase3-리팩토링/cycle-06/04_완료판단_claude.md` |

D4·D5의 스모크 테스트는 자동화 테스트 밖이지만, 결과 로그를 완료 판단서에 붙인다.

---

## 8. 위험과 보류

| 항목 | 성격 | 대응 |
|---|---|---|
| TensorFlow 2.x 버전 불일치 | 환경 | Cycle 5의 Docker 이미지 재사용 확인 (Day 1 끝에 점검) |
| Pillow 바이트 디코딩 실패 | 입력 | 매니페스트에 허용 포맷 명시(JPEG·PNG), 그 외는 접수 단계에서 거부 — 본 사이클 밖 |
| Int8 양자화는? | 범위 | **Cycle 6 밖**. Phase 4 이후에서 별도 사이클로. 지금은 Float32만. |
| 품질 Gate(C1 임계값) 자동 평가는? | 범위 | **Cycle 6 밖**. 본 사이클은 "값을 측정할 수 있는 상태"까지만. 임계값 적용은 Phase 4. |

---

## 9. Codex 실행 지시서 뼈대 (다음 파일)

사용자 승인 후 `prompts/phase3_cycle06_refactor.md`에 아래 틀로 작성한다.

```
목표: 본 설계서 2·3·4절의 세 조각을 Day 2~4 순서로 구현한다.
제약: AGENTS.md 1절(50줄 보고), 8절(출처 명시), 각 조각 완료 시 pytest 녹색 필수.
참조: 본 설계서(01_설계서_claude.md), reference/healthpiard-lfm.v3/server/lfm-server/app/trainer/export.py
브랜치: refactor/cycle-06
커밋 단위: 조각별 1 커밋(테스트 포함) · 총 3 커밋 + 수정 커밋
```

---

## 10. 결정 요청 (사용자 Gate)

본 설계서에 대한 사용자 승인이 필요한 항목:

| 결정 | 선택지 | Claude 기본 추천 |
|---|---|---|
| G-1. 조각별 파일 위치 (§1.1 표) | 수용 / 변경 | 수용 |
| G-2. 단위 테스트 10건 범위 (각 조각 3~4건) | 수용 / 축소 / 확대 | 수용 |
| G-3. Float32만 범위 (Int8 양자화 제외) | 수용 / Int8 포함(일정 1주로 확대) | 수용 |
| G-4. 스모크 테스트 2건(D4·D5)을 완료 판단에 포함 | 수용 / 제외 | 수용 |

승인되면 다음 단계는 `prompts/phase3_cycle06_refactor.md` 작성 → Codex 실행 Day 2 시작.
