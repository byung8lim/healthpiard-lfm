# Codex 지시서 — Phase 3 Cycle 4 리팩토링 (품질 분류기·Golden Bootstrap·feeder)

**AGENTS.md §5 짝수 사이클**: Claude 리팩토링 담당, Codex 검토. **분량 큼** → Claude 설계·Codex 실행 패턴 재사용. `--sandbox workspace-write`.

## 사전 상태

- 브랜치: `refactor/cycle-04` (main 최신 — Cycle 3 완료 상태)
- 기존: **75 tests passed**, 37 테이블, 17 서비스 모듈, 17 REST API 엔드포인트

## Cycle 3 Codex가 명시한 이관 사항 (이번에 해결)

1. `dataset_snapshot.development_exposure_status` 스키마 부재 → Golden isolated bootstrap NotImplementedError
2. Cycle 1 defaults 상수 부재 → bootstrap에 빈 목록
3. Pipeline 품질 분류기 미구현 → 실제 blur/brightness/noise 측정 필요
4. feeder Flutter 코드 전무 → 수집·테스트 모드 앱 소비자 미연결
5. field_feedback 폐곡선 (피드백 → Loading 재진입) 미자동화

## 참조 문서

- `docs/agents/phase2-아키텍처/cycle-02/03_cycle2보강_claude.md` (쟁점-02·05·06 소비자 측 요구)
- `docs/agents/phase3-리팩토링/cycle-03/05_완료판단.md` (Cycle 4 이관 항목 명시)
- 기존 Python 코드: `server/lfm-server/app/*/`
- v3 feeder 참조: `reference/healthpiard-lfm.v3/feeder/lib/main.dart` (통신 패턴만)

## 작업 (순서대로)

### A. V004 마이그레이션 (`server/lfm-server/db/migration/V004__cycle4_additions.sql`)

```sql
-- V004: Phase 3 Cycle 4 additions (dataset_snapshot isolation flag + 기타 보강)

ALTER TABLE dataset_snapshot
  ADD COLUMN development_exposure_status ENUM('isolated', 'tested_only', 'exposed') NOT NULL DEFAULT 'exposed' AFTER class_map_hash;
-- 쟁점-06 §9.6: Golden isolated bootstrap 증명 필드.
-- 기본 'exposed' = 학습·튜닝에 사용됨 (대부분의 snapshot). 'isolated'는 명시적 split.

-- (선택) training_run.source_impact_report_id FK 추가 — 쟁점-07, V003에서 미완료
ALTER TABLE training_run
  ADD CONSTRAINT fk_tr_impact_report FOREIGN KEY (source_impact_report_id) REFERENCES label_change_impact_report(report_id);
```

**중요**: V001~V003는 수정 금지. V004만 ALTER.

### B. Cycle 1 Default Keys 상수 추가 (`server/lfm-server/app/config/defaults.py`)

```python
CYCLE1_DEFAULT_KEYS = [
    # Phase 1 P2 기본값
    {"namespace": "class", "key_name": "min_accuracy",      "type": "float", "default": 0.80, "range": [0.0, 1.0]},
    {"namespace": "class", "key_name": "min_image_count",   "type": "int",   "default": 30,   "range": [1, 1000000]},
    {"namespace": "release", "key_name": "min_class_count", "type": "int",   "default": 2,    "range": [1, 10000]},
    # Cycle 1에서 이미 정의된 데이터 레이어 운영 키 (누락 시 추가)
]
```

**`scripts/bootstrap_config.py`** 수정: `CYCLE1_DEFAULT_KEYS` 포함하도록.

### C. Golden Isolated Bootstrap 실 구현 (`server/lfm-server/app/golden/bootstrap.py`)

```python
def prepare_isolated_split(
    class_version_ids: list[str],
    holdout_ratio: float = 0.1,
    seed: int = 42,
    config_version_id: str,
    preprocess_contract_id: str,
    creator_id: str,
) -> str:
    """사전에 학습·튜닝 미노출된 Golden 후보용 snapshot을 분리 생성.

    §9.6 쟁점-06 반영. 결과 snapshot은 development_exposure_status='isolated'로 고정.

    1. 각 class_version_id에 대해 PASS 이미지 집합 조회
    2. 재현 가능한 seed로 holdout_ratio 만큼 샘플링
    3. dataset_snapshot 생성 (purpose='golden_candidate', development_exposure_status='isolated')
    4. dataset_snapshot_item에 split='test' (혼동 방지: Golden 전용이므로 모두 test)
    5. manifest_hash 산출 + state='frozen'
    """
```

