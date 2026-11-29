# V-1 모드 B — Step 3 보완 (Claude)

> 보완자: Claude · 검증 사이클: V-1 · 작성일: 2026-11-29
> 입력: `01_모드B_초안_claude.md` (Step 1) + `02_모드B_검토_codex.md` (Step 2)
> 목적: Codex 판정 수용·반박·보강 + 재집계

---

## 0. 서두: Step 1 초안의 중대한 오류 자인

**Step 1 초안 작성 시 Claude는 Phase 2 재작성본의 §4.8(평가 오케스트레이션·측정 보강), §4.9(라벨 변경 영향 및 집계 동결), §4.10(Feeder Golden 샘플링) 세 섹션을 충분히 읽지 않고 공백을 단정했다**. 이 세 섹션은 Phase 2 Cycle 1 재작성에서 Claude 검토 9/9 반영의 결과로 추가된 핵심 소절들이며, Step 1의 치명 5.1·6.1·7.2·9.2·10.1·10.2는 사실상 이 섹션들에서 이미 다뤄진 사항이다. 이는 작성자의 문서 확인 부주의이며, 본 보완에서 정정한다.

이 오류가 발생한 원인은 Phase 2 Cycle 1 Step 4(취합) 시점에 재작성본의 **샘플(§1·§2·§3 일부)**만 검증하고 §4 확장과 §6 보강을 재확인하지 않은 채 "9/9 반영 확인"으로 결론 지은 데 있다. 교훈: **재검증은 반영 위치 전수 검증**이어야 하며, 검토 당시 반영 주석(`(검토 번호: XX 반영)`)이 붙은 섹션은 특히 샘플이 아닌 **전문 확인**이 필요하다.

---

## 1. Codex 판정 재검증 (B.1~B.14)

Codex의 B.1~B.14 판정을 Claude가 수용/부분 반박/추가 보강으로 응답한다.

### 1.1 Codex 판정 수용 (DISPUTED 유지)

Phase 2 재작성본의 명시적 섹션을 Claude가 Step 1에서 놓친 항목. **치명에서 제거**:

| 번호 | Codex 판정 | Claude 응답 | Phase 2 근거 |
|---|---|---|---|
| **B.6 [치명 5.1]** 삭제 표본의 리포트 표시 | DISPUTED | **수용** — 치명 제거 | §4.9 "보고서에는 그 모집단 중 삭제 처리된 표본 수를 별도 주석으로 표시" + `metric_payload` + 모집단 범위 해시 동결 |
| **B.7 [치명 6.1]** config 네임스페이스 상호 독립 키 자동 merge | DISPUTED | **수용** — 치명 제거 | §6.5 "전체 namespace 발행을 거부하고 사용자가 재기반화하게 한다. 두 편집안을 병합하지 않는다" — 설계 **의도된 선택** |
| **B.9 [치명 7.2]** 이전 assignment·과거 snapshot 참조 | DISPUTED | **수용** — 치명 제거 | §4.9 "`dataset_snapshot_item.assignment_id`는 선택된 이력을 고정하므로 이후 라벨 변경이 과거 평가를 소급 수정하지 않는다" |
| **B.12 [치명 9.2]** 기기 예측 벡터 저장 위치 | DISPUTED | **수용** — 치명 제거 | §4.4에서 feeder가 `score_vector` 포함 송신, §3.4 `field_feedback_event.score_vector` 명시. 디바이스 재현 평가는 **field_feedback_event를 재사용**하는 설계 |
| **B.13 [치명 10.1]** 분기 리포트 생성기와 ledger 접근 | DISPUTED | **수용** — 치명 제거 | §1.1 evaluation-engine 책임 중 "분기 품질 보고서 생성기" 명시, §4.6 ledger 직접 입력 소스 명시 |
| **B.14 [치명 10.2]** 분모 불충분·값 부재 구분 | DISPUTED | **수용** — 치명 제거 | §2.4 `insufficient_support` + §4.6 `null + missing_reason`. 개념 분리는 설계에 있음. (`missing_reason` enum 격상은 [경미]로 남김) |

