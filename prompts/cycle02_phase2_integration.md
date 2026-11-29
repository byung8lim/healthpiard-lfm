# Codex 지시서 — Phase 2 Cycle 2 통합 재작성 (큰 사이클)

**중요**: 쟁점별 분석 사이클에서 승인된 7개 결정을 Phase 2 아키텍처 본문에 통합 반영하는 **큰 재작성** 작업이다. `--sandbox workspace-write`.

## 작업 목표

기존 Phase 2 Cycle 1 재작성본(`docs/agents/phase2-아키텍처/cycle-01/03_재작성_codex.md`)을 베이스로, **7개 쟁점의 승인된 결정**을 모두 반영한 **Phase 2 Cycle 2 재작성본** 생성.

## 입력 문서 (모두 숙독 필수)

### 1. 베이스 문서
- `docs/agents/phase2-아키텍처/cycle-01/03_재작성_codex.md` — 기존 Phase 2 아키텍처 본문 (88KB, 652줄). 이 문서의 구조·섹션 번호를 **유지**하되 7개 쟁점 반영분을 **덧붙이고 수정**한다.

### 2. 쟁점별 승인 결정 (7건, §5 "반영 사이클 입력" 모두 반영)
- `docs/agents/phase2-아키텍처/cycle-02-쟁점별분석/쟁점-01-Bleed제외후모델/04_승인기록.md` (§5)
- `docs/agents/phase2-아키텍처/cycle-02-쟁점별분석/쟁점-02-맹검검증서버집행/04_승인기록.md` (§5)
- `docs/agents/phase2-아키텍처/cycle-02-쟁점별분석/쟁점-03-격리승인범위/04_승인기록.md` (§5)
- `docs/agents/phase2-아키텍처/cycle-02-쟁점별분석/쟁점-04-자동반복상태/04_승인기록.md` (§5)
- `docs/agents/phase2-아키텍처/cycle-02-쟁점별분석/쟁점-05-예외처리폰적용/04_승인기록.md` (§5)
- `docs/agents/phase2-아키텍처/cycle-02-쟁점별분석/쟁점-06-Golden콜드스타트/04_승인기록.md` (§5)
- `docs/agents/phase2-아키텍처/cycle-02-쟁점별분석/쟁점-07-클래스병합release/04_승인기록.md` (§5)

### 3. 쟁점별 최선안 (세부 참조용)
- 각 쟁점 폴더의 `03_최선안_claude.md` — 설계 상세는 여기 참조

### 4. 참조 문서 (필요 시)
- `docs/agents/phase1-기능목표/cycle-01/03_재작성_codex.md` — Phase 1 기능목표 (변경 없음, 일관성 체크용)
- `docs/agents/phase2.5-논리검증/cycle-V-1/03_모드B_보완_claude.md` — V-1 검증 결과

## 7개 쟁점 반영 요약 (체크리스트)

### 쟁점-01 (Bleed 제외 후 모델 처리)
- §4.8 Bleed 제외 승인 자동 트리거 → 접근 C (분류기 재학습) 기본 + A (전체 재학습) fallback
- §4.3 Bleed 탐지 흐름에 제외 후 소프트맥스 차원·라벨맵 처리 명시
- §3.3 `training_run`에 `phase_plan`, `trigger_reason='bleed_exclusion'`, `source_run_id`, `source_artifact_hash`, `backbone_hash`, `exclusion_approval_event_id`, `target_class_version_ids`
- §3.3 `release_approval.exclusion_strategy`, `exclusion_target_class_ids`
- §2.6 기존 active release는 자동 revoke 금지, 신규 승인 시 `deprecated` (설치 앱 유지)
- 신규 config 키 `pretrain.loop.bleed_exclusion_counter_mode` (별도/공유 카운터 운영자 설정)
- §6.6 접근 B (라벨만 축소)는 예외 승인으로도 우회 금지

