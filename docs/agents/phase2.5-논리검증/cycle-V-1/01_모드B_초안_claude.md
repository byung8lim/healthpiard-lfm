# V-1 모드 B — 시나리오 워크스루 초안 (Claude)

> 작성자: Claude · 검증 사이클: V-1 · 작성일: 2026-11-29
> 범위: 모드 B 전체 — 10개 시나리오를 Phase 2 §2 플로우에 매핑하며 데이터·상태 흐름을 추적
> 참조 문서: `docs/agents/phase1-기능목표/cycle-01/03_재작성_codex.md`, `docs/agents/phase2-아키텍처/cycle-01/03_재작성_codex.md`
> 발견 등급: **[치명]** = 설계 수정 필요 / **[경미]** = 명시·주석 보강 / **[통과]** = 설계가 시나리오를 처리

---

## 서문

각 시나리오는 "현실에서 어떻게 돌아가야 하는가"를 설정하고, Phase 2의 컴포넌트·스키마·상태 전이가 이를 실제로 처리하는지 **단계별 데이터 변화**로 추적한다. "통과"로 결론 내려도 판정 근거를 명시한다. 구체 수치는 Phase 1 재작성본 §1의 기본값/제안값을 따른다.

---

## 시나리오 1 — 신규 음식 클래스 등록부터 첫 릴리스까지

**설정**: 운영자가 "김치찌개" 클래스를 신설. feeder 배치 로더로 이미지 30장 수집. 모두 품질 통과 후 첫 학습·평가·릴리스까지.

**추적**:
1. **클래스 등록**: 운영자 UI → `POST /admin-api/classes` → `food_class{class_id, lifecycle_state=draft}` + `food_class_version{version_no=1, change_type=create, approval_event_id=NULL}` 생성. 승인 전이므로 `approval_event_id`는 NULL이며 `lifecycle_state=draft`.
2. **클래스 활성화 승인**: 운영자 승인 → `approval_event{approval_type=class, decision=approve}` → `food_class_version.approval_event_id` 연결 + `food_class.lifecycle_state=active` 전이.
3. **배치 수집**: `POST /admin-api/ingests/batches {source_ref: ".../kimchi-stew/", class_id, item_manifest[30]}` → 30건 `image_object` + 30건 `pipeline_run_ledger`(Loading 전이).
4. **Processing**: 품질 워커가 각 이미지에 대해 `image_quality{decision=accepted}` 생성, `class_assignment{label_source=operator, approval_event_id=<class승인ID>, valid_from=now, valid_to=NULL}` 발행.
5. **Snapshot 생성**: `POST /admin-api/snapshots {class_ids=[김치찌개], ..., config_version_id, preprocess_contract_id}` → `dataset_snapshot{state=frozen}` + 30개 `dataset_snapshot_item`(split=train/val/test).
6. **Training**: `POST /admin-api/training-runs` → `training_run{cycle_id=NULL, iteration_no=1, config_version_bound_at=now()}`.
7. **Evaluation 오케스트레이션**: training_run `succeeded` → Golden 평가·TFLite 변환 검증·전처리 계약 자동 트리거(3개 `evaluation_run`).
8. **Release**: Gate 통과 시 `model_release{status=candidate}` 생성 → 운영자 승인 → `status=active`.

**발견**:

- **[치명 1.1]** 시나리오 5에서 `golden_set_version`이 **존재하지 않는 첫 릴리스**의 Golden 평가가 어떻게 가능한가? Phase 2 §4.1은 `evaluate_golden(..., golden_version_id, ...)`를 요구하는데, 첫 릴리스는 Golden Set이 **아직 승인·발행되지 않은** 시점일 수 있다. 콜드 스타트 문제.
  - 설계 의도: Golden 최초 발행이 어느 단계에서 발생하는가? Phase 2 §2.4에 "Golden 후보 생성은 별도 권한·절차로 운영한다"고만 있고 **첫 Golden 생성 트리거**가 명시되지 않음.
  - 결과: 단일 클래스 "김치찌개"로 **릴리스를 할 수 있는가, 없는가** 자체가 모호.

- **[경미 1.2]** 시나리오 5에서 "클래스 수 1개"가 Phase 1 `release.min_class_count=2` 기본값에 **미달**. 이 경우 Release Gate가 어떻게 응답하는지(차단 메시지·대체 흐름)가 §2.6에 명시되지 않음.

- **[통과 1.3]** 승인 경계 흐름(§2.2~§2.6): `approval_event_id`가 FK로 모든 결정에 연결되는 구조는 깨끗.

---

## 시나리오 2 — 유사 클래스 2개 추가 → Bleed 후보 → 제외 → 릴리스