**`app/golden/service.py`의 `bootstrap_from_hold_out_split` 수정**:
- 기존 NotImplementedError 제거
- 입력 snapshot의 `development_exposure_status` 조회
- `'isolated'`가 아니면 즉시 거부 (422 + 사유)
- `'isolated'`면 `golden_set_item`에 복사 → `golden_set_version{creation_mode='bootstrap_from_hold_out_split'}` 발행

**API 수정**: `app/api/routes/golden.py`의 bootstrap endpoint가 501이 아닌 **정상 201** 반환.

**테스트** (`tests/test_golden_bootstrap.py` 신규):
- `prepare_isolated_split` → snapshot 생성 확인
- isolated snapshot으로 bootstrap 성공
- exposed snapshot으로 bootstrap 거부 (422)

### D. Pipeline 품질 분류기 (`server/lfm-server/app/pipeline/quality_metrics.py`)

Pillow + numpy 사용. 기존 `ProcessingService.evaluate_quality` 보강:

```python
def measure_blur(image_bytes: bytes) -> float:
    """Laplacian variance. 낮을수록 블러."""

def measure_brightness(image_bytes: bytes) -> float:
    """평균 luminance (0~1)."""

def measure_noise(image_bytes: bytes) -> float:
    """고주파 성분 비율 (근사)."""

def classify_quality(
    image_bytes: bytes,
    policy: dict,  # config-registry에서 조회
) -> tuple[str, list[str]]:
    """반환: (decision, reason_codes).

    decision ∈ {'accepted','review','isolate','rejected'}
    예: blur<30이면 isolate, brightness<0.2 or >0.9이면 review.
    """
```

**policy는 config-registry 신규 키**:
- `pipeline.quality.min_blur_variance` (기본 50)
- `pipeline.quality.brightness_range` (기본 [0.15, 0.95])
- `pipeline.quality.max_noise` (기본 0.3)

**`app/pipeline/processing.py` 수정**: `evaluate_quality`가 실제 metric 산출 → image_quality 레코드 저장.

**테스트** (`tests/test_quality_metrics.py` 신규):
- 선명 이미지 vs. 블러 이미지 구분
- 어두운/밝은 이미지 분류
- classify_quality 결정 로직

### E. feeder Flutter 스캐폴드 (`feeder/`)

**최소 스캐폴드**. Flutter SDK 없이도 코드 파일로 기여. 빌드·실행은 외부 환경.

```
feeder/
├── pubspec.yaml           # 의존성: http, image_picker, shared_preferences, uuid, path_provider, crypto
├── README.md              # 빌드법·실행법
├── lib/
│   ├── main.dart          # 엔트리 + 탭 네비게이션 (수집 / 테스트 모드)
│   ├── api/
│   │   ├── client.dart    # HTTP 클라이언트 기본
│   │   ├── ingest.dart    # POST /api/v1/ingests/items (수집 모드)
│   │   └── applicability.dart  # GET /applicability + ETag (테스트 모드)
│   ├── storage/
│   │   └── installation_token.dart  # 설치별 랜덤 토큰 (쟁점-02 §9.2 참고-1)
│   ├── modes/
│   │   ├── collection_mode.dart     # 이미지 피킹·업로드
│   │   └── test_mode.dart           # 추론 결과 제출·self-label
│   └── config/
│       └── runtime_config.dart      # 서버 베이스 URL 등
└── test/
    └── widget_test.dart   # 최소 스모크 테스트
```

**핵심 요구**:
- `installation_token.dart`: 앱 설치 시 UUID 생성 → `shared_preferences`에 저장 (쟁점-02 **OS 전역 식별자 미수집**)
- `applicability.dart`: ETag 캐시 지원, 1시간 폴링 (쟁점-05, config 값)
- `test_mode.dart`: 추론 결과 제출 전 `/applicability` 체크, `applicable=false`면 "이 기기 사용 제한" 안내
- `collection_mode.dart`: 이미지 선택 → `/api/v1/ingests/items` 업로드

**Flutter 빌드 테스트는 생략** — 코드 파일 생성 + 간단한 widget_test만. 실제 앱 빌드는 Phase 3 후속.

### F. field_feedback 폐곡선 자동화 (`server/lfm-server/app/field_feedback/feedback_loop.py`)