### 쟁점-02 (맹검 검증 서버 집행)
- §2.7 `/for-verification`·`/full-view` API 분리
- §2.7 응답은 허용 목록(allowlist) 방식 — null 금지, 키 자체 삭제
- 가려야 할 필드 완전 목록 (predicted/self-label/score/device_cert/contract/release/golden_item/EXIF/파일명/captured_at 등)
- §3.4 `field_feedback_event.verification_image_object_key` 추가, 수집 즉시 EXIF 제거본 생성
- §3.4 신규 테이블 `field_feedback_access_audit` (11필드 + 인덱스, append-only, **보존 3일**)
- §1.1 역할 2개 신규: `feedback_verifier`, `quality_owner` (범용 역할 체계는 Phase 2.5/3 명시)
- Full-view 접근: quality_owner만 (본인 검증자 포함 불가)
- §4.9에 "감사 로그는 집계 불변 원칙 밖, 별도 보안 영역" 문장 추가
- §6.6에 "맹검 응답 필드 제거 정책은 예외 승인으로 우회 불가" 추가

### 쟁점-03 (격리 일괄 승인 범위)
- §6.4 `scope_hash` 알고리즘 명세 (version=1, canonical JSON, UUID 정규화·정렬·중복 제거)
- §3.1 `isolation_access_control`에 `scope_hash_version: int`, `scope_item_count: int`, **`content_manifest_hash: char(64)` (내용 해시 분리 필드)**
- §3.1 신규 엔티티 `isolation_bulk_manifest` (manifest_id, triggered_by, item_list_object_key, state, expires_at)
- §2.3 신규 API `POST /admin-api/isolation/bulk-approvals` (**hash·ids·manifest_ref 3모드**)
- §4.8 `isolation_set_hash`와 `scope_hash` 같은 알고리즘(scope_hash_version=1) 공유 명시
- **§3.1 신규 엔티티 2개** (Z 규칙 기반 격리 최소 설계):
  - `isolation_rule`: `{rule_id, name, description, query_spec: JSON, max_items_per_execution: int, active_from, active_to, approval_mode: enum('auto', 'operator_required'), created_by, created_at, approval_event_id}`
  - `isolation_rule_execution`: `{execution_id, rule_id FK, executed_at, resolved_manifest_id FK→isolation_bulk_manifest, result_count, status: enum('resolved', 'awaiting_approval', 'approved', 'rejected')}`
- §2.3 규칙 관리 API 추가: `POST/GET/PUT/DELETE /admin-api/isolation/rules`, `POST /admin-api/isolation/rules/{id}/executions`
- §6.4 "규칙 자동 실행도 반드시 `isolation_bulk_manifest`를 생성하여 X/manifest_ref 승인 경로로 수렴" 명시
- Y 상한 1000 명시 + 초과 시 `422` 거부 + manifest 참조 모드 안내

### 쟁점-04 (자동 반복 학습 상태)
- §3.3 `auto_pretrain_cycle`에 10개 신규 필드 + **MySQL CHECK 제약** (조합 강제):
  - `state: enum('active','paused','completed','failed','cancelled')`
  - `state_version: int` (낙관적 잠금)
  - `state_changed_at`, `state_changed_by`
  - `active_phase: enum('running_training','waiting_data','waiting_approval')|null`
  - `pause_reason: enum('operator','timeout_data','timeout_approval')|null`
  - `completion_reason: enum('quality_reached','max_iterations')|null`
  - `failure_reason: enum('training_error','data_source_unavailable','system_error')|null`
  - `cancellation_reason: enum('operator_aborted')|null`
  - `waiting_since: datetime|null`
  - `waiting_for_approval_event_id: UUID|null`
  - `last_progress_at: datetime`