### 1.2 Codex 판정 부분 수용 + Claude 추가 의견

| 번호 | Codex 판정 | Claude 응답 |
|---|---|---|
| **B.10 [치명 8.1]** Golden V5·V6 교집합 부분 비교 | DISPUTED | **치명 → 경미로 격하**. Codex 주장대로 §4.2의 "동일 Golden·class_map 비교 제약"은 **의도된 무결성 경계**이고 "비교 금지"는 올바른 설계. 그러나 "Golden 업데이트 시 운영자가 영향을 가늠할 수 없다"는 운영 UX 공백은 여전히 존재하므로 **경미**로 등록(하향). 분기 리포트에 "Golden 버전 전환 요약" 소절 추가 제안. |
| **B.11 [치명 9.1]** 기기 조합 예외와 사용자 영향 조치 | DISPUTED | **치명 → 신규 11 (부분 공백)으로 흡수**. Codex 말대로 §6.6은 예외의 사용자 영향·완화 계획·대체 지원 범위를 필드로 요구함. 그러나 Claude의 요점은 **"이 필드 기록"과 "앱별 사용자 알림·업데이트 차단 집행"이 다르다**는 것이고, 이는 Codex가 신규 시나리오 11에서 다루는 "`exception_scope`의 API/UI 입력부터 feeder 적용까지의 집행 공백"과 사실상 동일. 통합하여 신규 11의 부분 공백으로 관리. |

### 1.3 Codex 판정 완전 수용 (CONFIRMED/PARTIAL 유지)

| 번호 | Codex 판정 | Claude 응답 | 보완 방향 |
|---|---|---|---|
| **B.2 [치명 2.1]** Bleed 제외 후 모델 라벨맵 변경 | CONFIRMED | 유지 | **Phase 2 보완 필수**. §4.3·§2.6은 제외 표식까지만 설계. 모델 아티팩트의 softmax 출력 차원·라벨맵 인덱스 보존 방식이 공백. 안전 기본값: 재학습·재변환(원본 차원 수정 금지). 운영 UX로 "제외 후 자동 재학습 트리거"를 §4.8 오케스트레이션에 추가 필요. |
| **B.4 [치명 3.2]** 반복 사이 데이터 대기 상태·타임아웃 | PARTIAL | 유지 | **Phase 2 보완 필수**. `auto_pretrain_cycle`에 상태 enum 없음. `waiting_for_data`, `exhausted_iterations`, `operator_aborted` 등 상태 enum 추가. §4.8 트리거 규칙에 "max_iterations 도달 또는 데이터 미수신 N일 → 안전 종료" 명시 필요. |
| **B.1 [치명 1.1]** 첫 릴리스 Golden 콜드 스타트 | PARTIAL | 유지 | **Phase 2 보완 필수**. §6.1·§2.4가 Golden 발행 승인 경로는 있으나 "첫 Golden 생성 트리거"·"최소 표본 기준"은 공백. 운영 가이드 필요: (a) "Golden 버전 없이 모델 릴리스 시도 → `evaluation_run.status=blocked` + 사유 `missing_golden_set_for_release_classes`" 자동 발생. (b) 첫 Golden 생성 UI 플로우 §2.4에 추가. |
| **B.3 [치명 3.1]** 격리 일괄 승인 범위 | PARTIAL | 유지 | **Phase 2 보완 필수**. §6.4의 "불변 범위 해시·건수·모델/평가 ID"라는 Codex 보완 방향에 동의. 신규 엔티티 또는 `approval_event.evidence_refs`에 "격리 이동 범위 명세"를 추가. UI UX는 Phase 3. |
| **B.5 [치명 4.1]** 블라인드 검증 서버 집행 | PARTIAL | 유지 | **Phase 2 보완 필수**. §2.7은 `blinded=true` 저장만. 필요: "`GET /admin-api/field-feedback/{event_id}/for-verification` 엔드포인트는 `predicted_class_version_id`와 `self_label_class_id`를 **응답에서 제외**한다. 검증 완료(`verified_class_version_id` 발행) 후에만 `/full-view` 엔드포인트가 두 필드를 반환한다"를 §2.7 Admin APIs에 명시. |
| **B.8 [치명 7.1]** 클래스 병합 승인 후 상태 전이 | PARTIAL | 유지 | **Phase 2 보완 필수**. §4.9는 "새 assignment + 과거 동결"까지. 공백: "merge 승인 이벤트 이후 기존 `active model_release`가 유지되는가, `revoked`되는가". Codex 보완 방향("명시적 후속 release 승인 전 유지, retire/revoke 조건은 별도 정책")에 동의. §4.9에 추가 문장 필요. |

