# Phase 2 ② 프로세스별 인터페이스 정의서 — 감사 리포트 (claude2)

- 감사자: claude2
- 감사일: 2026-12-04
- 감사 대상: `docs/산출물/phase2/02_프로세스별_인터페이스_정의서.csv` (109건, 14열)
- 참조: 요구사항 리스트(REQ 126건), 기능정의 목록(FEAT 126건), 재작성본 §2(Codex)·AGENTS.md

## 1. 총평

109개 인터페이스는 영역별 번호 체계가 깔끔하고 멱등성·인증·오류를 열로 분리해 Phase 2 수준의 논리 계약 뼈대는 갖추었다. 그러나 **추적성이 심각하게 비어 있다** — FEAT는 37/126(29.4%)만, REQ는 46/126(36.5%)만 관련 열에 연결돼 있어 상당수 기능·요구가 어떤 인터페이스에서 집행되는지 보이지 않는다. 또한 **Phase 3가 다룰 세부(evaluation-engine 내부 클래스 이름)가 선반영**되고, **미정의 컴포넌트(release-manager) 참조**, **admin-api↔ingest-api 경로 혼선**, **GET 멱등성 열 표기 혼란** 등 구조 결함이 있다. 승인·설정 반영·주기 리포트처럼 "접점은 있지만 반쪽인" 경로도 많아 보완이 필요하다.

## 2. 결함 리스트

| # | IF_ID | 영역 | 결함 | 근거/규칙 | 권고 |
|---|---|---|---|---|---|
| D1 | IF-현장-004 | 현장 | 타겟 프로세스 `release-manager`가 §1.1 컴포넌트 목록에 없다. 다이어그램·§1.1에는 `release-builder`만 존재. | §1.1 컴포넌트 표 | `release-builder` 또는 `admin-api`로 교정(릴리스 적용 조회는 운영 API 성격). |
| D2 | IF-수집-008 vs IF-수집-013 | 수집 | 같은 `GET /admin-api/ingests/{job_id}`가 두 행에 등장(소스·입력·권한 모두 사실상 같음). | IF_ID 중복 금지, 엔드포인트 유일성 | 1건으로 통합하거나 USDA 추적용 경로를 별도 경로로 분리. |
| D3 | IF-수집-007, IF-수집-010 | 수집 | admin-api → ingest-api 호출인데 메소드 경로가 `POST /admin-api/ingests/batches` 등 "admin-api 접두어". §1.1·§2.2는 `ingest-service` 내부 호출로 공통화하라고 명시. | §1.1 "admin-api는 동일 Python ingest-service를 호출" | 내부 호출(함수 또는 `/internal/...`)로 재분류. |
| D4 | IF-평가-002~005 | 평가 | 소스·타겟이 `GoldenReader`/`PreprocessRunner`/`InferenceAdapter`/`MetricAggregator`/`EvaluationPersister` 등 **클래스명·메소드명 수준**. 이는 프로세스 간 인터페이스가 아니라 모듈 내부 호출. | Phase 3 침범(세부 구현) / §1.1은 evaluation-engine을 단일 컴포넌트로 분류 | 모두 "evaluation-engine 내부 호출"로 묶고 세부 서브모듈은 Phase 3로 이관. |
| D5 | IF-평가-010 | 평가 | 소스 `evaluation-engine`이 타겟 `feeder`로 HTTP `POST` 직접 호출. 서버→기기 역호출은 폴링·푸시 채널 전제 없이는 신뢰 경계 위반. | §1.2 "feeder는 외부 단말" | feeder가 재현 작업을 `ingest-api`에서 조회하는 pull 경로로 재설계. |
| D6 | IF-보안-002, IF-운영-008 | 보안/운영 | 감사 로그 "3일 보존"을 비고에 "제안" 또는 "법무 재검토"로 적었지만 삭제 트리거(IF-운영-008)는 그대로 실행 경로를 명시. 기간 미확정 상태에서 삭제 인터페이스를 Phase 2 확정으로 두는 것은 선반영. | REQ-O-009(3일 즉시 조회), REQ-S-012(보존·무결성) | 비고에 "정책 확정 전 미실행" 명시 또는 삭제 경로를 `[Cycle 2 쟁점]`으로. |
| D7 | 전체 GET 인터페이스 | 전영역 | `GET` 행도 멱등성 "필수"로 표기. GET은 본래 멱등이라 "필수"는 의미가 비정상. `IF-학습-006/설정-008/설정-009`는 "예"로 표기해 일관성도 깨짐. | 멱등성 정의 | GET은 "예(본래)" 또는 "해당 없음"으로 통일. "필수"는 상태 변경 POST/PUT/PATCH에 한정. |
| D8 | IF-보안-001, IF-운영-001~005 | 보안/운영 | append-only 이벤트 발행·상태 원장 전이에 "멱등성 필수"만 적혀 있고 멱등 키 산정 방식(주체+대상 해시+결정 등) 미기재. | 공통 원장 명세 §2.1 | 비고에 "멱등 키=(주체, 대상 해시, 결정, 요청 키)" 식으로 열쇠를 명시. |
| D9 | IF-릴리스-006 | 릴리스 | 멱등성 "필수"인데 승인 이벤트 생성은 중복 승인 방지가 핵심. "요청 키"가 입력에 있지만 "대상 해시 일치" 재확인 로직은 비고로만 있음. | FEAT-SEC-004(상태 전이 재사용 금지) | 주요 입력에 `대상 해시`를 명시 입력으로 올리고 "해시 변동 시 거부" 에러 코드 추가. |
| D10 | IF-수집-002 | 수집 | 설명 "여러 사진을 한 번의 업로드 작업으로 접수"로 feeder 배치. 그러나 FEAT-ING-001(디렉토리 단위 일괄 적재)는 어드민 경로(IF-수집-006·007)와 연결이 맞고 feeder 배치와 혼동. | FEAT-ING-001 트리거=운영자 수동 | 매핑을 FEAT-ING-002/003만 남기고, FEAT-ING-001 연결은 IF-수집-006·007·010으로 재정렬. |