- 기존 `termination_reason` 제거 → 분리된 reason 필드로 대체
- §3.4 `pipeline_run_ledger`에 `entity_type='auto_pretrain_cycle'` 추가 + `event_type`·`trigger_reason` 필드 보강
- §4.8 상태 전이 표 추가 (5상태 간 유효 전이)
- §2.5 신규 Admin API: cycle 목록/상세/pause/resume/abort (state_version 낙관적 잠금)
- `display_status` 서버 계산 로직 명시 (Phase 3 구현)
- config-registry 신규 키: `pretrain.loop.data_wait_timeout_hours`, `pretrain.loop.approval_wait_timeout_hours` — **둘 다 기본값 null**
- 타임아웃 동작: data_wait → paused[timeout_data], approval_wait → **자동 pause 금지** 경고만

### 쟁점-05 (예외 처리 스마트폰 적용)
- §3.4 `release_meta.exception_scope` 전체 구조 (DB 서버 전용 저장):
  ```json
  { device_certification_ids, class_version_ids, user_notification: {required, severity, message_template}, fallback_mode, mitigation_plan_ref, expires_at, approved_by, approval_event_id, scope_policy_version }
  ```
- §2 신규 API `GET /api/v1/releases/{id}/applicability`:
  - 최소 응답: applicable, release_state, exception{severity, message}, fallback_mode, policy_version, server_time, checked_at, valid_until, recheck_after_seconds
  - **금지 필드**: class_version_ids, approved_by, approval_event_id, device_certification_ids 전체, 평가 수치
  - ETag/304 지원
  - recheck_after_seconds에 ±10분 jitter
- §2.6 예외 승인 → policy_version 증가 → applicability 즉시 반영
- 정책 충돌 우선순위: revoked > 기기/클래스 제한 > 기본 승인
- feeder 로직 가이드:
  - 최초 다운로드 시 /applicability 1회 호출
  - 운영 중 폴링
  - block severity: 해당 릴리스·조합 자동 추론만 차단 (앱 전체 사용 가능)
  - fallback_mode='manual_input_only'면 "미검증 플래그"로 저장
  - 오프라인 grace 24시간
  - applicable=false 캐시는 즉시 적용
- config 키: `feeder.applicability.poll_interval_seconds(3600)`, `jitter_seconds(600)`, `cache_grace_hours(24)`
- 쟁점-02와 분리: /applicability와 /field-feedback 경로·DTO·권한 완전 분리

### 쟁점-06 (Golden 콜드 스타트)
- §3.2 `golden_set_version`에 15필드 (version_no, state, creation_mode, derived_from_snapshot_id, source_manifest_hash, curation_policy_version, class_map_hash, preprocess_contract_hash, item_count_by_class, overlap_check_hash, development_exposure_status, created_by, approved_by, approval_event_id, created_at, approved_at)
- §3.2 `golden_set_item` 추가 필드 (assignment_id, byte_hash, label_verification_state, label_verified_by, inclusion_reason)
- §3.2 신규 테이블 `golden_set_candidate`
- §2.4 신규 API 4개:
  - `POST /admin-api/golden-sets/candidates`
  - `PATCH /admin-api/golden-sets/candidates/{id}`
  - `POST /admin-api/golden-sets/versions` (창작자≠승인자, TEST 중복 금지, 멱등)
  - `POST /admin-api/golden-sets/bootstrap-from-hold-out-split` (**엄격 조건: development_exposure_status='isolated' 증명 시만**)
- §6.1 보강:
  - "Golden 평가 분모와 Phase 1 P2 학습 30장 분모는 다른 모집단"
  - 10장 "**운영 시작 제안값, 통계적 충분성 미보장**" 각주
  - 창작자-승인자 분리
- Capability 4개: `golden.candidate.create / candidate.review / version.approve / version.retire`
- config 키: `golden_set.min_items_per_class` (DEFAULT 10, 범위 1~1000), `golden_set.require_distinct_creator_approver` (DEFAULT true)
- **역할 매핑은 Phase 2.5/3 명시** (쟁점-02와 일관)

