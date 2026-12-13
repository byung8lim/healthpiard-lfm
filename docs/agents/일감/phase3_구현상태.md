# Phase 3 — 구현 상태 매핑

> 작성자: Claude · 2026-12-02
> 출처: Cycle 1~5 각 `01_변경요약_codex.md` + `05_완료판단.md`
> 기호: ✅ 구현 완료 / 🟡 부분/스캐폴드 / ❌ 미구현
> 검증 상태 별도 표기: 🔵 MySQL·Docker·UI 빌드 실행 검증 미

## 1. Cycle별 요약

| Cycle | 담당 | 핵심 산출 | 테스트 | 미완 사유 명시 |
|---|---|---|---|---|
| 1 | Codex | 17 테이블 V001+V002, 7 서비스(config·approval·ledger·isolation·audit·cycle·db) | 24 passed | 도메인 테이블은 Cycle 2 이관 |
| 2 | Claude | V003 20 테이블, 평가 엔진 7 서브모듈 + 도메인 서비스 7개 | 50 passed | **"변환기 실행 자체는 미포함"** 등 9항목 명시 |
| 3 | Codex | Storage adapter, FastAPI 17엔드포인트, Pipeline 뼈대, Migration validation | 75 passed | Golden isolated bootstrap 501 명시 |
| 4 | Claude | V004 ALTER, Golden bootstrap 실구현, 품질 분류기, feeder 11파일 | 90 passed | Flutter 빌드·MySQL 미검증 |
| 5 | Codex | V005 운영자·세션, auth 6모듈, rate_limit·CORS, Admin UI 23파일, Docker | 96 passed | **Phase 3 완료 기준 미충족** 명시 |

## 2. Phase 1 일감 매핑 (55건)

### A. 지표 측정 체계 (20건)

| # | 일감 | 상태 | 반영 Cycle |
|---|---|---|---|
| A1 | Golden Set Top-1 러너 | 🟡 | Cycle 2 `golden_runner.py` — 코드 있음, 실데이터 없음 |
| A2 | Lab–Field Delta | ❌ | 분기 리포트 집계 쿼리 미구현 |
| A3 | 디바이스별 Agreement | 🟡 | Cycle 2 `device_runtime.py` — 분모 규칙 미확정 |
| A4 | 전처리 계약 일치율 | 🟡 | Cycle 2 `preprocess_contract.py` canonical 해시 |
| A5 | 분기 품질 리포트 생성기 | 🟡 | Cycle 2 `quarterly_report.py` 5항목 골격, 실 집계 쿼리 미 |
| A6 | Config 반영 지연 측정 | ✅ | Cycle 1 `config_version_propagation_sample` |
| A7 | 변경 감사 완전성 | ✅ | Cycle 1 `approval/` + `audit/` |
| A8 | Confusion Matrix 수집 완전성 | 🟡 | Cycle 2 `confusion_matrix.py` 집계 로직 |
| A9 | 클래스 쌍별 F1 | 🟡 | Cycle 2 `confusion_matrix.py` P/R/F1 |
| A10 | Bleed 식별 정밀도·재현율 | ❌ | 블라인드 검토 평가 미실행 |
| A11 | 릴리스 자동 제외 성공률 | ❌ | 실 release 자동 제외 end-to-end 미 |
| A12 | 반복 품질 수렴 속도 | 🟡 | Cycle 1 `auto_pretrain_cycle` 상태 머신, 수렴 측정 미 |
| A13 | 반복간 Golden Top-1 Δ | ❌ | 반복 실 측정 없음 |
| A14 | 반복간 Bleed 후보 수 Δ | ❌ | 반복 실 측정 없음 |
| A15 | 격리 안정화 반복 번호 | 🟡 | `isolation_set_hash` 지표 설계 |
| A16 | Isolation 적재율 | ✅ | Cycle 1 `isolation/` |
| A17 | 회귀 재사용률 | 🟡 | 설계 완료, 사용 측정 없음 |
| A18 | 간섭 시각화 API p95 ≤2초 | 🟡 | Cycle 3 API 등록, 부하 측정 없음 |
| A19 | 드릴다운 4단계 | 🟡 | API 있음, 검증 없음 |
| A20 | 5단계 상태 전이 성공률 | 🟡 | Cycle 3 Pipeline 뼈대 |

### B. Dynamic Config 17건 → ✅ 전부 등록 (Cycle 1 defaults + Cycle 2 도메인 + Cycle 3·4 추가)

### C. 5단계 파이프라인 5건
| C1 Loading | 🟡 Cycle 3 Loading orchestrator |
| C2 Processing | 🟡 Cycle 3·4 품질 분류기 |
| C3 Snapshot | ✅ Cycle 2 `snapshot/service.py` |
| C4 Train | 🟡 Cycle 2 `training/service.py` — 실제 학습 엔진 미 |
| C5 Release | 🟡 Cycle 2 `release/service.py` — **TFLite 변환 엔진 미** |