```python
class FeedbackLoopService:
    """검증 완료된 field_feedback_event를 Loading 재진입 후보로 변환.

    §9.2 쟁점-02 + §4.6 분기 리포트 + 베이스 §2.7 피드백 폐곡선.
    """
    def eligible_events(self) -> list[FieldFeedbackEvent]:
        """검증 완료(verified_class 확정) + 운영자 승인된 이벤트 조회."""

    def convert_to_loading_candidate(
        self,
        event_id: str,
        target_class_version_id: str,
        approval_event_id: str,
    ) -> str:  # 신규 image_id 반환
        """이벤트 이미지 → image_object 복사 → class_assignment 생성.

        새 수집 후보로 Loading 단계 재진입.
        """
```

**API 라우트 추가** (`app/api/routes/field_feedback.py`에 신규 엔드포인트):
```
POST /admin-api/field-feedback/{event_id}/retraining-candidates
  { target_class_id, approval_event_id }
  → { candidate_image_id, assignment_id }
```

**테스트** (`tests/test_feedback_loop.py` 신규):
- eligible_events: 검증·승인된 것만 반환
- convert: 새 image_object + class_assignment 생성

### G. config-registry 신규 키 (B·D 통합)

`defaults.py`에 추가:
```python
PIPELINE_QUALITY_KEYS = [
    {"namespace": "pipeline", "key_name": "quality.min_blur_variance", "type": "int",   "default": 50,  "range": [1, 10000]},
    {"namespace": "pipeline", "key_name": "quality.brightness_range",  "type": "array", "default": [0.15, 0.95]},
    {"namespace": "pipeline", "key_name": "quality.max_noise",         "type": "float", "default": 0.3, "range": [0.0, 1.0]},
]
```

`bootstrap_config.py`에 `PIPELINE_QUALITY_KEYS` 포함.

### H. 테스트 통합

- 기존 75 tests 유지
- 신규: test_golden_bootstrap (3~5), test_quality_metrics (5~8), test_feedback_loop (3~5), test_v004_migration (2), feeder widget_test (1)
- **목표: 90+ passing**

## 범위 밖 (후속)

- Admin UI 재구성 (Cycle 5)
- 실제 OAuth·세션: Cycle 5
- MySQL Docker 통합 테스트 (별도 DevOps)
- 영양·외부 데이터(USDA) 통합 재검토 (Cycle 5+)

## 작성 규칙

- **한국어 주석·docstring**
- 기존 코드 스타일 일관성
- Pillow·numpy 의존성 추가 (pyproject.toml 업데이트)
- feeder pubspec.yaml 버전은 Flutter 3.x 기준
- 민감 정보 로그 금지
- `installation_token.dart`는 OS 식별자 사용 금지 (UUID v4만)

## 커밋 전략

여러 커밋 분리:

1. `feat(db): V004 — dataset_snapshot.development_exposure_status + training_run FK`
2. `feat(golden): isolated bootstrap workflow with hold-out snapshot (쟁점-06)`
3. `feat(pipeline): quality metrics (blur/brightness/noise) + config-driven policy`
4. `feat(feeder): Flutter scaffold with collection + test modes (쟁점-02·05 소비자)`
5. `feat(field_feedback): feedback loop automation (피드백 → Loading 재진입)`
6. `feat(config): Cycle 1 defaults + pipeline quality keys`
7. `test: Cycle 4 integration tests (~15 new)`

각 커밋 Co-Authored-By 포함. 푸시 하지 말 것.

## 산출 보고

완료 후: `docs/agents/phase3-리팩토링/cycle-04/01_변경요약_codex.md`

리포트:
1. 섹션별 완성 상태 (A~H)
2. 신규 파일 수·총 라인
3. 테스트 결과 (목표 90+)
4. 쟁점 반영 체크 (쟁점-02·05·06 소비자측 완료)
5. 후속 이관 (Cycle 5 Admin UI 등)
6. C1~C9 자체 평가

## 종료 조건

- A·B·C·D·E 섹션 완료 (F·G·H는 가능하면)
- 기존 75 tests 유지 + 신규 ~15 (목표 90+)
- 리포트 저장
- 푸시 없음

## 범위가 너무 크면

섹션별 쪼개서 보고하라. Flutter 스캐폴드(E)가 파일 수는 많지만 로직 단순. 품질 분류기(D)·Golden bootstrap(C)이 핵심이니 우선순위.
