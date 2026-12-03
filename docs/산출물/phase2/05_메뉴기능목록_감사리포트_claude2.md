# Phase 2 산출물 ③ 메뉴·기능 목록 감사 리포트 — Claude2

> 감사일: 2026-12-04 · 감사자: Claude2
> 대상: `docs/산출물/phase2/03_어드민서버_메뉴_기능_목록.csv` (94개 메뉴)
> 기준: ① 인터페이스 정의서(IF 109건) · ② 기능정의 목록(FEAT 128건) · ③ 요구사항(REQ 126건) · ④ Phase 2 Cycle 1·2 아키텍처 재작성본

## 1. 총평

메뉴 트리 구조와 영역 분할(14개: DSH·ING·QUA·SNP·TRN·EVL·REL·FDB·CLS·CFG·SEC·RPT·OPS·USR)은 Phase 2 아키텍처 §2 파이프라인 5단계 + 운영 흐름을 잘 반영합니다. MENU_ID 체계(`MENU-<영역>-<3자리>`), 상위 메뉴 트리, 메뉴명 일의성은 전반적으로 일관됩니다.

그러나 **매핑의 깊이**가 얕아 결함이 집중됩니다. ① 다수 메뉴가 영역 대표 IF 3개(예: `IF-어드민-001~003`)만 반복 참조해 Cycle 2에서 신규로 정의한 세부 IF(IF-현장-005·006·007, IF-학습-010~014, IF-설정-004, IF-품질-008~011, IF-릴리스-006~007, IF-어드민-004~009, IF-스냅-006~009)에 직접 연결되지 않습니다. ② 관련_FEAT_ID 중 일부가 의미와 어긋나 있습니다(EVL-004·REL-007·SNP-005 등). ③ URL이 `/overview/1`, `/batches/1`처럼 순번 세그먼트로 설계되어 안티패턴입니다.

쟁점-02·03·04·06·07 결정 사항은 메뉴 존재 수준에서는 대체로 반영되었으나, **쟁점-05(예외 승인 영향 기기 범위 지정 UI)와 쟁점-02(field_feedback_access_audit 전용 조회)** 는 명시가 약합니다. `admin` 역할은 Cycle 2에서 승인되지 않았음에도 전 메뉴에 선행 가정되어 있습니다.

## 2. 결함 (총 12건)

| 번호 | 대상 | 결함 유형 | 내용 |
|---|---|---|---|
| D-1 | MENU-EVL-004 Bleed 후보 | FEAT 매핑 오류 | 참조 FEAT-EVL-004("혼동 행렬 보존기간 관리") — 실제는 **FEAT-EVL-005**("Bleed 수식 A 후보 산출")가 맞음. |
| D-2 | MENU-REL-007 폐기 관리 | FEAT 매핑 오류 | 참조 FEAT-REL-010("전처리 계약 모델 메타 고정") — 실제는 **FEAT-REL-009**("릴리스 롤백") 또는 FEAT-REL-008("배포 재현")이 맞음. |
| D-3 | MENU-SNP-005 격리 자료 초기 구성 | 이름·매핑 오류 | 쟁점-06 Y 경로는 "격리 저장소(isolation_repository)" 자료가 아니라 **"보류된 테스트 분할(hold-out split)"** 에서 발행함. 메뉴명이 `isolation-repository`와 혼동을 일으킴. FEAT-SNP-006(사용 이력)→**FEAT-SNP-007/008**(Golden 분리 bootstrap)로 교체 필요. |
| D-4 | MENU-REL-006 예외 승인 | FEAT 매핑 오류 | 참조 FEAT-REL-004(릴리스 활성화 승인) — 예외 승인 전담 기능은 **FEAT-REL-007**("예외 승인 (라벨맵 불일치)"). |
| D-5 | MENU-TRN-004·005·006 (멈춤·재개·중단) | IF 매핑 누락 | 영역 대표 `IF-학습-001~003`(학습 실행 start/get/cancel)만 참조. 실제 cycle 제어 API는 **IF-학습-010(pause)·011(resume)·012(abort)**. 쟁점-04 결정 미반영. |
| D-6 | MENU-TRN-003 자동 반복 상태 | IF 매핑 누락 | `IF-학습-010·011·012`(동작 API)만 참조. 상태 조회는 **IF-학습-013(목록)·014(상세)**. 쟁점-04 display_status 조회 경로 끊김. |
| D-7 | MENU-FDB-003·004·005·006 | IF 매핑 오류 | 대표 `IF-현장-001~003`(feeder→서버 수집 경로)을 반복. 실제 어드민 메뉴 호출 API는 **IF-현장-005(for-verification)·006(full-view)·007(blind-verifications)·008(retraining)·009(목록)**. 쟁점-02 분리 결정 반영 부족. |
| D-8 | MENU-REL-004·005·006 | IF 매핑 누락 | `IF-릴리스-001~003`(빌드 경로)만 참조. 실제는 **IF-릴리스-006(approvals)·007(activate)·008(internal activate)**. |
| D-9 | MENU-CFG-004 설정 롤백 | IF 매핑 누락 | `IF-설정-001~003`만 참조. 롤백 전용 **IF-설정-004** 미참조. |
| D-10 | MENU-CLS-004·006·007 (병합·영향 분석·병합 영향 상태) | IF 매핑 누락 | `IF-어드민-001~003`만 참조. 실제는 **IF-어드민-004(목록)·005(merge-impact)·006(assign)·007(state)**. |
| D-11 | MENU-RPT-002·003·004 (분기 리포트) | IF 매핑 누락 | `IF-어드민-001~003`만 참조. 실제 **IF-어드민-009**(quarterly). |
| D-12 | URL 경로 설계 | 안티패턴 | `/dashboard/overview/1~5`, `/ingestion/batches/1~4` 식의 **숫자 순번 세그먼트**가 20여 건. 메뉴 재배치 시 URL 깨짐·의미 소실. 하위 일부는 `/snapshots/golden/detail`처럼 의미 경로 사용 — 혼재되어 일관성 결함. |

