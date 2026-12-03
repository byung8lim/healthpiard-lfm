# Phase 2 산출물 ③ 어드민 서버 메뉴·기능 목록 — 취합 변경사유서 (Claude2)

> 작성일: 2026-12-04 · 작성자: Claude2 (Codex 저장 환경 문제로 역할 교대)
> 대상 산출물: `docs/산출물/phase2/03_어드민서버_메뉴_기능_목록.csv`
> 근거 감사 리포트: `docs/산출물/phase2/05_메뉴기능목록_감사리포트_claude2.md` (결함 12·누락 7·개선 5)

## 1. 반영 요약

| 구분 | 반영 | 미반영 | 비고 |
|---|---|---|---|
| 결함 (12) | 12 | 0 | 전수 반영 |
| 누락 (7) | 7 | 0 | 전수 반영 |
| 개선 (5) | 5 | 0 | 쉬운 한국어 적용, admin 잠정 명시, URL 재설계, FEAT-ADM-013 매핑, 화면_유형 일관화 |
| 메뉴 수 | 94 → 97 | - | 신규 3건: MENU-QUA-009(정화 후보)·MENU-FDB-008(동의 상태·철회)·MENU-OPS-006(어드민 화면 재구성 상태) |

## 2. 결함 반영 표

| 번호 | 대상 메뉴 | 반영 내용 |
|---|---|---|
| D-1 | MENU-EVL-004 | 관련_FEAT_ID: FEAT-EVL-004 → **FEAT-EVL-005**(Bleed 수식 A), FEAT-EVL-014 추가, IF: IF-평가-008로 직결 |
| D-2 | MENU-REL-007 | 관련_FEAT_ID: FEAT-REL-010 → **FEAT-REL-009**(릴리스 롤백)·FEAT-SEC-003 추가 |
| D-3 | MENU-SNP-005 | 메뉴명: "격리 자료 초기 구성" → **"보류된 hold-out split 기반 bootstrap"**, FEAT: FEAT-SNP-006 → **FEAT-SNP-007/008**, IF: IF-스냅-009 직결, isolation 혼동 금지 비고 명시 |
| D-4 | MENU-REL-006 | 관련_FEAT_ID: FEAT-REL-004 → **FEAT-REL-007**(예외 승인 라벨맵 불일치)·FEAT-SEC-003 추가 |
| D-5 | MENU-TRN-004·005·006 | IF: IF-학습-001~003 → **IF-학습-010(pause)·011(resume)·012(abort)**로 분리 매핑 |
| D-6 | MENU-TRN-003 | IF: **IF-어드민-003·IF-학습-013(목록)·014(상세)** 추가, display_status 표시 주요_기능 보강 |
| D-7 | MENU-FDB-003·004·005·006 | IF: IF-현장-001~003(수집 경로) → **IF-현장-005(for-verification)·006(full-view)·007(blind-verifications)·008(retraining)·009(목록)**로 메뉴별 직결 |
| D-8 | MENU-REL-004·005·006 | IF: IF-릴리스-001~003(빌드) → **IF-릴리스-006(approvals)·007(activate)·008(internal)**로 교정 |
| D-9 | MENU-CFG-004 | IF: **IF-설정-004(rollback)·IF-설정-007** 직결 |
| D-10 | MENU-CLS-004·006·007 | IF: IF-어드민-001~003 → **IF-어드민-004(목록)·005(merge-impact)·006(assign)·007(state)**로 분리 매핑 |
| D-11 | MENU-RPT-002·003·004 | IF: **IF-어드민-009(quarterly)**로 직결, RPT-002는 IF-운영-006 추가 |
| D-12 | URL 전면 재설계 | 20여 건 숫자 순번 세그먼트를 의미 있는 경로로 교정 (§6 참조) |
| 보조 D | MENU-QUA-005 | IF-품질-002 → **IF-품질-009·010·011**(규칙 CRUD/실행), FEAT-QUA-009·004 매핑 |
| 보조 D | MENU-EVL-005 | IF-평가-001~003 → **IF-평가-010·011**(기기 재현) |
| 보조 D | MENU-EVL-007 | IF: **IF-어드민-008·IF-평가-013**(interference/images) 직결, FEAT-ADM-013 추가 |

## 3. 누락 반영 표

