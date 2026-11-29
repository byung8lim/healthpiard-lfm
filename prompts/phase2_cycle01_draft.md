# Codex 지시서 — Phase 2 Cycle 1 초안 작성 (아키텍처 설계)

너는 AGENTS.md의 "작성자(Author)" 역할로 Phase 2(아키텍처) Cycle 1(홀수)의 **초안 작성**을 수행한다. **파일을 직접 저장하라** (이번 실행은 `--sandbox workspace-write`).

## 반드시 준수할 최상위 전제 (Phase 0/1에서 확정, 쟁점 아님)

**전제 1 — 플랫폼 비전**: Healthpiard_LFM v4는 "사전학습(품질 확보) → 학습 → TFLite 릴리스 → 스마트폰 현장 테스트 → 피드백 → 사전학습 자동 회귀"의 지속적 품질 개선 플랫폼이다. 아키텍처의 모든 구성요소는 이 루프의 자동 실행에 봉사한다.

**전제 2 — P1 본질**: Lab→Field 격차(90%+ → <50%) 자체이지 양자화 손실이 아니다. 측정 4대 축이 아키텍처에 구조적으로 녹아있어야 한다:
- 불변 Golden Set 분리 보관
- feeder 현장 결과 수집 채널
- 전처리 계약(모델 메타 고정) Lab↔Field 일치
- 디바이스 런타임 재현 평가

## 입력 문서 (반드시 숙독)

1. `AGENTS.md` — §4.2 Phase 2 필수 포함 항목, §8 출처 명시 규칙
2. `docs/agents/phase0/현황분석.md` — v3 코드 전수 분석
3. `docs/agents/phase1-기능목표/cycle-01/03_재작성_codex.md` — Phase 1 최종본 (지표, Dynamic Config 스키마, 5단계 파이프라인 목표, Bleed 수식, 요구사항 추적)
4. `docs/agents/phase1-기능목표/cycle-01/04_취합_claude.md` — Phase 2에 이관된 7개 쟁점 (§4.1)
5. 필요 시 `reference/healthpiard-lfm.v3/` 하위 — v3 구현을 아키텍처 베이스라인 참조

## Phase 2에서 반드시 해결해야 할 Phase 1 이관 쟁점 (취합본 §4.1)

- Golden Set 최소 표본 수, 클래스 변경 이력 승인 권한 세부
- 디바이스 인증 매트릭스와 delegate 지원 목록
- 현장 이미지 보존·동의·삭제 법무 정책의 **기술적 저장 모델** (법무 자체는 Out of Scope, 다만 저장 구조는 정책을 수용해야 함)
- 격리 데이터 재사용의 **접근 통제 모델**
- Dynamic Config 저장소 격리 수준과 동시 수정 충돌 정책
- Release Gate "예외 승인" 조건(불일치 클래스 허용 조건)
- 분기 품질 리포트의 보고 스키마와 수용자 권한 세부

## 출력물 — AGENTS.md §4.2 다섯 필수 항목

파일로 저장: `docs/agents/phase2-아키텍처/cycle-01/01_초안_codex.md`

### `## 0. 서문`
- Phase 2 목적: Phase 1 기능목표를 실행 가능한 시스템으로 바꾸는 "어떻게"의 정의.
- 전제 2건 재확인.
- 본 문서가 다루는 범위(아키텍처 결정)와 다루지 않는 범위(코드·배포 프로토콜·보안 운영 세부).