---

## 2. Codex 신규 시나리오 11~14 평가

### 2.1 신규 11 — exception_scope 등록부터 feeder 적용까지

**Claude 평가: [치명] 후보로 등재.** Codex가 다룬 공백은 매우 실질적:

- `exception_scope`에 `device_certification_id` 범위를 허용하는지가 §6.6에서 **명시 없음**.
- 승인된 예외가 feeder 측에서 **실제 집행**(해당 기기에 앱 업데이트 차단, 또는 사용자에게 "이 기기에서는 모델 신뢰도가 낮습니다" 표시)되는 API 계약이 Phase 2에 없음.
- `ReleaseMeta.exception_scope` 저장 → feeder 조회 API → 사용자 알림 **집행 경로**가 데이터 레이어까지만 있고 디바이스 적용 레이어가 비어있음.

**보완 방향**:
- `ReleaseMeta`에 `exception_scope: JSON<{device_certification_ids[], class_version_ids[], expires_at, mitigation_plan_ref, user_notification_required: bool}>` 명시.
- feeder 측 신규 API `GET /api/v1/releases/{release_id}/applicability?device_cert_id=X` → `{applicable: bool, exception_notification: string|null, mitigation_ref: string|null}`.
- 사용자 알림 정책(강제 업데이트 vs. 배너)은 [Phase 3에서 확정]이나 **API 계약은 Phase 2 보완 범위**.

### 2.2 신규 12 — DB 장애 후 백업 복구와 멱등성

**Claude 평가: [경미] 등급으로 등재** (치명 아님, 설계 쟁점으로 Phase 2에 섹션 추가 권고).

- Codex 지적대로 DB 복구 시점과 OBJECT_ROOT 복구 시점이 다르면 정합성 공백 발생 가능.
- 그러나 이는 **운영·백업 정책**에 가깝고, 아키텍처 범위로는 "복구 후 대사(reconciliation) 절차"가 필요함을 명시하는 수준.
- **보완 방향**: Phase 2 §7 Out of Scope에 "DB와 OBJECT_ROOT의 복구 시점 일치는 운영 백업 정책이 다룸" 추가. 또는 §2.1에 "복구 후 `pipeline_run_ledger`와 OBJECT_ROOT의 해시 대사를 수행하는 `reconciliation_run` 엔티티"를 명시 (선택).

### 2.3 신규 13 — 동시 평가 요청

**Claude 평가: [통과]로 분류** (Codex 자체도 "데이터 덮어쓰기 결함이 확인된 것은 아니다"로 결론).

- §4.8은 평가를 `evaluation_run`으로 관리하고 "동일 학습·유형·Golden·설정의 중복 요청은 기존 평가를 반환"으로 명시.
- 자원 경합·큐 정책은 운영·구현 영역.
- **보완 방향 없음**. 분기 리포트에 "동시 평가 대기 큐 길이" 지표 추가는 선택.

### 2.4 신규 14 — feeder 구버전과 서버 config 계약

**Claude 평가: [경미] 등급으로 등재**.