보조 결함:
- MENU-QUA-005(자동 격리 규칙): IF-품질-002만 참조 → **IF-품질-009·010·011**(rules CRUD/execution) 누락. 쟁점-03 신규 엔티티 미반영.
- MENU-EVL-005(기기 재현 결과): IF-평가-001~003만 — **IF-평가-010·011**(기기 재현 API) 누락.
- MENU-EVL-007(문제 이미지 조사): IF-평가-001~003만 — **IF-어드민-008** 또는 **IF-평가-013**(interference/images) 누락.

## 3. 누락 (총 7건)

| 번호 | 쟁점 | 누락 내용 |
|---|---|---|
| M-1 | 쟁점-02 | `field_feedback_access_audit` 전용 조회 메뉴가 없음. MENU-SEC-004("최근 3일 접근 로그")가 유사하지만 FEAT-SEC-006 일반 "운영 로그 3일" 참조 — 현장 피드백 민감 열람 감사 전용임을 메뉴·비고에 명시 필요. |
| M-2 | 쟁점-05 | MENU-REL-006(예외 승인)에 **"영향 기기 범위(device_certification_ids) 지정"·"severity(info/warning/block)·fallback_mode·expires_at 입력"** UI 요소가 메뉴 설명에 없음. `exception_scope` JSON 전체 구조(쟁점-05 §9.5)와 메뉴 행이 연결되지 않음. |
| M-3 | 쟁점-04 | `display_status` 서버 계산 결과 표시(화면 문구) 존재 확인 필드가 메뉴 "비고"에 없음. Phase 3 UI 문구 결정이라 하더라도 화면이 서버 계산을 **표시한다**는 사실은 Phase 2 메뉴 설계 책임. |
| M-4 | 쟁점-06 | "창작자(added_by) ≠ 승인자(approved_by)" capability 분리를 메뉴 레벨 역할 흐름에 반영한 흔적 없음. MENU-SNP-003(큐레이션)과 MENU-SNP-004(발행)가 분리된 것은 양호하나, 필요_권한이 두 메뉴 모두 `admin;quality_owner`로 동일 — 분리 강제 안 됨. |
| M-5 | 쟁점-07 | `PATCH /admin-api/impact-reports/{id}/assign`(담당자 지정)·`.../state`(상태 변경) 액션을 명시한 메뉴 행이 없음. MENU-CLS-007("병합 영향 상태")에 액션 포함 여부 모호 — 설명이 "확인"만 다룸. |
| M-6 | GAP Top 10 | **MutationObserver 패치 폐기**(REQ-NF-006·FEAT-ADM-010) 선언이 메뉴 또는 비고에 없음. 재구성 지침은 FEAT-ADM-010이 담당하나 메뉴 커버리지(94개) 중 **FEAT-ADM-010을 참조하는 메뉴 0건** — 재구성 집행 책임이 메뉴와 묶이지 않음. |
| M-7 | 쟁점-03 | MENU-QUA-004("격리 일괄 승인")는 "해시·명시 ID·목록 참조 세 방식으로 승인합니다" 문구로 3모드를 언급하나, 각 모드별 입력 폼·`scope_hash_version=1`·`manifest_id` 선택 UI가 메뉴·비고에 명시 안 됨. 하위 전용 메뉴 분리 또는 비고 상세 보강 필요. |