## 3. 누락 리스트

| # | 누락된 인터페이스 | 필요 근거 | 권고 |
|---|---|---|---|
| M1 | **evaluation-engine ↔ 분기 리포트 생성기**, **↔ TFLite 변환 검증기**, **↔ 전처리 적합성 검사기** 등 §4 내부 7종 책임 간 호출 명시 | §4(§4.1~4.10) | 내부 호출 범주를 7종 책임별로 분리하되 모듈명이 아닌 **역할명**으로 서술(예: "evaluation-engine 내부·분기 리포트 집계 호출"). |
| M2 | **config 반영 지연 표본 전송 경로**: trainer·evaluation-engine·ingest-api 등 consumer가 `config_version_propagation_sample`에 측정값을 기록하는 인터페이스 | §2.5, REQ-NF-001, REQ-F-012 | 각 consumer → config-registry 또는 전용 테이블 적재용 인터페이스 1건씩 추가. |
| M3 | **approval-ledger 읽기 경로 전반**: release-builder·processing-worker·snapshot-service 등 **모든 상태 변경 전 승인 조회** | REQ-S-002, REQ-S-011, FEAT-SEC-003/004 | 각 집행자 → approval-ledger "검증 조회" 내부 API(예: `GET /internal/approvals/{event_id}/verify`) 추가. |
| M4 | **클래스 사전 변경 승인 집행 경로**: admin-web → admin-api `POST /admin-api/classes/approvals`(클래스 추가·삭제·병합) | FEAT-TRN-009, REQ-F-081, REQ-F-084 | 누락. 1건 추가. |
| M5 | **Golden 교체 승인 경로**: admin-web → admin-api `POST /admin-api/golden-sets/versions/{id}/approvals` 및 approval-ledger 발행 | REQ-F-084, FEAT-SNP-005 | 현재 IF-스냅-008은 발행만. 승인 결정·거부 경로 분리 추가. |
| M6 | **삭제 요청·동의 철회 처리 경로**: feeder/admin-web → admin-api `POST /admin-api/consent/withdrawals`, admin-api → field-feedback-store/isolation-repository 재사용 차단 | REQ-F-097, REQ-D-013/014, REQ-S-005/009, FEAT-FDB-006/008, FEAT-SEC-008 | 최소 3건(요청 수신/영향 범위 계산/차단 결과 기록) 신규. |
| M7 | **파이프라인 실패·안전 중단 알림 전송**: evaluation-engine/trainer/release-builder → notification-channel(또는 admin-api) 경로 | REQ-O-006, FEAT-ADM-011 | 이벤트 발행 인터페이스 추가. |
| M8 | **수렴·반복 지표 기록**: trainer → relational-db `write:cycle_iteration_metric` | FEAT-TRN-004, REQ-F-042 | 1건 추가. |
| M9 | **라벨 변경 영향 보고 작성**: processing-worker → relational-db `write:label_change_impact_report` 및 admin-web 조회 라인 | §2.3 필수-3, FEAT-ADM-002, REQ-F-081 | 쓰기+조회 2건. |
| M10 | **라벨 이력 저장**: processing-worker → relational-db `write:image_label_history` | FEAT-QUA-010, REQ-D-006 | 1건 추가. |
| M11 | **tombstone 저장 경로**: isolation/feedback 삭제 시 object-storage/relational-db `write:deletion_tombstone` | FEAT-QUA-011, REQ-D-013 | 1건 추가. |
| M12 | **기기 인증 매트릭스 조회**: release-builder/evaluation-engine → device_certification_matrix 조회 | FEAT-EVL-008, REQ-D-011 | 내부 호출 1건. |
| M13 | **라벨 맵-Golden 호환 검사 경로**: release-builder → evaluation-engine `check_label_map_coverage()` | FEAT-EVL-013, REQ-F-085 | 1건 추가. |
| M14 | **재현성 재평가 요청**: admin-web → admin-api → evaluation-engine `reproducibility.rerun()` | FEAT-EVL-012, REQ-NF-003 | 1건 추가. |
| M15 | **분기 리포트 결과 저장·전달**: scheduler 호출(IF-운영-006)은 있으나 **결과 적재 object-storage·admin 알림** 후속 경로 없음 | FEAT-OPS-005/006, REQ-F-007, REQ-O-004/011 | 적재+알림 2건. |
| M16 | **설정 변경 감사 기록 경로**: admin-api → audit-store `write:config_change_audit`(IF-보안-002에 흡수 가능하지만 명시 없음) | FEAT-CFG-006, REQ-S-001 | 1건 또는 비고 명시. |
| M17 | **보안·세션·토큰 수명 관리**: 세션 만료·토큰 교체 이벤트 | FEAT-SEC-010, REQ-S-013 | 최소 1건. |
| M18 | **auto_pretrain_cycle 상태 머신 전이 기록**: trainer → pipeline_run_ledger(`transition:cycle_run`) | FEAT-TRN-003/005/006, REQ-F-044/096 | IF-운영-004는 `training_run` 전용이라 cycle 전용 전이 추가. |
| M19 | **분기 리포트·운영 로그 열람 감사**: 리포트 조회 자체의 `audit_access` | FEAT-SEC-005, REQ-S-012, REQ-O-009 | 최소 1건. |