**설정**: "김치찌개"(기존 활성)에 "된장찌개"·"부대찌개" 2개 추가. 3-클래스 통합 학습. Bleed 수식 A로 "부대찌개"가 후보가 됨. 운영자가 "부대찌개"를 제외 승인하고 "김치찌개+된장찌개" 2-클래스 릴리스.

**추적**:
1. 두 신규 클래스 등록 → 승인 → 각 30장 수집.
2. Snapshot: 3-클래스 90장 → frozen.
3. Training → succeeded → evaluation_run 자동 트리거(Golden·TFLite·계약).
4. Golden 평가 성공 → `evaluation_run{type=bleed}` 자동 트리거.
5. Bleed 수식 A: `bleed_candidate` 테이블에 "부대찌개" 후보 1건 (`score_f=0.22, contributing_classes=[김치찌개:12%, 된장찌개:14%]`).
6. 운영자가 "부대찌개 제외" 결정: `approval_event{approval_type=exception, subject_id=release_candidate_id, decision=approve}` + `bleed_candidate.operator_decision=exclude` + `release_approval.exception_scope={exception_class_ids: [부대찌개]}`.
7. release-builder가 "부대찌개" 제외된 2-클래스 라벨맵으로 재패키징.
8. Release Gate 재검증: `release.goldenset.coverage_mismatch` 체크 — Golden Set은 3-클래스를 포함 vs. 라벨맵은 2-클래스.

**발견**:

- **[치명 2.1]** 시나리오 6의 "부대찌개 제외" 후, **라벨맵이 바뀐** 모델은 training_run의 **원본 모델**과 **다른 class_map_hash**를 갖는다. 그러나 Phase 2 §2.6은 "라벨맵 해시가 model_meta와 release_meta에 고정"이라고만 하고, **기존 training_run을 재사용하면서 라벨맵만 바꿀 수 있는가** 명시 없음.
  - 두 가지 해석:
    - (a) 재학습 필요 → 사이클이 길어짐. 사용자 "자동 제외"의 효용이 반감.
    - (b) label_map만 교체 가능 → 그러나 모델 내부 softmax 출력이 3개 클래스를 가리키는데 라벨맵만 2개로 매핑하면 **0.22 점수의 부대찌개 예측이 "최고 점수 중 하나"로 남을 때 어떻게 처리**하나?
  - 결과: 모델 결과 처리(softmax reranking vs. index pruning)의 설계가 비어있음.

- **[경미 2.2]** `release.goldenset.coverage_mismatch` 플래그가 "Golden에만 있고 라벨맵에 없는 클래스"에 반응 — 이 경우 정상 운영 중 "부대찌개"가 Golden에는 있고 릴리스엔 없으므로 플래그 발생. Phase 2 §6.6의 "예외 승인" 경로를 거치는 흐름은 일관되나, 분기 리포트에 "지난 분기 부대찌개 샘플 N건 미평가"가 어떻게 자동 표시되는지 §4.6에 명시 필요.

- **[통과 2.3]** `bleed_candidate` → `approval_event` → `release_approval.exception_scope`로 **승인 경계의 자동 집행**은 잘 이어짐.

---

## 시나리오 3 — 사전학습 3회 반복 (목표 미달 → 격리 → 안정화)

**설정**: "된장찌개" 클래스 Golden Top-1=65%로 목표 80% 미달. 자동 사전학습 루프 (`pretrain.loop.max_iterations=3`) 돌림.

**추적**:
1. **반복 1 (iteration_no=1)**: `auto_pretrain_cycle{target_classes=[된장찌개], quality_target=0.80, max_iterations=3}` 생성 → `training_run{cycle_id, iteration_no=1}` → Golden 평가 65% → 품질 Gate 실패 → `auto_orchestrator`가 자동 pruning 분석(어떤 이미지가 loss 높은가) → 격리 후보 15장 생성.
2. 운영자 **일괄 격리 승인**: `isolation.auto_move_enabled=true`일 때 자동 집행 vs. false일 때 승인 대기. Phase 1에서 기본 `false` + `admin_approval_required`로 설정됨. 운영자가 15건 일괄 승인 → 15 `isolation_image` 레코드.
3. 새 Loading: 추가 디렉토리 로드 요청 → 신규 30장 수집 → Processing 통과.
4. **반복 2 (iteration_no=2)**: 새 `snapshot_id`(격리 15장 제외, 신규 30장 포함) → `training_run{cycle_id=<동일>, iteration_no=2, parent_run_id=<iter1 run>}` → Golden 72%.
5. **반복 3 (iteration_no=3)**: 추가 격리 2장 → 새 snapshot → training_run{iteration_no=3} → Golden 83%. 목표 달성 → `auto_pretrain_cycle.termination_reason=quality_reached`.

**발견**:

- **[치명 3.1]** 시나리오 2에서 "운영자가 15건 일괄 승인"의 **UX 설계가 비어있다**. 15장을 하나하나 보고 승인하는가, 요약 통계만 보고 일괄 승인하는가? Phase 2 §6.4는 "격리 저장소 이동은 매 이동 또는 명시적으로 승인된 일괄 작업에 대한 운영자 승인을 필수로 한다"고만 하고, **일괄 승인의 범위 식별자**가 명시되지 않음.
  - 플랫폼 비전상 "자동 품질 개선 루프"가 핵심인데, 운영자가 매번 수십~수백 장 격리를 일일이 승인하면 루프가 **수동 루프**가 된다. 일괄 승인 범위를 어떻게 정의하는가(예: "이 training_run의 loss top-K", "이 Golden 평가의 FP 전파 상위 N개")가 결정되어야 Phase 5 "격리 안정화 반복 번호" 지표가 의미 있게 작동.

- **[치명 3.2]** 시나리오 3에서 "새 Loading"이 **운영자 수동 트리거**로 발생하는 경우가 많다 (현실에서 추가 데이터 디렉토리 확보에 시간 소요). Phase 1 P5의 "최대 반복 3회 자동 반복"은 **반복 사이 데이터 수집 대기시간**을 어떻게 다루는가?
  - cycle의 상태가 "running"으로 계속 머무는가, "waiting_for_data"같은 중간 상태가 있는가?
  - `auto_pretrain_cycle.state`가 Phase 2 §3.3에 enum으로 명시되지 않음 (`termination_reason`만 존재).
  - 운영자가 수일간 데이터 못 올리면 cycle이 timeout 되는가, 무한 대기인가?

- **[경미 3.3]** 격리 안정화 반복 번호 지표(Phase 1 §1 P5 "격리 안정화 반복 번호")는 "연속 반복에서 격리 집합이 변경되지 않은 반복 번호"인데, 반복 1→2에서 격리 15장 추가, 2→3에서 2장 추가, 3→? (반복 끝). 시나리오에서 **"안정화 반복 번호"가 추출되지 않는** 종결(목표 도달로 종료). 이 경우 지표 값은 `null` 또는 `not_reached`인가? §4.6 분기 리포트에서 이 경우를 어떻게 다루는지 명시 필요.

- **[통과 3.4]** `auto_pretrain_cycle` + `training_run.iteration_no`로 반복 궤적 쿼리가 단순화됨은 확인.

---

## 시나리오 4 — 현장 테스트 100건 → 블라인드 검증 → 20건 disagree

**설정**: 릴리스 활성화 후 2주간 feeder 테스트 모드로 100건 수집. Golden 재현 60건 + 사용자 촬영 40건. 운영자 블라인드 검증 결과 20건 disagree.

**추적**:
1. `release_id=X` 활성화 → feeder가 Golden 바이트 subset 다운로드 + 사용자 자발 촬영 수용.
2. 각 테스트 이벤트: `field_feedback_event{release_id, installation_token_hash, device_certification_id, contract_hash, input_sha256, predicted_class, score_vector, self_label_class_id, retention_state=held}`.
3. 수집 완료 후 운영자 일괄 조회 `GET /admin-api/field-feedback?release_id=X&status=awaiting_verification`.
4. 블라인드 검증: 운영자가 모델 예측·self-label을 가린 상태에서 2차 라벨 기록 → `field_feedback_verification{event_id, verifier_id, verified_class_version_id, decision=agree|disagree, blinded=true}`.
5. 20건 disagree 중 10건은 "예측·self-label 모두 틀림"(verified 완전 다름), 10건은 "self-label 맞고 예측 틀림"(bleed 신호).
6. `confusion_matrix_entry` scope=`field`로 누적.
7. 분기 리포트에서 Lab–Field Delta 자동 계산.

**발견**:

- **[치명 4.1]** 시나리오 4의 블라인드 검증에서, 운영자가 **원본 이미지는 봐야** 라벨을 판단할 수 있는데, **동시에 모델 예측과 self-label은 숨겨야** 한다. 이 UI 요구가 Phase 2 §1 admin-web 책임에 명시적이지 않다. `field_feedback_verification.blinded=true`는 상태 플래그만 저장하고, **실제 숨김이 어떻게 집행되는지** (서버가 응답에서 가리는지, 프런트가 가리는지) 설계가 비어있음.
  - 서버가 안 가리면 프런트 코드로만 숨기는 구조가 되어 개발자/운영자가 Chrome DevTools로 쉽게 볼 수 있음 → 블라인드 유효성 없음.
  - 서버가 두 엔드포인트(blinded view vs. full view)를 분리하거나, blinded 상태에서는 `predicted_class_version_id`를 응답에 포함하지 않는 설계 원칙이 필요.