## 4. 개선 (총 5건)

- **I-1 URL 안티패턴 교체**: `/overview/1` 등 숫자 순번을 `/overview/summary`, `/overview/active-releases`, `/overview/approvals-pending` 식 의미 경로로 교체. 혼재 해소.
- **I-2 화면_유형 분류 일관화**: `조회 / 목록 / 양식 / 상세 / 비교 / 요약` 6종이 섞여 있고 기준이 모호. 예: CFG 하위는 전부 "양식"이지만 "설정 버전 이력"(CFG-003)은 사실 "목록"에 가깝다. 분류 정의표를 비고 상단 또는 별도 문서에 고정.
- **I-3 `admin` 역할 선행 가정 제거**: Cycle 2는 `feedback_verifier`·`quality_owner` 두 역할만 승인. `admin` 사용은 Phase 2.5/3 이관 대상(쟁점-02·06 §9.9). 비고에 "`admin`은 잠정 명칭, 범용 역할 체계 Phase 2.5 확정 대기"로 명시.
- **I-4 쉬운 한국어 보강**: "Snapshot 생성"·"Golden Top-1"·"Bleed 후보"·"manifest"·"Gate" 등 영문 용어가 메뉴명/설명에 노출. 쉬운 한국어 지침(feedback_plain_korean)에 따라 "기준 묶음 만들기"·"Golden(평가용 사진 묶음) 전체 정답률"·"간섭 후보" 식 괄호 풀이 또는 대체.
- **I-5 FEAT-ADM-013(혼동 조사 단일 화면 흐름) 매핑**: MENU-EVL-007("문제 이미지 조사")의 관련_FEAT에 **FEAT-ADM-013** 추가. 현재 FEAT-ADM-004·005만 참조.

## 5. 매핑 교차 검증 (IF / FEAT / REQ)

### 5.1 IF 유효성
- 메뉴 CSV 참조 IF 전수(약 30개 고유 ID)는 ②에 **모두 실존** — 깨진 ID 없음.
- 그러나 **매핑 깊이**가 얕음: Cycle 2 신규 IF(IF-현장-005·006·007·009, IF-학습-010~014, IF-설정-004, IF-품질-008~011, IF-릴리스-006~007, IF-어드민-004~009) 중 **쟁점-04 cycles pause/resume/abort 3건만** 메뉴에 직접 매핑. 나머지는 영역 대표 3개 IF에 숨어 있어 Phase 3 구현자가 매뉴명↔API를 직접 역추적 불가.
- 커버된 세부 IF: IF-품질-007·008(개별·일괄 승인) ✓, IF-평가-008·009(bleed·release_gate) ✓, IF-운영-006·007·008·009 ✓.

### 5.2 FEAT 유효성
- 참조 FEAT 중 **의미 불일치 4건**: EVL-004·REL-007·SNP-005·REL-006(§2 D-1·D-2·D-3·D-4).
- **미참조 주요 FEAT**: FEAT-ADM-010(화면 재구성), FEAT-ADM-013(혼동 조사 단일 흐름), FEAT-EVL-005(Bleed 수식 A), FEAT-EVL-014(Bleed 수식 확정), FEAT-FDB-007(동의 상태), FEAT-FDB-008(동의 철회), FEAT-FDB-011(폐곡선), FEAT-REL-007(예외 승인), FEAT-REL-009(롤백), FEAT-REL-011(Bleed 제외 산출), FEAT-SNP-007·008(Golden bootstrap·분리 저장), FEAT-TRN-006(종료 정책), FEAT-TRN-008(Bleed 제외 학습 산출), FEAT-QUA-007·008·009·011·012(격리 재주입·일괄·규칙·tombstone·정화 후보).

### 5.3 REQ 유효성
- 참조 REQ 모두 ④에 실존 — 깨진 ID 없음.
- 주요 REQ 커버 OK: REQ-F-001·002·006·007·020·022·030·041·044·050·070·071·072·080·082·083·087·090·095·097, REQ-S-002·006·007·010·011, REQ-O-001·004·007·011·012·013, REQ-D-001·002·009·012.
- 커버 미흡: **REQ-F-005**(Lab-Field Delta) — MENU-RPT-002(분기 리포트)에 REQ-F-007·O-004만. REQ-F-005 미연결. **REQ-F-016**(전처리 계약) — MENU-EVL-006에만. 모델 메타 고정 조회 메뉴와 연결이 얕음. **REQ-F-074**(feeder 테스트 모드) — 어드민 메뉴에 등장할 성격은 아니나, 테스트 결과 수신 상태 메뉴와 연결 필요.

