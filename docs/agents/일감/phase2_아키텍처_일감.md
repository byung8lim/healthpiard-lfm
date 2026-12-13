# Phase 2 — 아키텍처 일감 리스트 (소급 도출)

> 작성자: Claude · 2026-12-02
> 출처: `docs/agents/phase2-아키텍처/cycle-01/03_재작성_codex.md` + `cycle-02/03_cycle2보강_claude.md`
> 라벨 제안: `phase:2` + `p:1~p:8` + `kind:모듈|스키마|평가엔진|release|쟁점반영|api`

## M. 컴포넌트·모듈 (14건)

| # | 일감 | 책임 | P-ID |
|---|---|---|---|
| M1 | feeder (Flutter) 수집·테스트 모드 | 업로드·현장 결과 회송, 설치 토큰, preprocess_contract 준수 | P1 |
| M2 | ingest-api (FastAPI) | 업로드·피드백·USDA·기기 재현 응답 수용, 멱등 처리 | P1, P5 |
| M3 | processing-worker (Python) | 중복·품질·노이즈 판정, 격리 후보 표시 | P5, P6 |
| M4 | snapshot-service | 불변 manifest 생성 + 해시 고정 | P1, P8 |
| M5 | trainer (Python 서브프로세스) | 2-phase 학습, cycle·iteration 기록 | P5 |
| M6 | evaluation-engine | Golden 평가·행렬·Bleed·계약·기기 재현 | P1, P3, P4 |
| M7 | release-builder | TFLite 변환·패키징·Gate 검사 | P1, P8 |
| M8 | admin-api (Spring Boot) | 운영자 인증 경계·명령 중계·승인 | 공통 |
| M9 | admin-web (Vite+React 재구성) | UI, v3 MutationObserver 폐기 | P7, P8 |
| M10 | config-registry | 네임스페이스 원자 발행·낙관적 잠금 | P2 |
| M11 | approval-ledger | 모든 승인 이벤트 추가 전용 보존 | 공통 |
| M12 | field-feedback-store | 현장 이벤트·검증·삭제 증적 분리 저장 | P1 |
| M13 | isolation-repository | 격리 이미지·접근 통제·재사용 승인 | P6 |
| M14 | object-storage + relational-db | 바이너리·메타 경로 분리 | 공통 |

## S. 스키마 엔티티 (36건)

### S.1 클래스·이미지·격리

| # | Entity | P-ID |
|---|---|---|
| S1 | food_class | P2, P3, P4 |
| S2 | food_class_version | P2, P8 |
| S3 | image_object | P1, P5, P6 |
| S4 | image_quality | P5, P6 |
| S5 | class_assignment | P2, P3, P6 |
| S6 | isolation_image | P6 |
| S7 | isolation_access_control | P6 |

### S.2 Snapshot·Golden·계약·모델

| # | Entity | P-ID |
|---|---|---|
| S8 | dataset_snapshot | P1, P5, P8 |
| S9 | dataset_snapshot_item | P1, P5 |
| S10 | golden_set_version | P1 |
| S11 | golden_set_item | P1 |
| S12 | preprocess_contract | P1 |
| S13 | model_meta | P1 |

### S.3 학습·평가·릴리스·기기

| # | Entity | P-ID |
|---|---|---|
| S14 | training_run | P5, P8 |
| S15 | auto_pretrain_cycle | P5 |
| S16 | evaluation_run (5 type: golden·device·preprocess_contract·bleed·tflite_consistency) | P1, P3, P4, P8 |
| S17 | config_version_propagation_sample | P2 |
| S18 | label_change_impact_report | P3, P4 |
| S19 | confusion_matrix_entry | P3, P4, P7 |
| S20 | bleed_candidate | P4 |
| S21 | device_certification_matrix | P1 |
| S22 | model_release | P1, P2, P4, P8 |
| S23 | release_meta | P1 |
| S24 | release_approval | P1, P4 |

### S.4 현장 피드백·설정·승인·원장·리포트

| # | Entity | P-ID |
|---|---|---|
| S25 | field_feedback_event | P1, P6 |
| S26 | field_feedback_tombstone | P1, P6 |
| S27 | field_feedback_verification | P1 |
| S28 | dynamic_config_entry | P2 |
| S29 | dynamic_config_version | P2 |
| S30 | approval_event | 공통 |
| S31 | pipeline_run_ledger | P8 |
| S32 | quarterly_report | 공통 |

### S.5 Cycle 2 쟁점 반영 신규

| # | Entity | 출처 쟁점 | P-ID |
|---|---|---|---|
| S33 | isolation_bulk_manifest | 쟁점-03 | P6 |
| S34 | isolation_rule | 쟁점-03 | P6 |
| S35 | isolation_rule_execution | 쟁점-03 | P6 |
| S36 | field_feedback_access_audit (append-only, 3일 보존) | 쟁점-02 | P1 |

## E. Evaluation Engine 서브모듈 (7건)

| # | 서브모듈 | 책임 |
|---|---|---|
| E1 | GoldenManifestReader | Golden 이미지 바이트·라벨 읽기 |
| E2 | PreprocessContractRunner | 전처리 계약 실행 |
| E3 | InferenceAdapter | 서버 Keras/TFLite 추론 인터페이스 통일 |
| E4 | MetricAggregator | 지표 계산 (Top-1, Top-3, 클래스별 P/R/F1) |
| E5 | EvaluationPersister | 평가 원장·행렬 영속화 |
| E6 | BleedDetector (수식 A) | Fᵢ 계산·후보 생성 |
| E7 | PreprocessContractChecker | 3층 검사 (빌드·경계 벡터·feeder 재현) |