- **[경미 4.2]** Golden 재현 60건 vs. 사용자 자발 촬영 40건이 **Lab–Field Delta 계산 분모**에 **섞이는지 분리되는지** §4.1·§4.6에 명시 없음. Phase 1은 "재현 가능한 정답 라벨이 확보된 현장 표본만 포함"이라고만 하므로 Golden 재현은 당연 포함, 사용자 촬영은 블라인드 검증 통과 시 포함. 그러나 "Golden 재현 결과"와 "자발 촬영 결과"를 **별도 Delta로 보고**해야 Agreement vs. Delta가 혼동되지 않는다.

- **[통과 4.3]** `field_feedback_event` + `field_feedback_verification` 2단계 구조는 self-label과 정답의 분리가 깨끗.

---

## 시나리오 5 — 사용자 삭제 요청 → tombstone → 과거 분기 리포트 수치

**설정**: 분기 리포트 생성 후 1개월 지남. 사용자가 자신의 feeder 이미지 15장 삭제 요청. 삭제 처리 후 이전 분기 리포트의 수치가 어떻게 보이는가.

**추적**:
1. 운영자가 15건 `field_feedback_event.installation_token_hash=X` 조회 → 삭제 승인.
2. 각 이벤트: `field_feedback_tombstone{tombstone_id, original_object_key_hash, deleted_at, deleted_by, legal_basis_ref, consent_withdrawal_ref, backup_purged_at}` 생성 → `field_feedback_event.object_key=NULL`, `tombstone_ref=<FK>`, `retention_state=deleted`.
3. OBJECT_ROOT의 바이너리 삭제 작업 큐잉 → 완료 후 `backup_purged_at` 업데이트.
4. 15건 중 8건이 이전 분기 리포트의 Lab–Field Delta 계산에 사용됨.
5. 이전 분기 리포트 UI 열람: `quarterly_report.metric_payload`는 **당시 수치 동결** (Phase 2 §3.4 집계 불변 원칙) → Delta 값 변화 없음.
6. 그러나 "이 집계의 8건이 이후 삭제됨" 표시가 분기 리포트 뷰에 노출되어야 함.

**발견**:

- **[치명 5.1]** 시나리오 6의 "집계의 8건이 삭제됨 표시"의 **데이터 쿼리 경로**가 모호. `quarterly_report.metric_payload`는 JSON이고 당시 집계값만 저장. 각 수치의 원천 event_id들을 어떻게 역추적하여 삭제 여부를 조회하는가?
  - 옵션 A: `quarterly_report`가 집계 생성 시 **원천 event_id 리스트**도 저장(용량 증가).
  - 옵션 B: 분기 리포트 뷰가 **런타임에 다시 쿼리**하여 tombstone 매핑 (느림·일관성 문제).
  - 옵션 C: 별도 `quarterly_report_source_ref{report_id, event_id}` 테이블.
  - Phase 2가 선택을 하지 않음 → 구현자가 임의 결정하면 감사 가능성과 성능 trade-off가 설계 밖에서 결정됨.

- **[경미 5.2]** `consent_withdrawal_ref`는 FK인가 자유 문자열인가 Phase 2에서 모호. 법무가 정의한 "동의 철회 번호"를 받는 외부 참조라면 string, 내부 엔티티라면 FK가 필요. §3.4에 명시 필요.

- **[통과 5.3]** `field_feedback_tombstone` + `tombstone_ref` + `retention_state` 3중 분리로 "바이너리 삭제 vs. 이벤트 메타 vs. 집계값"이 깨끗하게 분리.

---

## 시나리오 6 — 관리자 2명 동시 config 수정

**설정**: 운영자 A가 `release.min_top1=0.82`로 수정. 운영자 B가 거의 동시에 `release.min_top3=0.75`로 수정. 두 변경 모두 `release.*` 네임스페이스.

**추적**:
1. 운영자 A: `GET /admin-api/config/release` → `base_version_id=V100` 응답.
2. 운영자 B: 같은 `base_version_id=V100` 응답.
3. 운영자 A가 먼저 `PUT /admin-api/config/release {base_version_id: V100, entries: [{key: min_top1, value: 0.82}]}` → 성공 → `dynamic_config_version{version_no=V101, namespace=release}` 발행.
4. 운영자 B가 `PUT /admin-api/config/release {base_version_id: V100, entries: [{key: min_top3, value: 0.75}]}` → 낙관적 잠금 충돌 → `409 version_conflict` → 운영자 B에게 "새 버전(V101) 기준으로 재편집하세요" 응답.

**발견**:

- **[치명 6.1]** 시나리오 4의 "운영자 B 재편집" 흐름이 **원자성을 보장하지만 사용자 경험이 좋지 않다**. 운영자 B의 의도는 `min_top3=0.75`이고 A의 변경(`min_top1=0.82`)과 **상호 독립** 설정. 그러나 네임스페이스 원자 발행 설계로 B의 변경이 거부됨. 두 변경을 자동 merge할 수 있는 시나리오임에도 설계가 **거부**를 기본으로 함.
  - Phase 1 [권장-1] "네임스페이스 트랜잭션 원자성"은 **일관성 보장이 목적**이지 **상호 독립 키의 동시 변경 차단이 목적이 아니었다**.
  - 현재 설계는 "네임스페이스 전체 발행"이라 B의 request body에 min_top1 값이 없으면 어떻게 되는가? 누락된 키는 이전 값을 유지하는가(기본 동작), 아니면 명시적으로 모든 키를 전송해야 하는가? 두 해석이 가능.
  - 해결 방향: "네임스페이스 발행이지만 변경된 키만 명시(delta API)" + "A와 B의 변경이 서로 다른 키이면 서버가 자동 merge 시도, 실패 시 거부"로 재설계 필요.

- **[경미 6.2]** `409 version_conflict` 응답에 **A의 변경 사항**이 포함되는가 안 되는가 명시 없음. 포함되면 B가 "A는 X를 바꿨구나, 내 변경과 충돌 없네"로 빠른 재제출 가능. 미포함 시 추가 요청.

- **[통과 6.3]** 트랜잭션 원자성·롤백 경로는 §2.8·§6.5에서 분명히 설계됨.

---

## 시나리오 7 — 클래스 A를 클래스 B로 병합 → 활성 릴리스 3개 영향

**설정**: "참치김밥"과 "참치마요김밥"을 하나(통합 "참치김밥")로 병합. 운영자가 결정. 현재 3개 활성 릴리스가 두 클래스를 포함.

**추적**:
1. 운영자: `POST /admin-api/classes/merge {source_class_ids: [참치김밥_old, 참치마요김밥], target_name: "참치김밥"}` → 새 `food_class_version{change_type=merge, parent_class_ids: [...]}` 생성 (승인 대기).
2. `label_change_impact_report` 자동 생성 — 영향받는 `active` 릴리스 3개 조회.
3. 운영자가 영향 보고서 검토 후 승인.
4. 승인 시 어떤 일이 일어나야 하는가?
   - (a) 기존 active 릴리스는 그대로 두고 신규 라벨맵에 반영 → 향후 release만 영향.
   - (b) 기존 active 릴리스도 revoke → 신규 release 필요.
5. `class_assignment`는? 기존 2개 class_version을 참조하는 assignment들이 새 class_version으로 **자동 재매핑**되어야 하는가?
6. 과거 평가(`confusion_matrix_entry`)에서 두 클래스 간 혼동이 있었다면 집계 재계산 필요?

**발견**:

- **[치명 7.1]** 시나리오 4~5의 **"클래스 병합 승인 후 실제 어떤 상태 전이가 일어나는지"** 설계가 완전히 비어있다. `label_change_impact_report`는 **보고서만 생성**하고 "승인 없이 릴리스나 동결된 평가 자료를 변경하지 않는다"고 하지만 **승인 후에도 변경하지 않는다**면 병합의 의미가 없음. 역으로 **승인 후 변경한다면** 어떤 데이터가 바뀌고 어떤 데이터가 동결되는지 정책이 필요.
  - 집계 불변 원칙(시나리오 5 [통과])에 따라 과거 `confusion_matrix_entry`는 동결되어야 하지만, 그러면 과거 Bleed 분석이 오래된 class_version을 참조하여 **새 Bleed 계산**이 과거 데이터와 섞이지 않게 해야 함.
  - `class_assignment`가 이전 class_version을 참조한 채로 남는가 (이력 보존), 새 class_version을 가리키는 새 assignment가 발행되는가 ("재매핑")?
  - 플랫폼 비전에서 "클래스 병합"은 자주 발생할 운영 작업인데, 이 단계가 일관된 설계 없이 Phase 3에 들어가면 **구현자 재량으로 결정**되고 되돌리기 어려워짐.

- **[치명 7.2]** 7.1의 자연스러운 설계는 "병합 시점에 **신규 class_version 발행 + 신규 class_assignment 발행**(이전 assignment의 valid_to 채움)"이지만, 그러면 **과거 snapshot의 `assignment_id` FK**는 **옛 assignment를 가리킨 채로 남아** 과거 학습 재현 가능성은 유지되나, **신규 학습부터는 새 class_version 기준으로 돌아간다**. 이 이원화가 Phase 2에 **명시**되어 있지 않아 분석 시 혼동 가능.

- **[통과 7.3]** `label_change_impact_report` 엔티티가 영향 분석의 **기록 자리**를 제공하는 것은 올바른 설계.

---

## 시나리오 8 — Golden Set 버전 업데이트 → 과거 릴리스 비교