### 쟁점-07 (클래스 병합 후 release)
- §4.9 `label_change_impact_report` 10필드 확장:
  - `change_type: enum('bleed_exclusion','class_merge')`
  - `source_class_version_ids: JSON<UUID[]>`
  - `target_class_version_id: UUID`
  - `label_mapping: JSON` (병합 시 source→target 매핑)
  - `affected_image_count`, `affected_golden_item_count`
  - `recommended_training_plan: enum`
  - **`resolved_state: enum('open','analysis_complete','training_in_progress','release_approved','user_transition_complete')`** (5단계)
  - `assigned_to: UUID|null`
  - `last_state_changed_at: datetime`
- §3.3 `training_run.trigger_reason`에 `class_merge` 추가 + `source_merge_version_id`, `source_impact_report_id`
- §2.6 Release 흐름에 병합 분기 (쟁점-01 상태 머신 재사용, change handler 분리)
- §2 신규 API: `GET /admin-api/classes/{id}/merge-impact`, `GET /admin-api/impact-reports?resolved_state=...`, `PATCH /impact-reports/{id}/assign /state`
- 분기 품질 리포트의 "라벨 변경 영향 집계" 세분화 (쟁점-02 §5 보강):
  - 기간 시작 미해결 수, 신규, 해결, 잔량, 유형별 분포, 최장 경과 시간
- 병합 전용 학습 입력·평가 요건 명시 (**알고리즘은 [Phase 3에서 확정]**)
- 운영자 승인 전 자동 revoke 금지 (쟁점-01 일관)
- `food_class.lifecycle_state='merged'` 자동 전이

## 통합 시 공통 원칙

1. **쟁점 간 일관성 유지**:
   - 쟁점-01·07: 라벨 맵 변경 → 재학습 → 신규 release → 기존 deprecated **공통 흐름**
   - 쟁점-02·05: exception_scope는 **서버 전용 저장** 일관성
   - 쟁점-02·06: 역할 체계는 **Phase 2.5/3로 통합** 명시
   - 쟁점-04·05: 임의 숫자(timeout 등) 지금 확정 안 함

2. **기존 §1~§8 구조 유지**:
   - 섹션 번호 유지 (§1 System Components, §2 Pipeline, §3 Schema, §4 Evaluation Engine, §5 Traceability, §6 Transferred Issues, §7 OOS, §8 Citations)
   - 변경은 **문장 추가/수정**으로. 섹션 재배치 금지.

3. **변경 이력 표**:
   - 문서 서두에 "**Cycle 2 변경 로그**" 표 포함 — 각 쟁점의 반영 위치와 주요 변경 요약

4. **쟁점별 반영 주석**:
   - 각 반영 위치에 `(쟁점-N 반영)` 짧은 주석

## 출력물

파일로 저장: `docs/agents/phase2-아키텍처/cycle-02/02_재작성_codex.md`

(참고: AGENTS.md §4 짝수 사이클은 Claude 초안이지만, 본 작업은 사용자 지시로 Codex 중심 통합 재작성 방식을 채택 — "방식 C")

## 작성 규칙

- **쉬운 한국어** (전문 용어 괄호 풀이 — 사용자 지시)
- 분량: 기존 88KB → 예상 110~140KB
- Phase 2 §단위·쟁점 번호 인용
- 모든 수치·알고리즘 선택에 공식 출처 또는 쟁점 승인기록 인용
- 쟁점 결정에 없는 세부는 **추가하지 않음** (overreach 금지)
- 불확실 지점은 `[Phase 3에서 확정]` 또는 `[Cycle 3 쟁점]`으로 명시

## 종료 조건

- 7개 쟁점의 §5 반영 사이클 입력이 **모두 통합**됨
- 문서 서두에 Cycle 2 변경 로그 표 포함
- 기존 §1~§8 구조 유지
- 분량 110KB 이상
- 파일 저장 성공