### D. 현장 피드백 4건 → ✅ 전부 (Cycle 2·4 field_feedback + feeder)

### E. Bleed 수식 4건 → ✅ 전부 (Cycle 2 `bleed_detector.py`)

### F. 승인·감사 5건 → ✅ 전부 (Cycle 1 `approval/`)

## 3. Phase 2 일감 매핑 (102건)

### M. 모듈 14건 → 전부 ✅ (뼈대 또는 완료, 🔵 통합 검증 미)

### S. 스키마 36건 → **✅ 전부** (V001~V005)

### E. Evaluation Engine 7 서브모듈
| # | 서브모듈 | 상태 |
|---|---|---|
| E1 | **GoldenManifestReader** (바이트·라벨 읽기) | **❌ 미구현 — Cycle 2 Codex 명시 미완** |
| E2 | PreprocessContractRunner | 🟡 canonical JSON 해시만 |
| E3 | **InferenceAdapter** (Keras/TFLite 통일) | **❌ 미구현 — 비교 함수만 있고 실 추론 어댑터 없음** |
| E4 | MetricAggregator | 🟡 Top-1·클래스별 집계 로직 |
| E5 | EvaluationPersister | ✅ `evaluation_run` 원장 |
| E6 | BleedDetector | ✅ 수식 A 완전 구현 |
| E7 | PreprocessContractChecker | 🟡 1층만 (canonical 해시), 2·3층 미 |

### R. Release Builder 5건
| # | 일감 | 상태 |
|---|---|---|
| R1 | **Keras→TFLite Float32 변환 엔진** | **❌ 미구현 — pyproject에 TensorFlow·TFLite 없음** |
| R2 | 라벨맵·계약 해시 패키징 | ✅ `release/service.py` 메타 저장 |
| R3 | Gate 검증 | 🟡 `release_meta.gate_flags` 설계, 자동 Gate 미 |
| R4 | 활성화 승인 집행 | ✅ `release_approval` |
| R5 | 예외 승인 저장 | ✅ `release_meta.exception_scope` |

### A. Admin API 14건 + I. Ingest API 3건 → ✅ 17건 전부 (Cycle 3 FastAPI)

### G. Gate·검증 5건
| G1 gate_flags 집계 | 🟡 설계만 |
| G2 evaluation_completeness | 🟡 설계만 |
| G3 device_agreement_below | ❌ 분모 규칙 미 |
| G4 preprocess_mismatch 3층 | 🟡 1층만 |
| G5 goldenset.coverage_mismatch | 🟡 설계만 |

### Z. Cycle 2 쟁점 반영 18건 → ✅ 전부 (각 쟁점별 서비스+API+스키마 완비)

## 4. Phase 3 미완분 종합 (Cycle 6 보완 대상)

### 🔴 우선순위 높음 (Phase 2 설계 조각 미구현)

1. **R1. Keras→TFLite Float32 변환 엔진** — `release-builder`에 실제 변환기 추가
2. **E1. GoldenManifestReader** — Golden 이미지 바이트·라벨 읽기 실행 경로
3. **E3. InferenceAdapter** — 서버 Keras/TFLite 추론 인터페이스 통일
4. **TensorFlow·TFLite 의존성 추가** (`pyproject.toml`)

### 🟡 우선순위 중간 (검증·통합)

5. MySQL 통합 검증 (V001~V005 실 적용)
6. Capability 전면 적용 (라우트별 `require_capability`)
7. UI 빌드·Vitest 실행
8. Docker compose 실행 검증
9. 테스트 110+ 달성 (현재 96)

### 🟢 우선순위 낮음 (실데이터·운영)

10. Lab–Field Delta 실측 (현장 피드백 수집 후)
11. 반복간 Golden Δ·Bleed 후보 Δ (반복 실행 후)
12. 분기 리포트 집계 쿼리
13. Device agreement 분모 규칙 확정

## 5. Cycle 6 권장 범위 (R1·E1·E3 + 의존성)

| 일감 | 선행 | 예상 |
|---|---|---|
| TensorFlow·TFLite 의존성 추가 | — | 1h |
| R1 Keras→TFLite 변환 엔진 | 의존성 | 1일 |
| E1 GoldenManifestReader | storage adapter (Cycle 3 완료) | 반나절 |
| E3 InferenceAdapter | R1 + 의존성 | 반나절 |
| 통합 테스트 (FP32 vs TFLite 비교) | R1·E1·E3 | 반나절 |
| 합계 | — | 약 3~4일 |

## 6. 소계

- Phase 1 일감 55건 — 완료 25건 / 부분 20건 / 미구현 10건
- Phase 2 일감 102건 — 완료 76건 / 부분 20건 / 미구현 6건
- **종합 미완분: 16건** (주로 TFLite 변환·Golden 바이트·검증 통합)