**설정**: 현재 활성 Golden V5로 릴리스 R1~R5 평가됨. V6 발행(일부 클래스 표본 추가·일부 제거). V6로 R1~R5 재평가 후 과거 수치와 비교 원함.

**추적**:
1. 운영자: `POST /admin-api/golden-sets/versions {candidate_item_ids, reason}` → `golden_set_version{version_no=6, state=candidate, approval_event_id=NULL}`.
2. 운영자 승인 → `state=approved`, `approval_event_id` 연결.
3. V6로 R1~R5 재평가: 각 릴리스마다 `evaluation_run{evaluation_type=golden, config_version_id}` 생성 → `confusion_matrix_entry{scope=release, evaluation_id, ...}` 신규 생성.
4. 운영자 UI: `GET /admin-api/releases/R1/evaluations?golden_version_id=V5,V6` → V5 결과와 V6 결과 side-by-side 조회.
5. Phase 2 §4.2 "릴리스 비교는 Golden 버전과 클래스맵 해시가 같은 실행만 비교한다"에 따라 V5-R1 vs. V6-R1 **비교 금지**. 운영자는 "다른 Golden 버전이라 직접 비교 못 함"을 봄.

**발견**:

- **[치명 8.1]** 시나리오 5의 "직접 비교 금지"는 Phase 2 설계가 **엄격**하기 때문이지만, 운영자 입장에서 "Golden 업데이트 후 과거 릴리스가 어떻게 변했나"를 궁금해 하는 것은 **합법적 질문**. 완전 차단 대신 **클래스 교집합 기준의 부분 비교** 뷰가 있어야 운영자가 사용 가능.
  - 예: V5∩V6 공통 클래스·공통 이미지(byte_hash 동일)에 대한 지표는 **해당 교집합 분모를 표시하면서** 비교 가능해야 함.
  - Phase 2 §4.2에 이 교집합 비교의 **근거 쿼리**와 UI 책임이 비어있음.
  - **운영자가 Golden 업데이트의 영향을 평가할 유일한 방법**이 설계에서 차단되면 Golden 업데이트가 **운영상 어려워짐** → 플랫폼 비전의 "지속적 품질 개선"이 약화.

- **[경미 8.2]** V6 발행 시 "V5를 자동 retire 하는가, V5·V6 둘 다 approved 유지하는가" §3.2에 모호. `golden_set_version.state=retired`는 수동 운영이면 무방하나, 자동이면 "retire 트리거"가 명시 필요.

- **[통과 8.3]** `golden_set_version`과 `evaluation_run`의 FK로 과거 평가 재현은 깨끗.

---

## 시나리오 9 — 디바이스 재현 Agreement 93% → 자동 차단

**설정**: 릴리스 R6 후보, Galaxy S23 Android 14 NNAPI delegate에서 Agreement 93%(초기 목표 95% 미만). 다른 7개 조합은 95% 이상.

**추적**:
1. `evaluation_run{evaluation_type=device}` 생성. feeder 테스트 모드가 각 인증 조합에서 Golden 재현 수행 → 결과 수집.
2. S23/NNAPI 조합: Golden 100건 중 93건 일치, 7건 서버 참조 결과와 다름.
3. `release_meta.gate_flags.device_agreement_below_threshold=true`, `device_results: {certification_id_a: 0.97, ..., s23_nnapi: 0.93, ...}`.
4. Release Gate: `release_builder`가 `device_agreement_below_threshold=true`를 보고 **자동 차단** → `model_release.status=blocked`.
5. 운영자 조회: 어떤 Golden 이미지가 S23/NNAPI에서 틀렸는가 drill-down.
6. 선택지:
   - (a) 운영자가 예외 승인: 해당 조합 **제외** → `device_certification_matrix`의 S23/NNAPI를 `deprecated`로 → `release_meta.device_matrix_version` 업데이트 → Gate 재평가 → 활성화.
   - (b) 재학습·전처리 계약 수정 → 신규 모델 → 재평가.

**발견**:

- **[치명 9.1]** 시나리오 6(a)의 "조합 제외 예외"가 §6.6에서 "임시 예외가 가능한 것은 특정 인증 기기 조합의 수치 차이처럼 Golden 점수·라벨맵을 훼손하지 않는 항목에 한하며"에 명시되어 있지만, 실제 **"S23/NNAPI 사용자의 추론 정확도가 93%로 낮다"는 사실은 분명 사용자 영향**을 미친다. "Golden 훼손 아님"과 "사용자 영향 있음"이 상호배타적 범주가 아닌데 Phase 2는 이를 하나로 묶음.
  - 결과: 운영자가 **쉽게 예외 승인**할 수 있는 설계(사용자 영향 큼) vs. Phase 1 P1의 **격차 측정 축이 침식**되는 위험 공존.
  - 해결 방향: "조합 제외 시 **해당 조합 사용자에게 알림·앱 업데이트 차단** 등의 시정 조치"가 예외 승인의 **의무 요건**이 되어야. §6.6에 이 조건 추가 필요.