## R. Release Builder 세부 (5건)

| # | 일감 | P-ID |
|---|---|---|
| R1 | Keras→TFLite Float32 변환 엔진 | P1 |
| R2 | 라벨맵·계약 해시 패키징 | P1 |
| R3 | Gate 검증 (클래스 커버리지·평가 완전성) | P1, P2 |
| R4 | 활성화 승인 집행 (원자 상태 전이) | P8 |
| R5 | 예외 승인 저장 (exception_scope·approval_event) | P2 |

## A. Admin API (14건)

| # | 엔드포인트 | 섹션 |
|---|---|---|
| A1 | POST /admin-api/ingests/batches | §2.2 |
| A2 | GET /admin-api/ingests/{job_id} | §2.2 |
| A3 | POST /admin-api/images/{image_id}/quality-recheck | §2.3 |
| A4 | GET /admin-api/images/{image_id}/quality | §2.3 |
| A5 | POST /admin-api/isolation/{isolation_id}/decisions | §2.3 |
| A6 | POST /admin-api/snapshots | §2.4 |
| A7 | POST /admin-api/golden-sets/versions | §2.4 |
| A8 | POST /admin-api/training-runs (list·get·cancel) | §2.5 |
| A9 | POST /admin-api/releases/build | §2.6 |
| A10 | GET /admin-api/releases/{id}/evaluation | §2.6 |
| A11 | POST /admin-api/releases/{id}/approvals | §2.6 |
| A12 | POST /admin-api/releases/{id}/activate | §2.6 |
| A13 | GET /admin-api/field-feedback (list) | §2.7 |
| A14 | POST /admin-api/field-feedback/{event_id}/blind-verifications | §2.7 |

## I. Ingest API — feeder용 (3건)

| # | 엔드포인트 | 섹션 |
|---|---|---|
| I1 | POST /api/v1/ingests/items | §2.2 |
| I2 | POST /api/v1/field-feedback/events | §2.2 |
| I3 | POST /api/v1/releases 재현 결과 응답 | §4.4 |

## G. Gate·검증 로직 (5건)

| # | 일감 | 섹션 |
|---|---|---|
| G1 | release_meta.gate_flags 집계 | §4.8 |
| G2 | evaluation_completeness_failed 검사 | §4.8 |
| G3 | device_agreement_below_threshold 검사 | §4.8 |
| G4 | preprocess_mismatch 검사 (3층) | §4.5 |
| G5 | goldenset.coverage_mismatch 검사 | §2.6 |

## Z. Cycle 2 쟁점 반영 신규 기능 (18건)

### 쟁점-01 Bleed 제외 후 모델 처리

| # | 일감 |
|---|---|
| Z1 | phase_plan='classifier_only_finetune' 플로우 (접근 C 기본) |
| Z2 | phase_plan='full_pretrain_then_integrate' 플로우 (접근 A fallback) |
| Z3 | 접근 B(라벨 숨김) 금지 체크 (예외 승인으로도 불가) |
| Z4 | pretrain.loop.bleed_exclusion_counter_mode config |

### 쟁점-02 맹검 검증 서버 집행

| # | 일감 |
|---|---|
| Z5 | GET /admin-api/field-feedback/{event_id}/for-verification (allowlist·EXIF 제거본) |
| Z6 | GET /admin-api/field-feedback/{event_id}/full-view (quality_owner만) |
| Z7 | 역할 2개: feedback_verifier, quality_owner |

### 쟁점-03 격리 일괄 승인 범위

| # | 일감 |
|---|---|
| Z8 | scope_hash 알고리즘 명세 (SHA-256 canonical JSON) |
| Z9 | POST /admin-api/isolation/bulk-approvals (hash·ids·manifest_ref 3모드) |
| Z10 | isolation_rule CRUD + 실행 API (6 endpoints) |

### 쟁점-04 자동 반복 상태

| # | 일감 |
|---|---|
| Z11 | auto_pretrain_cycle 5-state 머신 (active·paused·completed·failed·cancelled) + CHECK |
| Z12 | pipeline_run_ledger entity_type='auto_pretrain_cycle' 확장 |
| Z13 | POST /admin-api/cycles/{id}/pause·resume·abort + display_status 서버 계산 |
| Z14 | data_wait·approval_wait timeout config (기본 null 무제한) |

### 쟁점-05 예외 처리 스마트폰

| # | 일감 |
|---|---|
| Z15 | GET /api/v1/releases/{release_id}/applicability + ETag |
| Z16 | release_meta.exception_scope DB 구조 (서버 전용) |
| Z17 | feeder 폴링 1시간 + jitter + grace 24시간 |
| Z18 | block severity 자동 추론만 차단 (앱 다른 기능 유지) |

### 쟁점-06 Golden 콜드 스타트

(쟁점-01 승인 반영: "① Golden 콜드 스타트" — 수동 큐레이션 기본, isolated bootstrap 조건부)

### 쟁점-07 클래스 병합 후 release

(공통 상태 머신 · 알림 상세화 · resolved_state 추가)

## 소계

- M 모듈: **14건**
- S 스키마: **36건**
- E 평가 엔진: **7건**
- R Release: **5건**
- A Admin API: **14건**
- I Ingest API: **3건**
- G Gate: **5건**
- Z 쟁점 반영: **18건** (쟁점-06·07 상세 미포함)
- **합계: 약 102건**
