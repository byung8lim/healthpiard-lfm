# 상세설계서 독립 검토서

검토자 Codex · 작성자 Claude · 2026-12-13

**판정 FAIL · [필수] 결함 12건.** 상세설계서 655줄을 읽고 F-ID 32개, TC-ID 16개, API 계약, V001~V005 마이그레이션을 대조했습니다. 검토 결과는 아래에 기록했습니다. 작업공간이 읽기 전용이어서 [02_검토_codex_detail.md](/C:/dev/workspace/healthpiard-lfm.v4/docs/agents/phase1-기능목표/cycle-01/02_검토_codex_detail.md)는 0바이트 상태입니다. 파일 반영에는 쓰기 가능한 작업공간이 필요합니다.

## F-ID 완전성 검사

✓는 항목 기재, △는 일부 기재, —는 누락입니다. P-ID 열의 ✓는 목록 또는 상세 명세에서 연결을 확인했다는 뜻입니다. 최종 판정에는 설계 가이드 §3.2의 호출 조건, 정합성, Given/When/Then 수용 기준도 반영했습니다. [상세설계서](/C:/dev/workspace/healthpiard-lfm.v4/docs/design/detail/상세설계서.md:40) · [설계 가이드](/C:/dev/workspace/healthpiard-lfm.v4/ARCHITECTURE_DESIGN_GUIDE.md:92)

| F-ID | 입력 | 처리 | 출력 | 예외 | P-ID | 판정 |
|---|---|---|---|---|---|---|
| F-PIPE-001 | ✓ | ✓ | ✓ | ✓ | ✓ | FAIL |
| F-PIPE-002 | ✓ | ✓ | ✓ | ✓ | ✓ | FAIL |
| F-PIPE-003 | ✓ | ✓ | ✓ | — | ✓ | FAIL |
| F-TRAIN-001 | △ | ✓ | ✓ | △ | ✓ | FAIL |
| F-TRAIN-002 | — | — | — | — | ✓ | FAIL |
| F-TRAIN-003 | — | — | — | — | ✓ | FAIL |
| F-EVAL-001 | — | — | — | — | ✓ | FAIL |
| F-EVAL-002 | — | — | — | — | ✓ | FAIL |
| F-EVAL-003 | △ | ✓ | ✓ | — | ✓ | FAIL |
| F-EVAL-004 | — | ✓ | — | △ | ✓ | FAIL |
| F-EVAL-005 | — | — | — | — | ✓ | FAIL |
| F-EVAL-006 | — | — | — | — | ✓ | FAIL |
| F-REL-001 | ✓ | ✓ | ✓ | — | ✓ | FAIL |
| F-REL-002 | △ | △ | ✓ | — | ✓ | FAIL |
| F-REL-003 | — | — | — | — | ✓ | FAIL |
| F-REL-004 | — | — | — | — | ✓ | FAIL |
| F-REL-005 | △ | ✓ | ✓ | — | ✓ | FAIL |
| F-CFG-001 | — | ✓ | — | — | ✓ | FAIL |
| F-CFG-002 | — | — | — | — | ✓ | FAIL |
| F-ISO-001 | △ | △ | — | — | ✓ | FAIL |
| F-ISO-002 | — | — | — | — | ✓ | FAIL |
| F-ISO-003 | — | — | — | — | ✓ | FAIL |
| F-CYC-001 | △ | ✓ | — | △ | ✓ | FAIL |
| F-CYC-002 | △ | ✓ | — | △ | ✓ | FAIL |
| F-CYC-003 | △ | ✓ | — | △ | ✓ | FAIL |
| F-FEED-001 | — | — | — | — | ✓ | FAIL |
| F-FEED-002 | — | — | — | — | ✓ | FAIL |
| F-IMP-001 | — | — | — | — | ✓ | FAIL |
| F-GOLD-001 | — | — | — | — | ✓ | FAIL |
| F-GOLD-002 | — | — | — | — | ✓ | FAIL |
| F-AUTH-001 | — | — | — | — | — | FAIL |
| F-AUTH-002 | — | — | — | — | — | FAIL |

## API 일치성 검사