- Codex 말대로 §2.2는 "불일치 quarantine"까지. **API capability negotiation**은 설계에 없음.
- feeder는 외부 단말이므로 **최소 지원 버전** 정책이 Phase 2 §1.2 디바이스 경계 소절에 추가되어야 함.
- **보완 방향**: §1.2 또는 §2.7에 "feeder API 버전은 릴리스 메타에 포함되며 서버가 최소 지원 버전 미만의 feeder 요청을 `426 upgrade_required`로 응답한다" 명시.

### 2.5 Codex 언급한 "대량 격리 조회 성능"

**Claude 평가: [경미]** (Codex 자체도 "현 문서만으로 성능 장애 확정 불가").

- 성능 설계는 Phase 3 영역. 다만 `isolation_image` 테이블의 예상 규모(수백만 건 가정 시 인덱싱·페이지 커서)는 §3.1에 한 줄 언급 권고.

---

## 3. Codex의 Step 1 품질 지적 반영

Codex가 §A에서 지적한 사항:

### 3.1 집계 수치 불일치 정정

- **원문 Step 1**: "[치명] 12건" (요약 표) vs. "[치명] 14건" (상세 목록) 불일치.
- **정정**: 실제 Step 1에서 열거한 치명은 1.1, 2.1, 3.1, 3.2, 4.1, 5.1, 6.1, 7.1, 7.2, 8.1, 9.1, 9.2, 10.1, 10.2 — **14건이 정확**. 요약 표의 "12건"은 오자였음. Step 4 취합에서 14로 확정.

### 3.2 "표준 10 시나리오 대체 불가" 수용

- Codex 지적: 검증 프레임워크 §2는 필수 시나리오 10개를 요구하며, 추가 시나리오는 보강이지 대체 아님.
- Claude 수용: Step 1의 10개 시나리오는 모두 다루었고 추가 11~14는 보강으로 Step 4에서 별도 관리.

### 3.3 "exception_scope 필드 존재와 UI 집행 구분"

- Codex 지적: Step 1이 "저장 필드"와 "실행 집행"을 혼동.
- Claude 수용: 이는 B.11·신규 11에서 Codex가 바르게 분리. Phase 2 아키텍처는 **저장 필드까지**, 집행 흐름은 신규 11에서 보완 대상.

### 3.4 Codex 신규 시나리오의 "운영 정책 vs. 설계 결함" 구분 수용

- Codex는 신규 12~14를 "설계 결함으로 단정하지 않고 조사 대기"로 분류. Claude 수용.

---

## 4. 재집계 (Step 1 → Step 3 보완 결과)

### 4.1 Step 1 → Step 3 치명 전환 요약

| 상태 | Step 1 | Step 3 결과 |
|---|---|---|
| **확정 치명 (CONFIRMED)** | 14건 (원 치명 번호) | **2건**: 2.1, 3.2 |
| **부분 공백 (PARTIAL)** | — | **5건**: 1.1, 3.1, 4.1, 7.1, **신규 11** |
| **치명 격하 (DISPUTED)** | — | **7건**: 5.1, 6.1, 7.2, 9.2, 10.1, 10.2, 8.1(→경미), 9.1(→신규 11 흡수) |

### 4.2 최종 치명 발견 (7건 — Phase 2 보완 사이클 필요)

| 번호 | 핵심 공백 | 보완 위치 |
|---|---|---|
| **2.1** | Bleed 제외 후 모델 아티팩트의 softmax 차원·라벨맵 처리 | §4.3 + §4.8 (재학습 자동 트리거) |
| **3.2** | `auto_pretrain_cycle` 상태 enum + 데이터 대기·타임아웃 정책 | §3.3 + §4.8 |
| **1.1** | 첫 릴리스 Golden 콜드 스타트 (초기 발행 트리거·최소 표본) | §2.4 + §6.1 |
| **3.1** | 격리 일괄 승인의 "불변 범위 해시" 식별자 | §6.4 + §3.1 |
| **4.1** | 블라인드 검증의 서버 측 필드 비노출 집행 | §2.7 Admin APIs |
| **7.1** | 클래스 병합 후 active release의 유지·revoke 조건 | §4.9 (신규 문장) |
| **신규 11** | exception_scope의 feeder 집행 API 계약 | §2.7 + `ReleaseMeta.exception_scope` 필드 명시 |