- **[치명 9.2]** 시나리오 5의 "운영자 drill-down"에서, S23/NNAPI 테스트 결과의 **원본 입력(Golden 바이트)**과 **S23가 생성한 예측 벡터**를 함께 봐야 분석 가능. 그러나 §4.4는 feeder가 "Golden 바이트를 서명·수명 제한 다운로드"로 받는다고 하여 **일시적 접근**만 제공. 사후 운영자 분석을 위해 **서버에 Golden 바이트 영구 보관**이 필요한데, Golden Set이 이미 그 역할을 하므로 괜찮지만, **디바이스 예측 벡터**는 어떤 테이블에 저장되는가? `field_feedback_event.score_vector`에 들어가는가, 별도 `device_evaluation_result`가 필요한가? 설계 모호.

- **[경미 9.3]** `evaluation_run{status=awaiting_device}`가 §3.3 enum에 있는데, feeder 응답이 **N일간 도착하지 않으면** 어떻게 되는가? Phase 2에 timeout 정책 없음.

---

## 시나리오 10 — 분기 리포트 생성 (4개 데이터 소스 통합)

**설정**: Q4 종료 → 분기 리포트 자동 생성. 데이터 소스: (1) Golden 평가(evaluation_run·confusion_matrix_entry) · (2) 현장 피드백(field_feedback_event·verification) · (3) 격리 재사용(isolation_image) · (4) config 변경(dynamic_config_version·propagation_sample).

**추적**:
1. 분기말 트리거 → 리포트 생성기 시작.
2. 생성기가 각 소스에서 쿼리:
   - Golden: 분기 중 활성화된 릴리스별 Top-1, 클래스별 지표.
   - Field: release_id별 self-label·블라인드 검증 합의/불일치 수, Lab–Field Delta.
   - 격리: 적재율, 회귀 재사용률.
   - Config: 변경 횟수, propagation p95.
3. 각 수치의 모집단·버전·기간·분모 기록 → JSON payload.
4. 값 없는 항목 → `null + missing_reason`.
5. `quarterly_report{state=draft}` 저장.
6. `quality_owner` 역할 운영자에게 알림.
7. 7일 이내 수용·반려 → `approval_event{approval_type=report}` 연결.

**발견**:

- **[치명 10.1]** 시나리오 2에서, 생성기가 **"분기 중 활성화된 릴리스" 조회**를 어떻게 하는가? `model_release`에는 `status=active`로 가는 전이 시점이 `pipeline_run_ledger`에만 기록됨. 리포트 생성기가 `pipeline_run_ledger`에서 "이 분기에 `to_state=active`로 전이된 release_id들"을 쿼리해야 하는데, 이 쿼리의 **스키마 접근 권한**(생성기는 ledger에 read 접근 필요)이 Phase 2 §1에 명시되어 있지 않다.
  - 리포트 생성기가 어느 컴포넌트에 속하는가? `admin-api`인가, 별도 batch worker인가? Phase 2 §1에는 "분기 품질 보고서 생성기"가 §4.6의 Evaluation Engine 소속으로만 명시, admin-api와의 관계는 비어있음.

- **[치명 10.2]** 시나리오 4의 "값 없는 항목 → null + missing_reason"이 올바른 설계이나, **"값 있지만 분모가 너무 작다"**(예: 현장 피드백 10건 미만)와 **"값 자체가 없음"**(아예 수집 안 됨)의 구분이 `missing_reason` 자유 문자열에 묻힘. Phase 1 §1 P-공통 리포트 Gate가 "수치의 모집단·분모 기록"을 요구하므로, **분모가 작아 통계 불충분한 경우**도 명시적 상태값(예: `insufficient_support`)으로 표시되어야. `missing_reason`을 enum으로 격상 필요.

- **[경미 10.3]** `quality_owner` 역할이 분기 리포트 수용 권한을 가지는데, 역할 자체가 Phase 2 §6.7에서 "실제 사용자 그룹 매핑은 [Phase 3에서 확정]"으로 미룸. 그러나 Phase 3 구현자는 "quality_owner가 몇 명인가, 대리 승인은?"을 정해야 진행 가능 → **Phase 2 또는 Phase 2.5에서 최소 원칙은 결정**되어야 Phase 3 구현자가 자의적으로 결정하지 않음.

---

## 발견 사항 집계