§4의 11개 계약 중 8개가 HTTP 메서드와 URL 패턴 기준으로 일치했습니다. 경로 변수명 차이(`id`, `release_id`, `cycle_id`)는 이 집계에서 제외했습니다. 일치한 경로는 학습 생성, 릴리스 빌드·승인·활성화, 사이클 일시정지·재개·중단, 격리 일괄 승인입니다. [API 계약서](/C:/dev/workspace/healthpiard-lfm.v4/docs/design/detail/상세설계서.md:570) · [라우터 등록](/C:/dev/workspace/healthpiard-lfm.v4/server/lfm-server/app/main.py:11)

| 문서 계약 | 실제 라우터 |
|---|---|
| `GET /v4/releases/{release_id}/applicability` | `GET /api/v1/releases/{release_id}/applicability`. `requested_class_ids` 쿼리를 받지 않으며 `If-None-Match` 일치 시 `304`를 반환함. [applicability.py](/C:/dev/workspace/healthpiard-lfm.v4/server/lfm-server/app/api/routes/applicability.py:5) |
| `POST /v4/field-feedback/events` | 등록된 수집 라우트 없음. [field_feedback.py](/C:/dev/workspace/healthpiard-lfm.v4/server/lfm-server/app/api/routes/field_feedback.py:6) |
| `GET /v4/field-feedback/events/{id}/verify` | 조회는 `GET /admin-api/field-feedback/{event_id}/for-verification`, 검증 제출은 `POST /admin-api/field-feedback/{event_id}/blind-verifications`. [field_feedback.py](/C:/dev/workspace/healthpiard-lfm.v4/server/lfm-server/app/api/routes/field_feedback.py:14) |

§1.2의 Golden Set 생성 경로에는 `/versions`가 빠져 있고, 후보 추가는 `/admin-api/golden-sets/candidates`입니다. `POST /admin-api/isolation`은 등록되어 있지 않습니다. `GET /admin-api/impact-reports`는 §1.2에만 있으며 실제 라우터는 `resolved_state` 필터를 받습니다. §4에는 이 경로와 함께 Golden Set 3개, 영향 분석 4개, 현장 피드백 관리 4개, 헬스 체크 1개의 실제 계약이 빠져 있습니다. [Golden Set](/C:/dev/workspace/healthpiard-lfm.v4/server/lfm-server/app/api/routes/golden.py:10) · [격리](/C:/dev/workspace/healthpiard-lfm.v4/server/lfm-server/app/api/routes/isolation.py:6) · [영향 분석](/C:/dev/workspace/healthpiard-lfm.v4/server/lfm-server/app/api/routes/impact.py:10) · [헬스 체크](/C:/dev/workspace/healthpiard-lfm.v4/server/lfm-server/app/api/routes/health.py:4)

## DB 스키마 검사

| §3 테이블 | 마이그레이션 대조 결과 |
|---|---|
| `food_class` | 기재한 컬럼과 인덱스는 V001과 일치. `current_version_id` → `food_class_version.version_id` FK 누락. [V001](/C:/dev/workspace/healthpiard-lfm.v4/server/lfm-server/db/migration/V001__core_v4_schema.sql:7) |
| `training_run` | `...`에 실행 시각·실패 코드, 원본 실행·아티팩트·제외 승인·클래스 병합 관련 컬럼과 FK가 생략됨. V003·V004의 `source_impact_report_id` FK도 명세에 없음. [V003](/C:/dev/workspace/healthpiard-lfm.v4/server/lfm-server/db/migration/V003__cycle2_domain.sql:69) · [V004](/C:/dev/workspace/healthpiard-lfm.v4/server/lfm-server/db/migration/V004__cycle4_additions.sql:5) |
| `bleed_candidate` | `approval_event_id` FK 누락. 기능 명세와 TC가 사용하는 `hold_reason`은 실제 테이블에 없어 보류 결과의 저장·조회 계약을 확정해야 함. [V003](/C:/dev/workspace/healthpiard-lfm.v4/server/lfm-server/db/migration/V003__cycle2_domain.sql:106) |
| `isolation_image` | 주석은 `source_event_id`를 FK라고 설명하며 V003에도 FK가 존재함. 문서 DDL에는 해당 제약이 빠져 있음. [V003](/C:/dev/workspace/healthpiard-lfm.v4/server/lfm-server/db/migration/V003__cycle2_domain.sql:198) |
| `auto_pretrain_cycle` | 종료·상태 변경 시각, 실패·취소 사유, 대기 승인 FK와 `valid_state_combo`의 상태별 조건이 생략됨. [V002](/C:/dev/workspace/healthpiard-lfm.v4/server/lfm-server/db/migration/V002__cycle2_additions.sql:67) |

