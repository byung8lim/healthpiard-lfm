# Phase 3 Cycle 2 변경 요약 (Codex 실행)

작성: Codex / 2026-11-29  
브랜치: `refactor/cycle-02`  
근거: Phase 2 Cycle 1 §3~§4, Cycle 2 보강 §9 쟁점-01~07, Phase 1 Cycle 1 §5, Phase 3 Cycle 1 §9 증분

## 1. DB 마이그레이션

추가 파일: `server/lfm-server/db/migration/V003__cycle2_domain.sql`

20개 도메인 테이블을 정의했다: `preprocess_contract`, `dataset_snapshot`, `dataset_snapshot_item`, `model_meta`, `golden_set_version`, `golden_set_item`, `golden_set_candidate`, `training_run`, `evaluation_run`, `confusion_matrix_entry`, `bleed_candidate`, `device_certification_matrix`, `model_release`, `release_meta`, `release_approval`, `field_feedback_tombstone`, `field_feedback_event`, `field_feedback_verification`, `label_change_impact_report`, `quarterly_report`.

Cycle 1 이관 FK 4개를 추가했다: isolation bulk manifest→training run, manifest→cycle, feedback audit→feedback event, isolation image→feedback event. MySQL 8.0+ DDL이며 관련 주석에 §/쟁점/P-ID를 표시했다.

`training_run.source_impact_report_id` FK는 참조 테이블 생성 뒤 `ALTER TABLE`로 추가하도록 순서를 맞췄다. MySQL 실제 인스턴스 적용 검증은 수행하지 않았다.

## 2. 신규 모듈 현황

| 모듈 | 파일 수 | 구현 요약·제한 |
|---|---:|---|
| snapshot | 4 | 유효 할당 시점 조회, 재현 분할, manifest 동결. split policy·멱등 요청 처리와 데이터베이스 통합 검증은 제한적이다. |
| golden | 4 | 후보 검토, 10장 하한, 작성자/승인자 분리, TEST 중복·라벨 근거 검사, 승인 이벤트·불변 버전. hold-out bootstrap은 `isolated` 증명 흐름이 설계상 후속 이관이라 미구현이며 명시적으로 거부한다. |
| training | 4 | phase plan·trigger reason·계보·ledger·config 전파 표본 기록. idempotency ledger 조회는 키에 연결되지만 DB 유니크 키와 동일 범위인지 추가 검증이 필요하다. |
| evaluation | 11 | 아래 7개 서브모듈. 기기 동의율은 행렬 schema상 판정 규칙이 미확정되어 현재 미측정 fail-closed다. |
| release | 4 | 후보·gate·승인·활성/이전 active deprecated·minimal applicability DTO. gate_flags coverage 해석과 예외 우선순위의 세부 검증은 후속 필요하다. |
| field_feedback | 4 | 이벤트·EXIF 제거 변환·맹검 allowlist·역할 검사·감사·tombstone. 객체 저장 어댑터가 없어 이미지 바이트 영속화는 미연결이며 기존 이미지 Pillow 설치도 별도 확인이 필요하다. |
| impact | 4 | 영향 보고서 생성·할당·5단계 순차 상태 전이. 릴리스/evaluation 영향 조인은 기본 골격이며 운영 알림 전달은 미연결이다. |

신규 모듈 합계 **35개 파일**. `app/config/defaults.py`에는 `CYCLE2_DOMAIN_KEYS` 9개를 추가했다. 운영 config registry publish/bootstrap 연결은 미구현이다.

## 3. Evaluation Engine 7 서브모듈

1. `golden_runner.py`: 전체 Top-1 및 클래스별 평가 집계.
2. `confusion_matrix.py`: 표본 집계 및 클래스별 precision/recall/F1.
3. `bleed_detector.py`: Phase 1 §5 수식 A `Fᵢ`, 2개 이상 pair 조건, 최소 support 보류. 자동 클래스 제외는 하지 않는다.
4. `device_runtime.py`: 길이 및 최대 절대 오차 비교.
5. `preprocess_contract.py`: canonical JSON 해시와 필수 항목 검증.
6. `quarterly_report.py`: 영향 변경 집계와 5개 필수 지표 구조. Lab–Field Delta, Bleed, 격리 재사용, 반복 궤적, 승인·차단 지표는 집계 연결 미완료로 `null + missingness` 처리한다.
7. `tflite_validation.py`: 입력 logits top-1 일치율로 제한한 Float32 동등성 점검. 모델 변환기 실행 자체는 미포함이다.

