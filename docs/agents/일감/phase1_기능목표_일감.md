# Phase 1 — 기능 목표 일감 리스트 (소급 도출)

> 작성자: Claude · 2026-12-02 · 출처: `docs/agents/phase1-기능목표/cycle-01/03_재작성_codex.md`
> 상태 표기: `열림` (아직 Phase 2/3 매핑 안 됨) / 사용자 검토 후 GitHub Issue로 전환
> 라벨 제안: `phase:1` + `p:1~p:8` + `kind:지표|설정|파이프라인|피드백|Bleed|승인|범위외`

## A. 지표 측정 체계 (20건)

| # | 일감 | P-ID | 비고 |
|---|---|---|---|
| A1 | Golden Set Top-1 정확도 측정 러너 | P1 | 클래스별·전체 모두 보고, 표본수·신뢰구간 병기 |
| A2 | Lab–Field Delta 측정 (현장 정답 확정 표본만) | P1 | 초기 목표 ≤10%p |
| A3 | 디바이스별 Agreement 측정 (서버↔기기 Top-1 일치) | P1 | 기종·OS·delegate 조합별 ≥95% 초기 목표 |
| A4 | 전처리 계약 일치율 검증 (리사이즈·색채널·정규화·EXIF) | P1 | 100%, 1건이라도 불일치 시 릴리스 차단 |
| A5 | 분기 품질 리포트 생성기 (5종 항목 + Gate) | P-공통 | 7일 이내 생성, INCOMPLETE 표식 |
| A6 | Dynamic Config CRUD 반영 지연 측정 | P2 | p95 ≤60초 목표 |
| A7 | 변경 감사 완전성 검증 (주체·전후값·사유·시각·버전) | P2 | 100% |
| A8 | Confusion Matrix 수집 완전성 | P3 | 릴리스 100%, 스냅샷 선택 |
| A9 | 클래스 쌍별 F1 계산 (0분모 처리 정책) | P3 | 표본수 병기 |
| A10 | Bleed-Class 식별 정밀도·재현율 (운영자 블라인드) | P4 | 첫 두 릴리스는 기준선, 이후 ≥0.80 |
| A11 | 릴리스 자동 제외 성공률 | P4 | 100%, 비승인 활성화 0건 |
| A12 | 반복 품질 수렴 속도 (반복수·골든 Δ) | P5 | 최대 3회 자동 반복 |
| A13 | 반복간 Golden Top-1 Δ 기록 | P5 | 매 반복 100% |
| A14 | 반복간 Bleed 후보 수 변화 | P5 | 매 반복 100% |
| A15 | 격리 안정화 반복 번호 | P5 | 2회 연속 동일 집합 안정화 |
| A16 | Isolation Repository 적재율 (해시·사유·라벨 이력) | P6 | 100%, 비승인 이동 0건 |
| A17 | 회귀 테스트 재활용률 | P6 | 분기 ≥50% 초기 목표 |
| A18 | 간섭 시각화 API 응답시간 (p95 ≤2초) | P7 | 표준 페이지 기준 |
| A19 | 드릴다운 가능 depth 검증 (4단계) | P7 | 클래스→상대→이미지→이벤트 |
| A20 | 5단계 상태 전이 성공률 (99%+) | P8 | 승인 경계 위반 0건 |

## B. Dynamic Configuration 스키마 (17건)