## 테스트 및 완료 기준 검사

TC-ID 16개는 모두 목록에 있는 F-ID를 참조하며, 서로 다른 F-ID 13개에 연결됩니다. 미연결 19개는 `F-PIPE-003`, `F-TRAIN-002/003`, `F-EVAL-001/002/005/006`, `F-REL-003`, `F-CFG-002`, `F-ISO-002/003`, `F-CYC-003`, `F-FEED-001/002`, `F-IMP-001`, `F-GOLD-001/002`, `F-AUTH-001/002`입니다. [테스트 케이스 목록](/C:/dev/workspace/healthpiard-lfm.v4/docs/design/detail/상세설계서.md:615)

`TC-EVAL-003`은 변환 하락 초과 실패만 다루므로 C1의 클래스별 임계값 충족과 C2의 허용 경계를 입증하지 못합니다. C4는 모델 출력에서 제외 클래스가 사라졌는지, C5는 격리 해제·복원 후 회귀 테스트에 재사용되는지 확인해야 합니다. C6는 클래스 선택부터 영향 이미지 조회까지, C7은 로딩부터 릴리스까지 검증해야 합니다. C3에는 실행 중 설정 고정과 차기 실행의 새 버전 바인딩을 함께 명시해야 합니다. C8에는 실제 단위·통합 테스트와 독립 검증 증빙이 필요하며, C9는 C1~C8 충족 후 Gate 4에서 사용자 최종 승인으로 기록해야 합니다. [완료 기준 체크리스트](/C:/dev/workspace/healthpiard-lfm.v4/docs/design/detail/상세설계서.md:638) · [AGENTS.md](/C:/dev/workspace/healthpiard-lfm.v4/AGENTS.md)

## 결함 목록