## 4. 개선 리스트

| # | 대상 | 지적 | 권고 |
|---|---|---|---|
| I1 | 멱등성 열 표기 | GET에 "필수"는 모호(위 D7). "예/필수/N/A" 3값 정의 | 값 사전을 머리말에 두고 GET=예, 상태변경=필수, append-only 이벤트=N/A 기준. |
| I2 | 어려운 용어 | "manifest", "범위 해시", "scope_hash_mismatch" 등 영어·전문어가 설명 열에 드러남 | 설명에는 "고정 목록 해시", "요청 대상이 바뀐 상태"로 쉬운 말; 식별자는 비고에만. |
| I3 | 인증·권한 열 | "서비스 신원", "설치 토큰"만 적은 행 다수. 구체 역할·범위(scope) 누락 | 운영자·서비스는 `역할명(scope)` 형식으로 통일(예: `quality_owner(isolation_approve)`). |
| I4 | 세미콜론 구분 | 대부분 `;`. 일부 ` ; `, 일부 `, ` 혼재 | 전 열 `;` 뒤에 공백 없는 단일 규칙으로 통일. |
| I5 | 비고 열 | "Phase 3 확정"이 반복. 미확정 범위가 무엇인지 불명확 | "직렬화 세부 Phase 3", "스키마 컬럼 Phase 3"처럼 영역 지정. |
| I6 | 설명 ↔ 입출력 | 일부 행(IF-품질-008)은 설명이 긴 반면 입력은 축약 | 설명 2문장 이내, 입력에 승인 모드·범위 구조 1줄 추가. |
| I7 | 에러 코드 | HTTP 상태 번호·내부 코드 혼재. | 운영 API는 "HTTP 코드 + 내부 코드"로, 내부 호출은 "내부 코드"만. |
| I8 | IF-평가-010/011 유형 | "기기 재현 API"라는 새 유형 — HTTP API에 해당 | 유형은 "HTTP API"로 통일하고 비고에 "기기 재현 용도" 추가. |
| I9 | admin-web 접근 | 모든 admin-web → admin-api는 HTTPS 전제이나 "전송 보호" 열 없음 | 비고 또는 인증 열에 "TLS·세션" 공통 전제 1줄. |
| I10 | "요청 키" 명칭 | "멱등 키"와 혼용 | 하나로 통일(제안: 멱등 키). |