| 분류 | 건수 | 시나리오·번호 |
|---|---|---|
| **[치명]** | **12건** | 1.1, 2.1, 3.1, 3.2, 4.1, 5.1, 6.1, 7.1, 7.2, 8.1, 9.1, 9.2, 10.1, 10.2 (수정: 14건) |
| **[경미]** | **9건** | 1.2, 2.2, 3.3, 4.2, 5.2, 6.2, 8.2, 9.3, 10.3 |
| **[통과]** | **9건** | 1.3, 2.3, 3.4, 4.3, 5.3, 6.3, 7.3, 8.3 (추가 통과 소수) |

*실제 [치명] 총계 = 14건, [경미] = 9건, [통과] = 9건.*

### [치명] 14건 요약 (Phase 1/2 수정 사이클 필요)

| 번호 | 핵심 공백 |
|---|---|
| 1.1 | 첫 릴리스의 Golden Set 콜드 스타트 (Golden 없는 상태에서 릴리스?) |
| 2.1 | Bleed 제외 후 라벨맵만 바꾼 모델: 재학습 필요? softmax 재랭킹? |
| 3.1 | 격리 15건 일괄 승인의 **범위 식별자**가 없어 운영자 부담이 루프 자동화 저해 |
| 3.2 | 반복 사이 "데이터 대기 상태" 미정의 (타임아웃·수동 트리거 모호) |
| 4.1 | 블라인드 검증 UI가 **서버 집행**인지 **프론트 가림**인지 미정 |
| 5.1 | 삭제된 이벤트가 과거 분기 리포트 수치에 어떻게 노출되는가 (원천 추적 경로 미정) |
| 6.1 | config 네임스페이스 발행이 **상호 독립 키의 동시 변경**을 자동 merge 못 함 → delta API 필요 |
| 7.1 | 클래스 병합 승인 후의 실제 상태 전이 (기존 릴리스·assignment·confusion 데이터 처리) 완전 미정 |
| 7.2 | 7.1의 자연스러운 설계(이전 FK 보존 + 신규 assignment)가 Phase 2에 **명시**되지 않아 혼동 소지 |
| 8.1 | Golden V5↔V6 교집합 **부분 비교** 뷰가 설계에서 차단되어 Golden 업데이트가 운영 어려움 |
| 9.1 | 디바이스 조합 제외 예외의 **사용자 영향 시정 조치 요건** 부재 |
| 9.2 | 디바이스 예측 벡터 저장 테이블 미정의 (field_feedback_event 사용? 별도 엔티티?) |
| 10.1 | 분기 리포트 생성기의 컴포넌트 소속·권한 경계 비어있음 |
| 10.2 | 수치 **분모 불충분**과 **수치 부재**가 missing_reason 자유 문자열로 구분 흐려짐 |

### [경미] 9건 요약 (명시 보강으로 처리 가능)

| 번호 | 공백 |
|---|---|
| 1.2 | 단일 클래스 릴리스가 min_class_count=2에 미달 시 Gate 응답 미정 |
| 2.2 | goldenset.coverage_mismatch 발생 시 분기 리포트 자동 표시 |
| 3.3 | "안정화 반복 번호 미도달"의 지표 값 표기 |
| 4.2 | Lab–Field Delta 분모에서 Golden 재현 vs. 자발 촬영 분리 보고 |
| 5.2 | consent_withdrawal_ref 타입(FK vs string) |
| 6.2 | version_conflict 응답에 충돌 변경 포함 여부 |
| 8.2 | V6 발행 시 V5 자동 retire 여부 |
| 9.3 | evaluation_run.awaiting_device의 timeout 정책 |
| 10.3 | quality_owner 역할 최소 원칙 (Phase 3 미루면 구현자 재량) |

---

## 결론 및 다음 단계

**V-1 Step 1 Claude 초안의 핵심 결론**:
- 10개 시나리오 중 **단 1건도 공백 없이 완주하지 못함**. 각 시나리오마다 [치명] 1~2건 발생.
- 발견된 [치명] 14건은 **실제 운영 시 자주 발생할 경로**에 몰려 있음 — 특히 클래스 병합·Golden 업데이트·격리 일괄 승인·config 동시 수정.
- 사용자 지시("논리 검증 후 구현")가 **옳았음을 데이터로 확인**: Phase 2 Gate 2 승인 상태로 Phase 3 진입했으면 구현자가 임의 결정을 내리거나 후속 리팩토링 비용이 컸을 것.

**Codex 검토 시 중점 확인 요청**:
- 본 Claude 초안의 [치명] 14건이 **실제 Phase 2 재작성본에서 공백**인지 재확인 (Claude 오독 가능성 체크).
- 누락된 추가 시나리오·치명이 있는가.
- [경미] 중 [치명]으로 상향해야 할 항목이 있는가.
- "운영자 수동 승인의 심리적 부담"이 반복되는데, Phase 2 아키텍처 범위에서 해결 가능한가, Phase 3 UX 설계 영역인가의 선 판정.