| ID | 등급 | F-ID | 결함 내용 | 개선 제안 |
|---|---|---|---|---|
| DTL-01 | [필수] | 전체 | 32개 중 18개는 상세 명세가 없고, 나머지 14개에도 필수 항목 누락이 있음. 인증·인가 2개는 P-ID가 비어 있음. | F-ID별 호출 조건, 입력·출력, 오류와 실패 후 상태, 트랜잭션·동시성·멱등성, 수용 기준을 작성하고 인증·인가의 연관 요구사항을 명시. |
| DTL-02 | [필수] | 전체 | 본문은 6장으로 구성되어 가이드 §3.1의 업무 흐름, 모듈 책임, 파일·배치, UI 연결, 설정·보안 명세가 누락됨. §4.1 지정 경로에는 D-01 원본만 있으며 D-02~D-07이 없음. | 필수 장을 보완하고 정상·예외 흐름과 도식 원본을 연결. [설계 가이드](/C:/dev/workspace/healthpiard-lfm.v4/ARCHITECTURE_DESIGN_GUIDE.md:77) |
| DTL-03 | [필수] | API 관련 전체 | API 경로 불일치와 누락이 있으며, 권한·스키마·오류 코드·멱등성·타임아웃 계약도 불완전함. | 위 API 대조 결과를 반영하고 실제 지원 경로와 구현 예정 경로를 문서에 표시. |
| DTL-04 | [필수] | F-TRAIN-001~003 | `TrainingRequest`로 제외 승인 ID와 병합 출처·영향 보고서 ID를 전달할 수 없어 라우터를 통한 제외·병합 분기가 서비스 검증에서 실패함. | 각 분기에 필요한 입력과 검증을 명세하고 API 성공·실패 TC를 연결. [training.py](/C:/dev/workspace/healthpiard-lfm.v4/server/lfm-server/app/api/routes/training.py:7) · [학습 서비스](/C:/dev/workspace/healthpiard-lfm.v4/server/lfm-server/app/training/service.py:8) |
| DTL-05 | [필수] | F-EVAL-004/005, F-REL-002 | 설계는 정답 대비 FP32·TFLite 정확도 차이를 요구하지만 인용한 구현의 `accuracy_drop`은 두 모델의 예측 불일치율임. 릴리스 평가 코드의 기기 동의율은 `None`이라 현재 경로에서는 평가 Gate가 항상 실패함. | 동일 Golden Set의 정답 기준 정확도 차이와 기기 동의율을 각각 명세하고, 설정 바인딩과 Gate 통과·실패 조건을 검증. [TFLite 검증](/C:/dev/workspace/healthpiard-lfm.v4/server/lfm-server/app/evaluation/tflite_validation.py:2) · [평가 Gate](/C:/dev/workspace/healthpiard-lfm.v4/server/lfm-server/app/evaluation/orchestration.py:19) |
| DTL-06 | [필수] | F-EVAL-003, F-TRAIN-002, F-REL-003/004 | Bleed 후보 탐지 이후 승인, 제외 재학습, 모델 출력과 라벨 인덱스에서 제외 확인, 릴리스 차단까지 연결된 계약이 없음. | 보류와 제외 상태, 승인 근거, 제외 후 모델·라벨 검증과 실패 시 릴리스 차단을 명세. |
| DTL-07 | [필수] | F-PIPE-001~003, F-CYC-001~003 | P5의 디렉터리 일괄 로딩, 오라벨 판정, 목표까지 반복하는 제어가 불완전함. 스냅샷의 분할 고정·누수 차단과 P8 전체 단계의 실패·재처리 계약도 빠져 있음. | 탐색·수집·격리·정화·재평가 루프와 스냅샷 불변 조건, 단계별 트리거 및 복구 절차를 명세. |
| DTL-08 | [필수] | F-ISO-001~003 | 승인까지의 상태 전이만으로는 격리 해제·복원과 이력 보존, 회귀 테스트 재사용의 입력·권한·실패 조건을 구현할 수 없음. | 저장과 복원 경로, 이력 이벤트, 승인 범위와 재사용 조건을 명세. |
| DTL-09 | [필수] | F-EVAL-001/002, F-IMP-001 | P3의 클래스별 지표 산식과 혼동행렬 집계 상세가 없고, P7의 행렬 셀에서 개별 영향 이미지로 이어지는 계약이 없음. | 집계 단위, 분모 0 처리, 이미지 참조와 조회 권한·응답을 API 및 화면 ID에 연결. |
| DTL-10 | [필수] | DB 관련 전체 | §3은 5개 테이블 요약이며 실제 FK와 CHECK가 생략됨. 설정·평가·릴리스·세션 등 관련 테이블의 완전 명세도 없음. | V001~V005 적용 후 스키마를 기준으로 컬럼·제약·인덱스와 연관 F-ID를 기재. |
| DTL-11 | [필수] | 전체 | 19개 F-ID에 TC 연결이 없고, 기존 TC도 Given/When/Then과 C1~C8 수용 증빙을 충분히 정의하지 않음. | 경계값, 정상·실패 경로, 상태 불변 조건을 포함한 TC를 추가하고 P-ID→F-ID→TC-ID→증빙을 연결. |
| DTL-12 | [필수] | 공통 | §6에서 C9의 검증 방법을 Gate 3 통과로 기록함. | C1~C8 검증 종료 후 Gate 4에서 사용자 최종 승인을 받도록 수정. |

## 종합 판정

- **[필수] 결함 12건 · FAIL · Gate 1 승인 조건 미충족**
- 소스 및 문서 대조 결과입니다. 런타임 동작, 마이그레이션 적용, PDF 품질은 이번 검토에서 검증하지 않았습니다.
- 필수 결함을 보완한 뒤 독립 재검토에서 해소 여부를 확인해야 합니다.