| # | 일감 (Config Key) | Scope | P-ID |
|---|---|---|---|
| B1 | `class.min_accuracy` (기본 0.80) | runtime | P2 |
| B2 | `release.min_class_count` (기본 2) | runtime | P2 |
| B3 | `class.min_image_count` (기본 30) | runtime | P2, P5 |
| B4 | `release.min_top1` (기본 0.80) | runtime | P2 |
| B5 | `release.min_top3` (기본 0.70) | runtime | P2 |
| B6 | `bleed.detection_threshold` (기본 0.20) | runtime | P4 |
| B7 | `bleed.auto_exclude_enabled` (기본 false) | admin_approval_required | P4 |
| B8 | `preprocess.resize` (모델별 명시) | model_meta_frozen | P1 |
| B9 | `preprocess.normalization` | model_meta_frozen | P1 |
| B10 | `preprocess.exif_orientation` (apply-before-resize) | model_meta_frozen | P1 |
| B11 | `preprocess.color_order` (RGB) | model_meta_frozen | P1 |
| B12 | `pretrain.loop.max_iterations` (기본 3) | runtime | P5 |
| B13 | `pretrain.loop.quality_target` (기본 0.80) | runtime | P5 |
| B14 | `isolation.auto_move_enabled` (기본 false) | admin_approval_required | P6 |
| B15 | `confusion_matrix.retention_days` (기본 365) | runtime | P3 |
| B16 | `golden_set.version` | admin_approval_required | P1 |
| B17 | `release.activation` (기본 false) | admin_approval_required | P1, P8 |

## C. 5단계 파이프라인 (5건)

| # | 일감 | P-ID |
|---|---|---|
| C1 | Loading 단계 (ImportBatch·FieldFeedbackBatch 수신, 출처·동의 메타) | P5, P8 |
| C2 | Processing 단계 (품질 신호·격리 후보 자동 표시) | P5, P6, P8 |
| C3 | Snapshot 단계 (manifest 해시·불변 생성, Golden 중복 차단) | P1, P8 |
| C4 | Train 단계 (학습·평가·Bleed 후보 산출·자동 반복) | P1, P3, P4, P5, P8 |
| C5 | Release 단계 (TFLite 변환·Gate 검증·활성화 승인) | P1, P2, P4, P8 |

## D. 현장 피드백 폐곡선 (4건)

| # | 일감 | P-ID |
|---|---|---|
| D1 | feeder 테스트 모드 (설치별 랜덤 토큰, 결과 회송) | P1 |
| D2 | 현장 결과 저장소 (학습 입력과 분리, 릴리스 ID 필수) | P1 |
| D3 | 운영자 검토 UI (오분류·간섭·낮은 신뢰도) | P1, P7 |
| D4 | 승인 후 Loading 재진입 (출처 연결 보존) | P1, P5 |

## E. Bleed-Class 수식 (4건)

| # | 일감 | P-ID |
|---|---|---|
| E1 | 수식 A 후보 산출 (`Fᵢ = Σₖ≠ᵢ Cₖᵢ / Σₖ≠ᵢΣⱼ Cₖⱼ`) | P4 |
| E2 | 최소 표본 요구 검증 (`supportᵢ ≥ 30`) | P4 |
| E3 | 운영자 승인 대기 큐 | P4 |
| E4 | 수식 A/B 병렬 비교 트리거 (분기 60% 룰) | P4 |

## F. 승인·감사 체계 (5건)

| # | 일감 | P-ID |
|---|---|---|
| F1 | 클래스 추가·삭제·병합 승인 | P-공통 |
| F2 | 격리 이동 승인 | P6 |
| F3 | 릴리스 활성화 승인 | P8 |
| F4 | Bleed 자동 제외 승인 | P4 |
| F5 | 감사 원장 (주체·전후값·사유·시각·버전) | P-공통 |

## Z. 범위 외 (Phase 1에서 명시 제외 — 참고용, 일감 등록 안 함)

- 양자화(PTQ/INT8) 전환 및 양자화 오차 개선
- Flutter feeder 네이티브 재작성
- Python 추론·학습 서버 또는 Spring Admin API 교체
- 데이터베이스 엔진 전면 교체
- Admin 화면 Vite+React 제거
- 영양 데이터 정확도 개선, 외부 식품 카탈로그 개편

## 소계

- A 지표 측정: **20건**
- B Dynamic Config: **17건**
- C 5단계 파이프라인: **5건**
- D 현장 피드백: **4건**
- E Bleed 수식: **4건**
- F 승인·감사: **5건**
- **합계: 55건** (Phase 2 세부 일감으로 더 쪼개질 것)