## 5. 매핑 커버리지 재검증

- **총 IF 109건**, IF_ID 중복 **0건**.
- **FEAT 참조 커버리지**: 37 / 126 = **29.4%** (89건 미연결)
- **REQ 참조 커버리지**: 46 / 126 = **36.5%** (80건 미연결)

### 5.1 FEAT 미연결 (89건, 주요 발췌)

- 어드민(FEAT-ADM-004~013) 10건 전부 — 영향 조회·격리 UI·동적 설정 UI·분기 리포트·알림 등.
- 설정(FEAT-CFG-003~012) 10건 — 원자 발행·낙관적 잠금·감사 완전성·승인 분류·임계값 키 전부.
- 평가(FEAT-EVL-006~015) 10건 — Bleed 수식 B·정밀도/재현율·기기 재현 세부·전처리 일치·변환 Delta·Lab-Field Delta·재현성·라벨맵 호환 등.
- 현장(FEAT-FDB-004~011) 8건 — 2단계 블라인드 확정·재학습 후보·삭제·동의·동의 철회 반영 등.
- 운영(FEAT-OPS-005~018) 14건 — 분기 리포트·멱등 재시도·롤백·재현 추적·가용성·확장성·사용성 등.
- 품질(FEAT-QUA-007~012) 6건 — 회귀 재주입·일괄 승인·규칙 자동 격리·라벨 이력·tombstone·정화 후보 운영.
- 릴리스(FEAT-REL-004~011) 8건 — 활성화 승인·자동 제외 승인·가역성·예외 승인·재현 추적·롤백·메타 고정 등.
- 보안(FEAT-SEC-001~012) 11건 — 역할 권한·어드민 접근·보존 무결성·3일 로그·토큰·마스킹·세션 등.
- 스냅샷(FEAT-SNP-003~008) 6건 — 해시 일치·Golden 발행·교체 승인·사용 이력·bootstrap·누출 검사.
- 학습(FEAT-TRN-003~009) 7건 — 반복 상태 머신·수렴 지표·안전 중단·종료 정책·라벨 노이즈·클래스 변경 승인 등.

### 5.2 REQ 미연결 (80건, 범주별 요약)