### `## 1. System Component Diagram & Responsibilities`
- 컴포넌트 다이어그램 (ASCII 또는 Mermaid). 최소 다음 컴포넌트 포함:
  - **feeder** (Flutter): 수집 모드 + 테스트 모드
  - **ingest-api** (FastAPI): 단건/배치 수용, 전처리 계약 검증
  - **processing-worker** (Python): 중복/품질/노이즈 판정
  - **snapshot-service**: 불변 manifest 생성
  - **trainer** (Python, 서브프로세스): 2-phase 학습
  - **evaluation-engine**: Golden 평가, Confusion Matrix, Bleed 식별, 디바이스 재현
  - **release-builder**: TFLite 변환, 아티팩트 패키징, 라벨맵 호환 검사
  - **admin-api** (Spring Boot): 운영 API, Dynamic Config CRUD, 승인 이벤트
  - **admin-web** (Vite+React 재구성): 운영자 UI
  - **config-registry**: Dynamic Config 저장·버전 발행 (네임스페이스 원자 트랜잭션)
  - **approval-ledger**: 운영자 승인 이벤트 영속 저장
  - **field-feedback-store**: 현장 테스트 결과 별도 저장소 (스냅샷·학습용 평가와 분리)
  - **isolation-repository**: 격리 이미지 + 메타 (회귀 재사용용)
  - **object-storage** (파일시스템 OBJECT_ROOT): 이미지 바이너리
  - **relational-db** (MySQL): 메타·원장·설정·이벤트
- 컴포넌트별 **책임** 한 문단 + **상호작용 선** (어느 컴포넌트가 어떤 컴포넌트를 호출/구독하는가).
- **경계(trust boundary)** 명시: 운영자/서버/디바이스/외부(USDA).

### `## 2. Step-by-Step Data Pipeline 명세`
5단계(Loading → Processing → Snapshot → Train → Release) + 루프 폐곡선(Field Test → Feedback). 각 단계마다:
- **Inputs** (스키마 수준 — 구체 필드와 타입)
- **Outputs** (스키마 수준)
- **Storage Paths** (object-storage 경로 규약, DB 테이블 이름)
- **Admin APIs** (각 단계에서 운영자가 호출/열람할 엔드포인트: HTTP 메소드 + 경로 + 간략 입력·응답. 예: `POST /admin-api/snapshots` { class_ids, split_seed } → { snapshot_id, manifest_hash })
- **State Transitions** (단계 상태 전이표: FROM → TO, 트리거, 승인 필요 여부)
- **에러 처리 및 재시도**: 멱등 식별자, 재시도 상한, 실패 라우팅 목적지

### `## 3. Data Schema`
각 엔티티별로 **표**로 명세. 최소 다음 엔티티:
- `food_class`, `food_class_version` (클래스 추가/삭제/병합 이력)
- `image_object`, `image_quality`
- `class_assignment` (이미지→클래스 매핑, 이력)
- `isolation_image`, `isolation_access_control` (접근 통제 모델)
- `dataset_snapshot`, `dataset_snapshot_item`
- `golden_set_version`, `golden_set_item`
- `preprocess_contract`, `model_meta` (전처리 계약 고정)
- `training_run`, `confusion_matrix_entry` (A→B 오분류 쌍별 영속화)
- `bleed_candidate` (수식 A 적용 결과 + 운영자 판정)
- `model_release`, `release_meta`, `release_approval`
- `device_certification_matrix` (지원 기기/OS/delegate 조합)
- `field_feedback_event`, `field_feedback_verification` (self-label + 블라인드 2단계)
- `dynamic_config_entry`, `dynamic_config_version` (네임스페이스 트랜잭션)
- `approval_event` (모든 승인 유형의 공통 원장)
- `pipeline_run_ledger` (상태 전이 원장)
- `quarterly_report` (분기 품질 리포트)

각 엔티티 표의 컬럼: `Field` / `Type` / `Nullable` / `Index/Key` / `설명` / `연관 P-ID`.
PK/FK 관계 짧게 명시. ERD는 불필요하나 외래키 방향은 표에 명시.