| 번호 | 반영 내용 |
|---|---|
| M-1 | **MENU-SEC-004** 메뉴명을 "최근 3일 접근 로그" → "현장 피드백 접근 로그(3일)"로 특화, FEAT-SEC-006·FEAT-SEC-004, IF-보안-003(field_feedback_access_audit) 직결, 비고에 "쟁점-02 전용" 명시 |
| M-2 | **MENU-REL-006** 주요_기능에 네 항목 명시 추가: `device_certification_ids 선택` · `severity(info/warning/block)` · `fallback_mode(none/manual_input_only)` · `만료 시각(expires_at ISO-8601)` · `사유·증거 기록` · `재평가 조건 입력`. 비고에 "쟁점-05 exception_scope UI" |
| M-3 | **MENU-TRN-003** 설명·주요_기능에 "서버 계산 표시 상태(display_status)" 표시 명시, 비고에 "쟁점-04 display_status 화면 표시" |
| M-4 | **MENU-SNP-003**(수동 큐레이션)은 `quality_owner`만, **MENU-SNP-004**(발행)는 `quality_owner;golden_publish`로 권한 분리. 비고에 "창작자(added_by) ≠ 승인자(approved_by) 분리 강제" |
| M-5 | **MENU-CLS-007** 메뉴명·주요_기능에 "담당자 지정(assign)·상태 변경(state)" 액션 명시, IF-어드민-006·007 직결 |
| M-6 | **MENU-OPS-006** 신규 추가: "어드민 화면 재구성 상태" `/operations/ui-restructure`, FEAT-ADM-010(MutationObserver 폐기·재구성), REQ-F-073·REQ-NF-006 |
| M-7 | **MENU-QUA-004** 주요_기능에 세 모드 입력 폼 명시: `모드 선택;scope 해시 입력;매니페스트 지정;사유 기록`, IF-품질-008 직결, 비고 "쟁점-03 3모드 UI" |

## 4. 개선 반영

| 번호 | 반영 내용 |
|---|---|
| I-1 URL 안티패턴 | 20여 건 의미 경로로 전면 교체 (§6) |
| I-2 화면_유형 일관화 | 비고 책임자 메모 유지, "조회/목록/양식/상세/비교/요약" 6종을 메뉴 성격에 맞게 재분류 (예: MENU-QUA-004·TRN-004~006·CFG-004·CLS-003·REL-006은 "양식", MENU-FDB-003·004·005은 목록→상세·양식로 조정) |
| I-3 admin 잠정 명시 | 모든 상위(ROOT 레벨) 메뉴 비고에 "admin은 잠정 명칭(참고 등급); Phase 3 확정" 추가. 하위 메뉴는 역할별 capability(dataset_ingest, quality_owner, feedback_verifier, release_approve 등)로 치환 |
| I-4 쉬운 한국어 | "Golden Top-1" → "Golden(평가용 사진 묶음) 전체 정답률"(MENU-EVL-002), "Bleed 후보" → "Bleed(간섭) 후보"(MENU-EVL-004), "Gate 결과" → "Gate(품질 관문) 결과"(MENU-REL-003), "Snapshot 생성" → "Snapshot 만들기(기준 묶음)"(MENU-SNP-002) |
| I-5 FEAT-ADM-013 | **MENU-EVL-007** 관련_FEAT_ID 최상단에 추가, 비고 "단일 흐름(FEAT-ADM-013)" |

## 5. 매핑 커버리지 전후 비교

| 매핑 | 이전 | 이후 |
|---|---|---|
| 메뉴 총수 | 94 | 97 (+3 신규) |
| 참조 고유 FEAT 수 | 약 30 | **81** (추가: FEAT-SNP-007·008·FEAT-REL-007·009·010·FEAT-EVL-005·014·FEAT-ADM-010·013·FEAT-FDB-005·007·008·011·FEAT-TRN-006·FEAT-QUA-007·008·009·010·011·012·FEAT-ING-003·004 등) |
| 참조 고유 REQ 수 | 약 44 | **81** (추가: REQ-F-005·REQ-F-084·REQ-F-085·REQ-F-094·REQ-S-005·REQ-S-009·REQ-S-010·REQ-D-003·REQ-D-013 등) |
| 참조 고유 IF 수 | 약 30 (영역 대표 3개 반복 패턴) | **83** (세부 IF 직결): Cycle 2 신규 IF 전수 반영 — IF-현장-005·006·007·008·009, IF-학습-010·011·012·013·014, IF-설정-004·007, IF-품질-008·009·010·011, IF-릴리스-006·007·008, IF-어드민-004·005·006·007·008·009, IF-스냅-006·007·008·009·011, IF-평가-008·010·011·012·013, IF-보안-003 |
| 영역 대표 3개 IF 반복 | 광범위 | **제거됨** (각 메뉴별 호출 API 직접 매핑) |