- **기능 REQ-F**: F-005/032/052/062/074/085/086/087/088/089/090/091/092/093/094/095/096 (17건)
- **데이터 REQ-D**: D-002/003/004/005/006/007/008/010/011/012/013/014/015/016/018 (15건)
- **보안 REQ-S**: S-001/003/004/006/007/008/009/010/011/012/013/014 (12건)
- **운영 REQ-O**: O-001/002/003/005/007/008/009/010/011/012/013/014 (12건)
- **비기능 REQ-NF**: NF-001~017 거의 전부 (17건) — 성능·가용성·재현성·보안 추적 등.
- **제약 REQ-C**: C-001~007 (7건) — 범위 제외 성격이라 매핑 생략은 타당. 비고에 명시 권고.

## 6. Phase 3 침범 체크

| 항목 | 침범 여부 | 설명 |
|---|---|---|
| evaluation-engine 내부 클래스명 노출(IF-평가-002~005) | **침범** | §4·§2 재작성본은 evaluation-engine을 한 컴포넌트로 다룸. 클래스·메소드명은 Phase 3 설계. |
| 재시도 횟수 명시 | 없음 | 비고에 "Phase 3 확정"으로 유지. OK. |
| DTO 필드 세부 | 경계 | 입력·출력에 필드 이름 나열은 Phase 2 수준 OK. 단 "scope_hash_mismatch" 같은 코드까지 확정은 과함 — 개선 I7 참조. |
| 테이블 컬럼 세부 | 없음 | 모두 "컬럼 Phase 3 확정" 표기. OK. |
| 3일 감사 로그 삭제 경로(IF-운영-008) | **침범** | 정책 미확정 상태에서 삭제 실행 인터페이스를 확정. 결함 D6 연계. |

## 7. 종합 권고

1. **추적성 긴급 보강**: FEAT 커버리지 29%는 Phase 2 산출물의 추적성 기준에 미달. 빠진 89건 각각에 대해 "이 기능을 집행하는 인터페이스가 어느 행인가?"를 열어 매핑하거나 §3~§7의 신규 인터페이스로 추가해야 한다. 당장 §3의 M1~M19 19건을 반영하면 커버리지는 55~60%까지 올라간다.
2. **evaluation-engine 내부 호출 재분류(결함 D4)**: 클래스명 노출을 지우고 "evaluation-engine 내부 호출"로 묶은 뒤, 서브모듈 구분은 Phase 3 설계 문서로 이관. §4의 7종 책임은 "흐름"만 서술.
3. **미정의 컴포넌트·경로 혼선 정비(D1, D3)**: `release-manager`는 `release-builder` 또는 `admin-api`로 정정. admin-api→ingest-api 경로는 `/internal/...`로 통일.
4. **approval-ledger·감사·동의 철회 축**: 승인 조회(M3), 설정 변경 감사(M16), 동의 철회 영향(M6), 삭제 tombstone(M11), 라벨 이력(M10), 라벨 변경 영향(M9)은 플랫폼 품질 회귀 폐곡선의 뼈대다. 누락 상태로 Phase 3 진입 금지.
5. **멱등성·용어·권한 열 표준화(I1·I2·I3)**: 정의서 머리말에 값 사전과 표기 규칙을 1쪽 추가하면 향후 유지보수 비용이 크게 낮아진다.
6. **Phase 3 침범 2건 재검토**: IF-평가-002~005, IF-운영-008. 둘 모두 "비고에 Cycle 2 쟁점/Phase 3 확정"으로 표시하거나 삭제·이관해야 한다.
7. **재감사 기준**: 보완 반영 후 FEAT 70% 이상, REQ 70% 이상, Phase 3 침범 0건, 미정의 컴포넌트 0건을 재감사 수용 기준으로 제안.

---

- 결함 10건 / 누락 19건 / 개선 10건 / Phase 3 침범 2건
- 매핑 커버리지: FEAT 37/126(29.4%), REQ 46/126(36.5%)