## 6. 쟁점 반영 체크리스트

| 쟁점 | 결정 요점 | 메뉴 반영 | 비고 |
|---|---|---|---|
| 02 | for-verification / full-view 분리, 역할 2개, 감사 로그 | **부분** | MENU-FDB-003·004 2개 메뉴로 분리 ✓. 그러나 IF 매핑 영역 대표로 뭉침(D-7). `field_feedback_access_audit` 전용 메뉴 없음(M-1). |
| 03 | 격리 일괄 승인 3모드 + 규칙 엔진 | **부분** | MENU-QUA-004 문구에 3모드 언급 ✓. MENU-QUA-005 "자동 격리 규칙" 존재 ✓. 그러나 IF-품질-008~011 매핑 얕음(M-7, 보조 결함). |
| 04 | cycle pause/resume/abort + display_status + 5상태 | **부분** | MENU-TRN-004·005·006 존재 ✓. 그러나 IF 매핑 역순(D-5), 상태 조회 IF-학습-013·014 미연결(D-6), display_status 명시 없음(M-3). |
| 05 | 예외 승인 UI + 영향 기기 범위, severity, applicability | **미흡** | MENU-REL-006 존재하나 "허용 범위" 표현만. device_cert·severity·fallback·expires 입력 UI 명시 없음(M-2). |
| 06 | 수동 큐레이션(기본) + hold-out bootstrap(엄격 조건) | **부분** | MENU-SNP-003 수동 큐레이션 ✓, MENU-SNP-005 bootstrap ✓. 그러나 메뉴명이 "격리 자료 초기 구성"으로 isolation과 혼동(D-3). 창작자-승인자 분리 없음(M-4). |
| 07 | 라벨 변경 영향 보고 조회·상태 변경 | **부분** | MENU-CLS-006·007, MENU-RPT-004 ✓. 그러나 담당자 지정·상태 변경 액션 UI 명시 없음(M-5), IF-어드민-006·007 미매핑(D-10). |
| GAP-UI | MutationObserver 폐기 명시 | **없음** | FEAT-ADM-010 참조 메뉴 0건(M-6). |

## 7. 종합 권고

1. **즉시 수정(치명·1주 이내)** — 결함 D-1·D-2·D-3·D-4(FEAT 참조 오류 4건, 메뉴 설명·연결이 Phase 3 구현을 오도할 수 있음) 수정.
2. **IF 매핑 재편(2주 이내)** — 영역 대표 3개 IF 패턴을 버리고, 각 메뉴가 호출하는 **실제 API IF**를 직접 참조하도록 재매핑. 특히 D-5·D-6·D-7·D-8·D-9·D-10·D-11.
3. **쟁점-05 메뉴 보강** — MENU-REL-006 메뉴 분리 또는 하위 상세 메뉴 1개 추가로 `exception_scope` 입력 필드 UI 책임을 명시(M-2).
4. **감사·관측 전용 메뉴 보강** — M-1(field_feedback_access_audit 전용), M-6(화면 재구성/MutationObserver 폐기 명시)을 비고 또는 별도 메뉴로 추가.
5. **URL 재설계** — I-1에 따라 숫자 세그먼트 전면 교체. Phase 3 UX 세부 이전에 Phase 2 메뉴 설계의 구조적 정합성 문제.
6. **역할 가정 재조정** — I-3에 따라 `admin` 사용을 비고에 "잠정"으로 표기하거나 `pipeline_read`·`training_read` 등 Cycle 1 API 권한 명세의 capability 이름으로 치환 검토.
7. **쉬운 한국어 2차 교정** — I-4 지침 적용.

---

**결론**: 메뉴 트리 구조는 건전하나, IF/FEAT 매핑이 "영역 대표 3개 반복" 패턴에 묶여 Phase 2 산출물로서의 추적 가치가 절반 수준에 머물러 있습니다. Cycle 2에서 승인된 신규 API(IF-현장-005·006·007, IF-학습-010~014, IF-설정-004, IF-품질-008~011, IF-릴리스-006·007, IF-어드민-004~009)의 매뉴 측 집행 책임을 명확히 묶는 것이 Phase 3 구현 가능성을 결정합니다.