### `## 4. Evaluation Engine`
**Phase 1의 측정 지표를 실행하는 서브시스템**. 다음을 명세:
- **Golden Set 평가 러너**: 모델 아티팩트 + Golden 버전 → 지표(Top-1, Top-3, 클래스별, 신뢰구간). 구현 모듈 경계, 호출 인터페이스.
- **Confusion Matrix 수집**: 평가 과정에서 모든 (정답, 예측) 쌍을 `confusion_matrix_entry`로 영속. 릴리스/스냅샷 단위 집계 뷰.
- **Bleed-Class 자동 탐지**: 수식 A(FP 전파율) 구현 (`τF`, `τpair` 설정 주입). 출력: `bleed_candidate` 목록 + 점수. 자동 제외 X.
- **디바이스 런타임 재현**: `device_certification_matrix` 기반 기기별 실행 결과 수집. feeder 테스트 모드에서 Golden 바이트 추론 결과를 서버와 대조.
- **전처리 계약 적합성 검사기**: 전처리 코드 ↔ `preprocess_contract` 비교. 허용오차·경계 벡터·불일치 시 릴리스 차단 플로우.
- **분기 품질 리포트 생성기**: `field_feedback_store` + `confusion_matrix_entry` + `pipeline_run_ledger` → `quarterly_report` 생성. 5종 필수 항목 명시.
- **TFLite 변환 검증** (P1 측정축): Float32 변환 후 Keras↔TFLite 비교(기존 로직 유지) + 디바이스 재현 보강. 양자화는 OOS.

### `## 5. Requirement Traceability Matrix`
표: `P-ID × 아키텍처 컴포넌트 (§1) × 스키마 엔티티 (§3) × Evaluation Engine 모듈 (§4)`. 각 P-ID가 어느 컴포넌트·테이블·모듈에서 구체화되는지 매핑.

### `## 6. 이관 쟁점 해결`
Phase 1 취합본 §4.1의 7개 이관 쟁점 각각에 대해:
- **쟁점 요약**
- **본 아키텍처의 해결 방식** (관련 §1·§3 요소 참조)
- **남은 세부** (Phase 3에서 결정될 코드 수준 사항만)

### `## 7. Out of Scope (Phase 2에서)`
- 코드 패키지 레이아웃·빌드 시스템·CI 설계 — Phase 3 리팩토링 범위.
- 운영 배포 프로토콜(쿠버네티스/도커 토폴로지)·용량 산정 — DevOps 설계 영역.
- 법무/동의 정책 **문구** — 저장 구조만 명세.
- 양자화 전환 — Phase 1에서 확정 제외.

### `## 8. 출처 (Citations)`
- Phase 0·1 산출물 §단위 인용.
- v3 코드 경로(`파일:줄번호`) 인용 — 아키텍처 결정이 "v3의 어떤 상태"를 교체/개선하는지 분명히.
- 공식 문서: FastAPI, Spring, scikit-learn, LiteRT, MySQL(필요 시 전환 정책 문서) 등.

## 작성 규칙 (AGENTS.md §7·§8)

- 한국어. 분량 4000~6500단어 권장 (Phase 1보다 크다).
- 결정 사항은 **"~한다"** 명세 어조. 과거 구조 비평은 근거로만 인용.
- 모든 임계값·네이밍·구조 선택에 출처 1건 이상 (공식 문서 URL 또는 코드 위치).
- 불확실 지점은 `[Phase 3에서 확정]` 또는 `[Cycle 2 쟁점]` 명시.
- `preprocess.*`가 model_meta_frozen인 Phase 1 결정을 반드시 반영 — 모델 아티팩트 안에 전처리 계약 해시를 함께 묶는 구조여야 함.
- v3의 `pipeline_policy` + `export.py` env + UI 하드코딩 3중 분산을 **config-registry 단일 소스**로 통합하는 마이그레이션 원칙을 §2 또는 §6에서 명시.

## 종료 조건

- AGENTS.md §4.2 다섯 필수 항목 모두 포함 + §6 이관 쟁점 해결 + §8 출처.
- 파일 저장 성공: `docs/agents/phase2-아키텍처/cycle-01/01_초안_codex.md`.
- 변경 로그 또는 변경 이력은 Phase 1과 달리 초안이므로 **불필요**.