### 4.3 경미 발견 재집계 (9건 → 11건)

Codex 유지 7건 + 하향 2건 + 신규 2건:
- **유지**: 1.2, 2.2, 4.2, 5.2, 6.2, 8.2, 9.3
- **하향 (통과 근접)**: 3.3, 10.3
- **치명→경미 하향**: 8.1 (Golden 교집합 비교 — 운영 UX 공백, 치명 아님)
- **신규 경미**: 12 (DB 백업 복구 대사), 14 (feeder API capability negotiation), 15 (격리 저장소 규모 성능 언급)

### 4.4 통과 재집계

- 원 Step 1 통과: 1.3, 2.3, 3.4, 4.3, 5.3, 6.3, 7.3, 8.3 (8건)
- 신규 통과: **신규 13** (동시 평가 요청)
- 전환 (치명→통과): B.6 (5.1), B.7 (6.1), B.9 (7.2), B.12 (9.2), B.13 (10.1), B.14 (10.2) 등 Codex가 DISPUTED로 Phase 2에서 답을 찾은 경우 — 이들은 **Claude의 오독에 의한 거짓 치명**이었고 실제로는 설계가 처리함. 통과 전환.

**최종 분류** (초안+보완 통합):

| 등급 | 건수 | 비고 |
|---|---|---|
| **[치명]** | **7건** | 1.1, 2.1, 3.1, 3.2, 4.1, 7.1, 신규 11 — Phase 2 보완 사이클에서 반영 |
| **[경미]** | **11건** | 1.2, 2.2, 4.2, 5.2, 6.2, 8.1(하향), 8.2, 9.3, 신규 12, 신규 14, 신규 15 |
| **[통과]** | **15건** | 원 통과 8 + 신규 13 + DISPUTED 전환 6 |

---

## 5. Step 4 취합 담당자에게 전달

### 5.1 핵심 메시지

- **Phase 3 진입 전 Phase 2 보완 사이클 필요**: 치명 7건이 모두 Phase 2 아키텍처 범위에서 보완 가능. Phase 1 수정은 불필요.
- **Phase 2 Cycle 2 (짝수 사이클)**: AGENTS.md §4 기준 Author=Claude, Reviewer=Codex. 범위는 치명 7건 반영 + 경미 11건 중 정리 가능한 항목.
- **사용자 결정 필요 사항**:
  - Phase 2 Cycle 2 즉시 시작 vs. 추가 검증 모드 수행 후 시작
  - 경미 11건 전부 반영 vs. 선별 반영 (어느 것이 필수인가)

### 5.2 공정성 선언

Codex 검토가 Claude Step 1 오류 8건을 정확히 식별했다. 이는 검증 사이클의 **상호 교차 점검**이 실제 작동함을 보여준다. Step 3에서 Claude가 오류를 투명하게 인정한 것 역시 설계 공정성의 일부다.

### 5.3 다음 선택지 요약 (Step 4가 사용자에게 제시할 예정)

- (A) **Phase 2 Cycle 2 즉시 시작** — Claude 초안 → Codex 검토 → Claude 재작성 → Codex 취합. 치명 7건 보완.
- (B) **V-2 검증 사이클 선행** — 모드 A(교차 정합성) 또는 C(반사실)로 추가 공백 탐색 후 Cycle 2.
- (C) **치명 일부만 Cycle 2에서, 나머지는 Cycle 3에서** — 우선순위 분할.
- (D) **Phase 1 수정 사이클 포함 여부** — 본 Step 3에서는 Phase 1 수정 불필요로 판정. 반대 의견 시 지정.