`orchestration.py`는 학습 성공 후 golden/TFLite/preprocess 평가를 만들고 golden 성공 후 bleed 평가를 생성하는 트리거와 release gate 골격을 둔다.

## 4. 테스트 및 정적 검사

실행 결과 (`server/lfm-server`):

- `python -m pytest -q`: **50 passed** (기존 24 유지 + 신규 26)
- `python -m compileall -q app`: 통과
- DB 마이그레이션 실행 및 API/스토리지 통합 테스트: 미실행

## 5. 쟁점 반영 체크

- 쟁점-01: training phase/trigger 필드, bleed 승인 기반 재학습 골격, 평가 트리거 반영.
- 쟁점-02: allowlist 맹검 DTO, quality_owner 제한, 감사, EXIF 제거본 참조·삭제 tombstone 반영; 실제 객체 보관 미연결.
- 쟁점-03: V002 bulk manifest와 신규 training/cycle FK 연결.
- 쟁점-04: Cycle 1 상태 머신·config binding 시각 및 전파 표본 연계.
- 쟁점-05: exception_scope JSON 및 minimal applicability 서비스 골격; 예외 정책 상세 검증 추가 필요.
- 쟁점-06: 수동 큐레이션·후보·엄격 publish 검사 반영. isolated bootstrap은 후속 이관으로 미구현.
- 쟁점-07: impact report 10필드, training 계보 필드, 상태 전이·새 release 후 기존 active deprecated 골격 반영.

## 6. Cycle 3 이후 이관

- feeder Flutter 및 Admin UI 재구성.
- 실제 REST/FastAPI Admin API와 `/applicability` HTTP endpoint.
- 객체 저장소 업로드/삭제 및 이미지 EXIF 변환 결과 저장 어댑터.
- Golden hold-out bootstrap의 isolated 증명 워크플로와 통계적 표본수 산정.
- 분기 리포트 나머지 5개 지표 집계 연결, device agreement의 표본·분모 정의.
- 운영 인증/capability 주체 연결, config registry 배포/bootstrapping.
- 실제 MySQL 8.0 migration 적용, FK 실행 검증 및 서비스 통합 테스트.
- 병합 전용 학습 알고리즘은 §9.9대로 Phase 3 운영 측정 후 결정.

## 7. C1~C9 자체 평가

| 기준 | 자체 평가 |
|---|---|
| C1 클래스별 TFLite 정확도 | 미충족/미검증. 실제 모델·Golden 실행 없음. |
| C2 변환 정확도 하락 ≤3% | 부분 골격. logits 비교 함수만 있고 변환·골든 운영 경로 미연결. |
| C3 Dynamic Config | 부분. 키 정의·training 바인딩 기록만 추가, 운영 publish/consumer 연결 미완료. |
| C4 Bleed 자동 탐지/제외 | 수식 후보 산출 구현, 승인·재학습 경로 일부. 자동 제외하지 않으며 end-to-end 평가 미실행. |
| C5 Isolation Storage | 기존 Cycle 1 기능 유지, cycle FK만 추가. 저장소 재사용 통합 미검증. |
| C6 간섭 시각화/API | 미충족. 행렬 집계 함수만 있고 Admin API/UI 없음. |
| C7 아키텍처 일치 | 부분. 서비스 골격과 중요 규칙을 반영했으나 보고서·bootstrap·storage·API 및 V003 MySQL 적용 검증 필요. |
| C8 코드·품질 | 테스트 50 passed 및 compileall 통과. MySQL 통합 미검증, Must 항목 0건 여부 미확정. |
| C9 사용자 승인 | 대기. |

**상태:** 요청된 종료 조건 전체는 아직 충족되지 않았다. MySQL 적용 검증, bootstrap·스토리지·보고서 집계 구현이 남았다. 푸시하지 않았다.