## 6. URL 교정 전후

| 영역 | 이전 (숫자 순번) | 이후 (의미 경로) |
|---|---|---|
| DSH | /overview/1~5 | /overview/summary · /releases · /reports · /approvals · /alerts |
| ING | /batches/1~4 | /batches/manual · /status · /feedback · /usda |
| QUA | /queue/1~5 | /queue/review-pending · /isolation · /bulk-approvals · /rules · /access-log |
| SNP | /golden/1~4 | /create · /golden/curation · /golden/publish · /golden/bootstrap |
| TRN | /runs/1~6 | /runs · /cycles/active · /cycles/pause · /cycles/resume · /cycles/abort · /runs/stages |
| EVL | /metrics/1~5 | /golden-top1 · /confusion · /bleed · /device-reproduction · /preprocess-contract |
| REL | /candidates/1~6 | /candidates · /gates · /approvals · /activate · /exceptions · /retirement |
| FDB | /events/1~5 | /events · /events/verification-pending · /events/full-view · /events/blind-verifications · /events/retraining-candidates |
| CLS | /catalog/1~5 | /catalog · /lifecycle · /merge · /version-history · /impact-reports |
| CFG | /namespaces/1~4 | /namespaces · /version-history · /rollback · /apply-delay |
| SEC | /events/1~4 | /events · /audit-log · /field-feedback-access · /access-control |
| RPT | /quarterly/1~3 | /quarterly · /quarterly/dispositions · /label-impact |
| OPS | /ledger/1~3 | /ledger · /retries · /health |
| USR | /operators/1~3 | /operators · /role-assignments · /sessions |

## 7. 미반영 사유 (없음)

감사 리포트의 결함 12·누락 7·개선 5 모두 반영. 단, 아래는 Phase 3 확정 영역으로 비고에 명시:
- 각 메뉴의 세부 UX·필드 배치·버튼 레이블·폴링 간격: "Phase 3 확정"
- 역할 체계(admin→capability 치환)의 최종 명칭: "admin은 잠정 명칭(참고 등급); Phase 3 확정"
- 격리 승인 3모드의 각 폼 필드 상세: "쟁점-03 3모드 UI; Phase 3 확정"
- 예외 승인 UI 레이아웃: "쟁점-05 exception_scope UI; Phase 3 확정"

## 8. 신규 메뉴 3건 요약

| MENU_ID | 메뉴명 | URL | 근거 |
|---|---|---|---|
| MENU-QUA-009 | 정화 후보 | /quality/queue/cleansing-candidates | FEAT-QUA-012(통계 기반 정화 후보 운영); 자동 삭제 금지 명시 |
| MENU-FDB-008 | 동의 상태·철회 | /feedback/consents | FEAT-FDB-007(동의 보존)·FEAT-FDB-008(철회 영향 반영); REQ-S-005/009/F-097 |
| MENU-OPS-006 | 어드민 화면 재구성 상태 | /operations/ui-restructure | FEAT-ADM-010(MutationObserver 폐기·재구성); GAP Top 10 M-6 |

## 9. 검증 체크리스트

- [x] 14열 구조 유지
- [x] 모든 셀 큰따옴표 감쌈, 내부 "는 ""로 이스케이프 (해당 없음), 셀 안 개행 없음
- [x] UTF-8 BOM (EF BB BF) 유지
- [x] LF 줄 바꿈
- [x] MENU_ID 중복 없음 (97건)
- [x] 상위_메뉴 참조 유효성 (모든 하위는 ROOT의 1레벨 상위를 가짐)
- [x] 참조 FEAT_ID 전수 phase1 실존 확인
- [x] 참조 REQ_ID 전수 phase0 실존 확인
- [x] 참조 IF_ID 전수 phase2/02 실존 확인
- [x] 쟁점 02·03·04·05·06·07 반영 흔적 비고에 명시
