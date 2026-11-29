# Codex 지시서 — Phase 3 Cycle 2 리팩토링 (Claude 설계·Codex 실행)

**중요**: AGENTS.md §5 짝수 사이클 규칙상 **리팩토링 담당은 Claude**지만 분량이 커서 Claude 세션이 설계·총괄하고 Codex가 타이핑 실행하는 방식. `--sandbox workspace-write`.

## 사전 상태

- 브랜치: `refactor/cycle-02` (main에서 분기, Cycle 1 모든 작업 포함)
- 기존 테스트: `python -m pytest -q` → **24 passed** (cycle 1 베이스라인 + §9 증분)

## 범위

Phase 2 §9 Cycle 2 보강에서 **Cycle 2+로 이관된 도메인 데이터 레이어 전체** + **Evaluation Engine 7 서브모듈** + **Cycle 1 이관 FK 추가**.

## 참조 문서 (모두 숙독 필수)

1. `docs/agents/phase2-아키텍처/cycle-01/03_재작성_codex.md` — Phase 2 베이스
2. `docs/agents/phase2-아키텍처/cycle-02/03_cycle2보강_claude.md` — **§9 Cycle 2 보강** (쟁점 결정 7건 상세)
3. `docs/agents/phase1-기능목표/cycle-01/03_재작성_codex.md` — Phase 1 지표
4. `docs/agents/phase3-리팩토링/cycle-01/02_cycle2증분_codex.md` — Cycle 1 §9 증분 결과

## 작업 (순서대로)

### A. V003 마이그레이션

파일: `server/lfm-server/db/migration/V003__cycle2_domain.sql`

**MySQL 8.0+** DDL. UUID는 `CHAR(36)`. 각 테이블 위에 **연관 쟁점·P-ID 주석**.

#### A.1 스냅샷·전처리 계약·모델 메타 (§9 Cycle 2)

1. **`dataset_snapshot`** (베이스 §3.2):
   - snapshot_id PK, manifest_hash UK, state ENUM('draft','validating','frozen','blocked'), split_seed INT, config_version_id FK→dynamic_config_version, preprocess_contract_id FK, class_map_hash CHAR(64), item_count INT, created_by CHAR(36), created_at, state_changed_at

2. **`dataset_snapshot_item`** (베이스 §3.2):
   - item_id PK, snapshot_id FK, image_id FK→image_object, assignment_id FK→class_assignment, split ENUM('train','validation','test'), item_hash CHAR(64)
   - UK(snapshot_id, item_hash), Ix(snapshot_id, split)

3. **`preprocess_contract`** (베이스 §3.2):
   - contract_id PK, contract_version VARCHAR(64) UK, spec_json JSON, spec_hash CHAR(64) UK, state ENUM('draft','frozen','deprecated'), created_at

4. **`model_meta`** (베이스 §3.2):
   - model_meta_id PK, artifact_hash CHAR(64) Ix, preprocess_contract_id FK, preprocess_contract_hash CHAR(64), class_map_hash CHAR(64), runtime_requirements JSON, created_at

#### A.2 Golden Set (쟁점-06, §9.6)

5. **`golden_set_version`** (§9.6 **15필드**):
   - golden_version_id PK, version_no INT UK, state ENUM('candidate','approved','retired'), creation_mode ENUM('manual_curation','bootstrap_from_hold_out_split'), derived_from_snapshot_id FK? → dataset_snapshot, source_manifest_hash CHAR(64), curation_policy_version VARCHAR(40), class_map_hash CHAR(64), preprocess_contract_hash CHAR(64), item_count_by_class JSON, overlap_check_hash CHAR(64), development_exposure_status ENUM('isolated','tested_only','exposed'), created_by CHAR(36), approved_by CHAR(36)?, approval_event_id FK→approval_event?, created_at, approved_at?

6. **`golden_set_item`** (§9.6 추가 필드):
   - golden_item_id PK, golden_version_id FK, image_id FK, assignment_id FK, byte_hash CHAR(64), label_verification_state ENUM('verified','pending'), label_verified_by CHAR(36)?, inclusion_reason TEXT?
   - UK(golden_version_id, byte_hash)

7. **`golden_set_candidate`** (§9.6 신규):
   - candidate_id PK, golden_version_id FK?, class_version_id FK, image_id FK, assignment_id FK, state ENUM('pending','selected','rejected'), added_by CHAR(36), added_at, reviewed_by CHAR(36)?, reviewed_at?, rejection_reason TEXT?
   - Ix(golden_version_id, state), Ix(class_version_id, state)

#### A.3 학습 (쟁점-01, 쟁점-07, §9.1·9.7)

8. **`training_run`** (§9.1 신규 필드 + §9.7 추가):
   - run_id PK
   - snapshot_id FK→dataset_snapshot
   - config_version_id FK
   - config_version_bound_at DATETIME (쟁점-04 P2 p95 측정용, §9 Cycle 1 때 설계)
   - cycle_id FK→auto_pretrain_cycle?, iteration_no INT
   - parent_run_id FK→training_run?
   - phase_statuses JSON, checkpoint_refs JSON, model_artifact_hash CHAR(64)?, status ENUM('queued','running','succeeded','failed','evaluated'), started_at, finished_at?, failure_code VARCHAR(80)?
   - **§9.1 쟁점-01 신규**: phase_plan ENUM('full_pretrain_then_integrate','classifier_only_finetune'), trigger_reason ENUM('user_request','auto_pretrain_iteration','bleed_exclusion','class_merge'), source_run_id FK?, source_artifact_hash CHAR(64)?, backbone_hash CHAR(64)?, exclusion_approval_event_id FK?, target_class_version_ids JSON
   - **§9.7 쟁점-07 신규**: source_merge_version_id FK→food_class_version?, source_impact_report_id FK→label_change_impact_report?

#### A.4 Evaluation (§9.1 쟁점-01 신규)

9. **`evaluation_run`**:
   - evaluation_id PK, training_run_id FK, release_id FK?, evaluation_type ENUM('golden','device','preprocess_contract','bleed','tflite_consistency'), triggered_by VARCHAR(80), status ENUM('queued','running','awaiting_device','succeeded','failed','timed_out'), config_version_id FK, result_ref_hashes JSON?, started_at?, finished_at?, error_code VARCHAR(80)?

10. **`confusion_matrix_entry`** (베이스 §3.3):
    - entry_id PK, evaluation_id Ix, scope_type ENUM('snapshot','release','device','field') Ix, scope_id CHAR(36) Ix, true_class_version_id FK, predicted_class_version_id FK, count BIGINT, sample_ref_hash CHAR(64)?

11. **`bleed_candidate`** (베이스 §3.3):
    - candidate_id PK, evaluation_id, class_version_id FK, formula_version VARCHAR(64), score_f DECIMAL(8,6), contributing_classes JSON, operator_decision ENUM('pending','keep','exclude','retest'), approval_event_id FK?

12. **`device_certification_matrix`** (베이스 §3.3):
    - certification_id PK, device_model VARCHAR(160) Ix, os_name VARCHAR(40) Ix, os_version_range VARCHAR(80), runtime_version VARCHAR(80), delegate ENUM('CPU','XNNPACK','GPU','NNAPI','CoreML','OTHER') Ix, matrix_version INT, state ENUM('proposed','certified','deprecated'), combination_hash CHAR(64)
    - UK(matrix_version, combination_hash)

#### A.5 Release (쟁점-01·05·07, §9.1·9.5·9.7)

13. **`model_release`** (베이스 §3.3):
    - release_id PK, training_run_id FK, golden_version_id FK, artifact_hash CHAR(64) UK, status ENUM('candidate','blocked','approved','active','deprecated','revoked'), created_at, activated_at?, deprecated_at?, revoked_at?

14. **`release_meta`** (§9.5 쟁점-05 exception_scope 포함):
    - release_id PK + FK→model_release, preprocess_contract_hash CHAR(64), label_map_hash CHAR(64), device_matrix_version INT, gate_flags JSON, exception_scope JSON (§9.5 전체 구조: device_certification_ids·class_version_ids·user_notification·fallback_mode·mitigation_plan_ref·expires_at·approved_by·approval_event_id·scope_policy_version), policy_version BIGINT

15. **`release_approval`** (§9.1 쟁점-01 신규 필드):
    - release_approval_id PK, release_id FK, approval_event_id FK, decision ENUM('approve','reject','exception'), exception_scope JSON?, exclusion_strategy ENUM('classifier_finetune','full_retrain','none')?, exclusion_target_class_ids JSON?, created_at

#### A.6 현장 피드백 (쟁점-02, §9.2)

16. **`field_feedback_event`** (§9.2 + Cycle 1 이관 verification_image_object_key):
    - event_id PK, release_id FK, installation_token_hash CHAR(64) Ix, device_certification_id FK, contract_hash CHAR(64) Ix, golden_item_id FK?, input_sha256 CHAR(64) Ix, predicted_class_version_id FK, score_vector JSON, self_label_version_id FK?, object_key VARCHAR(512)?, **verification_image_object_key VARCHAR(512)?** (§9.2 EXIF 제거본), retention_state ENUM('held','deletion_pending','deleted','retained') Ix, tombstone_ref FK?, created_at

17. **`field_feedback_verification`** (베이스 §3.4):
    - verification_id PK, event_id FK, verifier_id CHAR(36) Ix, verified_class_version_id FK?, decision ENUM('agree','disagree','unreadable','disputed'), blinded BOOL, created_at

18. **`field_feedback_tombstone`** (§9 Cycle 1 때 설계):
    - tombstone_id PK, original_object_key_hash CHAR(64), deleted_at Ix, deleted_by CHAR(36), legal_basis_ref VARCHAR(512)?, consent_withdrawal_ref VARCHAR(512)?, backup_purged_at?

#### A.7 영향 분석 + 리포트 (쟁점-07, §9.7)

19. **`label_change_impact_report`** (§9.7 **10필드**):
    - report_id PK
    - **§9.7 필드**: change_type ENUM('bleed_exclusion','class_merge'), source_class_version_ids JSON, target_class_version_id FK, label_mapping JSON?, affected_image_count INT, affected_golden_item_count INT, recommended_training_plan ENUM('classifier_only_finetune','full_retrain','merge_specific'), resolved_state ENUM('open','analysis_complete','training_in_progress','release_approved','user_transition_complete'), assigned_to CHAR(36)?, last_state_changed_at DATETIME
    - 기존 assignment_id FK, scope_hash CHAR(64), affected_refs JSON, created_at

20. **`quarterly_report`** (베이스 §3.4):
    - report_id PK, period_start DATE, period_end DATE, scope_hash CHAR(64), schema_version VARCHAR(40), metric_payload JSON, missingness JSON, recipient_role VARCHAR(80), approval_event_id FK?, created_at
    - UK(period_start, period_end, scope_hash)

#### A.8 Cycle 1 이관 FK 추가 (V003 끝에 ALTER)

```sql
ALTER TABLE isolation_bulk_manifest
  ADD CONSTRAINT fk_ibm_training_run FOREIGN KEY (triggered_by_training_run_id) REFERENCES training_run(run_id);

ALTER TABLE isolation_bulk_manifest
  ADD CONSTRAINT fk_ibm_cycle FOREIGN KEY (triggered_by_cycle_id) REFERENCES auto_pretrain_cycle(cycle_id);

ALTER TABLE field_feedback_access_audit
  ADD CONSTRAINT fk_ffaa_event FOREIGN KEY (event_id) REFERENCES field_feedback_event(event_id);

ALTER TABLE isolation_image
  ADD CONSTRAINT fk_ii_field_event FOREIGN KEY (source_event_id) REFERENCES field_feedback_event(event_id);
```

### B. 서비스 모듈 구현 (`server/lfm-server/app/`)

기존 모듈 스타일(Cycle 1 베이스)과 일관되게. 모든 함수 docstring에 Phase 2 §/§9 쟁점 인용.

#### B.1 `snapshot/` 신규

- `models.py`: `DatasetSnapshot`, `DatasetSnapshotItem`, `PreprocessContract`, `ModelMeta` (pydantic)
- `repository.py`: CRUD
- `service.py`:
  - `create_snapshot(class_ids, class_version_ids, split_seed, split_policy, config_version_id, preprocess_contract_id, purpose)` → draft → validating → frozen
  - `freeze(snapshot_id)`: manifest_hash 산출·고정
  - 유효 assignment 선택 규칙(§9.1): `valid_from <= t AND (valid_to IS NULL OR t < valid_to)`
- 테스트: 스냅샷 생성·동결·멱등성

#### B.2 `golden/` 신규 (쟁점-06, §9.6)

- `models.py`: `GoldenSetVersion`, `GoldenSetItem`, `GoldenSetCandidate` (pydantic, 15+ 필드)
- `repository.py`: CRUD
- `service.py`:
  - `add_candidate(class_version_id, image_ids, added_by)` (capability: golden.candidate.create)
  - `review_candidate(candidate_id, state, reviewed_by, reason?)` (capability: golden.candidate.review)
  - `publish_version(candidate_ids, reason, approver_id, idempotency_key)` (capability: golden.version.approve):
    - 창작자≠승인자 체크 (require_distinct_creator_approver config 참조)
    - min_items_per_class 체크 (config 참조)
    - TEST 중복 체크 (byte_hash)
    - 라벨 verified 체크
    - 4가지 중 하나라도 실패 → 422 + 사유
  - `bootstrap_from_hold_out_split(snapshot_id, development_exposure_status, approver_id)`:
    - `development_exposure_status='exposed'` 또는 `'tested_only'`면 즉시 거부
    - `'isolated'` 증명 시만 허용
    - 복사된 Golden은 불변 보존
  - `compute_overlap_check_hash(candidate_ids) -> hash` (TEST와 byte_hash 중복 검사)
- 테스트: 승인 성공·거부·bootstrap 엄격 조건·창작자 승인자 분리

#### B.3 `training/` 신규 (쟁점-01, 쟁점-07)

- `models.py`: `TrainingRun` (§9.1·9.7 모든 신규 필드 포함)
- `repository.py`: CRUD
- `service.py`:
  - `create_run(snapshot_id, config_version_id, phase_plan, trigger_reason, source_run_id?, exclusion_approval_event_id?, target_class_version_ids, seed, requested_by, idempotency_key)`
  - Cycle 1의 `pipeline_run_ledger`에 자동 기록 (event_type='run_created', trigger_reason)
  - `config_version_bound_at`는 입력 바인딩 시점에 기록 → `config_version_propagation_sample`에도 쓰기 (쟁점-04 P2 p95)
  - `trigger_bleed_exclusion_retrain(exclusion_approval_event_id, phase_plan='classifier_only_finetune')`
  - `trigger_class_merge_retrain(source_merge_version_id, source_impact_report_id, phase_plan)`
- 테스트: 생성·멱등성·계보 참조 유효성

#### B.4 `evaluation/` 신규 — **Evaluation Engine 7 서브모듈** (핵심!)

이게 Cycle 2의 가장 중요한 모듈. Phase 2 §4 전체를 구현.

디렉토리 구조:
```
app/evaluation/
├── __init__.py
├── models.py                    (EvaluationRun, ConfusionMatrixEntry, BleedCandidate, DeviceCertification)
├── repository.py                (CRUD)
├── orchestration.py             (§4.8: 트리거 체인)
├── golden_runner.py             (§4.1: Golden Set 평가)
├── confusion_matrix.py          (§4.2: 수집·조회)
├── bleed_detector.py            (§4.3: 수식 A 실구현)
├── device_runtime.py            (§4.4: 기기 재현)
├── preprocess_contract.py       (§4.5: 계약 적합성)
├── quarterly_report.py          (§4.6: 분기 리포트)
└── tflite_validation.py         (§4.7: Float32 변환 검증)
```

**주요 함수**:

- `orchestration.py`:
  - `on_training_run_succeeded(run_id)`:
    - `evaluation_run(evaluation_type='golden')` 생성
    - `evaluation_run(evaluation_type='tflite_consistency')` 생성 (병렬)
    - `evaluation_run(evaluation_type='preprocess_contract')` 생성 (병렬)
  - `on_golden_evaluation_succeeded(eval_id)`:
    - `evaluation_run(evaluation_type='bleed')` 자동 트리거
  - `calculate_release_gate_completeness(release_id) -> dict`:
    - `release_meta.gate_flags.evaluation_completeness_failed` 산출
    - `device_agreement_below_threshold` 산출 (기본 임계 0.95)

- `bleed_detector.py` (수식 A 실구현, Phase 1 §5·§9.3):
  ```python
  def compute_bleed_candidates(
      confusion_matrix: list[ConfusionMatrixEntry],
      tau_f: float = 0.20,      # config-registry에서 주입
      tau_pair: float = 0.10,   # config-registry에서 주입
      min_support: int = 30,
  ) -> list[BleedCandidate]:
      """Phase 1 §5 수식 A — FP 전파율 기반 Bleed 후보 산출.

      Fᵢ = Σₖ≠ᵢ Cₖᵢ / Σₖ≠ᵢΣⱼ Cₖⱼ
      후보: Fᵢ ≥ τF AND 2+ 클래스 k에서 Cₖᵢ/supportₖ ≥ τpair
      supportᵢ < min_support면 insufficient_support로 보류.
      """
  ```

- `quarterly_report.py`:
  - `generate(period_start, period_end, scope_hash) -> quarterly_report`
  - 5종 필수 항목 산출 (§9.2·9.4·9.7 참조):
    1. 활성 릴리스별 Lab–Field Delta
    2. 신규 Bleed 후보 + 운영자 판정
    3. 격리 재사용률
    4. 반복 횟수 궤적 (auto_pretrain_cycle 기준)
    5. 승인·차단 이벤트
  - 추가 (§9.7): 라벨 변경 영향 집계 (시작·신규·해결·잔량·유형별·최장 경과)
  - 값 없으면 `null + missing_reason` 사용

- **테스트**: 각 서브모듈별 유닛 테스트, Bleed 수식 A 정확성, 분기 리포트 구조

#### B.5 `release/` 신규 (쟁점-01·05·07)

- `models.py`: `ModelRelease`, `ReleaseMeta` (exception_scope 포함), `ReleaseApproval`
- `repository.py`: CRUD
- `service.py`:
  - `build_candidate(training_run_id, golden_version_id, device_matrix_version_id, ...)` → release_id
  - `check_gates(release_id) -> gate_flags` (evaluation_completeness·device_agreement·coverage_mismatch 포함)
  - `approve(release_id, decision, exception_scope?, approver_id)` → release_approval
  - `activate(release_id, approval_event_id)`: active 전환 + 기존 active 자동 `deprecated`
  - `/applicability` 로직 (쟁점-05, §9.5):
    - `get_applicability(release_id, device_cert_id) -> dict`
    - 정책 충돌 우선순위: revoked > 기기/클래스 제한 > 기본 승인
    - 응답은 **minimal DTO** (§9.5 금지 필드 제외)
    - ETag 생성 (policy_version 기반)
    - recheck_after_seconds에 ±10분 jitter
- 테스트: Gate 체크·활성화·deprecated 전이·applicability 응답 금지 필드 확인

#### B.6 `field_feedback/` 신규 (쟁점-02)

- `models.py`: `FieldFeedbackEvent` (verification_image_object_key 포함), `FieldFeedbackVerification`, `FieldFeedbackTombstone`
- `repository.py`: CRUD
- `service.py`:
  - `submit_event(release_id, device_cert_id, installation_token, input_sha256, predicted_class, scores, self_label, image_bytes?)`:
    - 수집 즉시 EXIF 제거본 생성 → `verification_image_object_key` 저장
    - 원본은 `object_key`에 (consent·retention_state 유지)
  - `get_for_verification(event_id, actor_id) -> MinimalDTO`:
    - **쟁점-02 §9.2 금지 필드 제거** (predicted/self_label/score/device_cert/contract/release/EXIF/파일명/captured_at 등)
    - 허용 필드만 포함 (허용 목록 방식)
    - 호출 시 `field_feedback_access_audit` 자동 기록 (action='for_verification', effective_view='blinded')
  - `get_full_view(event_id, actor_id) -> FullDTO`:
    - quality_owner 역할만 허용 (capability 체크 — Cycle 1의 audit에서 집행)
    - 본인 검증자는 full-view **불가**
  - `submit_blind_verification(event_id, verifier_id, verified_class, decision)`:
    - audit 기록 (action='blind_verification_submit')
  - `request_deletion(event_id, legal_basis, consent_withdrawal_ref)`:
    - `field_feedback_tombstone` 생성
    - `event.retention_state='deletion_pending'`, `tombstone_ref` 설정, `object_key`·`verification_image_object_key` NULL로
- 테스트: for-verification 응답 필드 금지 확인, full-view 권한, deletion flow

#### B.7 `impact/` 신규 (쟁점-07)

- `models.py`: `LabelChangeImpactReport` (§9.7 10필드)
- `repository.py`: CRUD
- `service.py`:
  - `on_class_assignment_change(assignment_id, change_type)`:
    - 자동 분석 실행 → 영향 release·evaluation·golden 조회
    - `label_change_impact_report` 생성, `resolved_state='open'`
  - `on_class_merge_approval(food_class_version_id)` (change_type='merge'):
    - source_class_version_ids, target_class_version_id, label_mapping 기록
    - 운영자 대시보드 알림
  - `assign_to(report_id, assignee_id)`: 담당자 할당
  - `update_state(report_id, new_state)`: resolved_state 전이 (5단계 규칙)
- 테스트: 자동 분석·상태 전이

### C. config-registry 추가

`server/lfm-server/app/config/defaults.py`에 추가:

```python
CYCLE2_DOMAIN_KEYS = [
    # Bleed 수식 임계 (Phase 1 §5 운영 시작값)
    {"namespace": "bleed", "key_name": "formula_a.tau_f", "type": "float", "default": 0.20, "range": [0.0, 1.0]},
    {"namespace": "bleed", "key_name": "formula_a.tau_pair", "type": "float", "default": 0.10, "range": [0.0, 1.0]},
    {"namespace": "bleed", "key_name": "formula_a.min_support", "type": "int", "default": 30, "range": [1, 100000]},
    # Device Agreement 임계
    {"namespace": "release", "key_name": "device_agreement_threshold", "type": "float", "default": 0.95, "range": [0.0, 1.0]},
    # Golden/Release 품질 (Phase 1 P2 기본값)
    {"namespace": "release", "key_name": "min_top1", "type": "float", "default": 0.80, "range": [0.0, 1.0]},
    {"namespace": "release", "key_name": "min_top3", "type": "float", "default": 0.70, "range": [0.0, 1.0]},
    {"namespace": "release", "key_name": "min_class_count", "type": "int", "default": 2, "range": [1, 100000]},
    {"namespace": "class", "key_name": "min_accuracy", "type": "float", "default": 0.80, "range": [0.0, 1.0]},
    {"namespace": "class", "key_name": "min_image_count", "type": "int", "default": 30, "range": [1, 1000000]},
]
```

### D. 테스트

각 모듈별 테스트 파일. 통합 테스트 1~2개. 기존 24 passing 유지 + 신규 ~25 passing 추가. **목표: 50+ passing**.

## 범위 밖 (후속 작업)

- feeder Flutter 코드: Cycle 3+
- Admin UI 재구성: Cycle 5
- `/applicability` HTTP 엔드포인트 (실제 FastAPI 라우트 노출): Cycle 3 또는 별도
- Admin API (실제 REST 엔드포인트들): Cycle 3
- CI/배포: 별도

## 커밋 전략

다음 순서로 여러 커밋 (각 독립 단위):

1. `feat(db): V003 cycle 2 domain migration — 20 tables + Cycle 1 FK`
2. `feat(snapshot): dataset_snapshot service + preprocess_contract + model_meta`
3. `feat(golden): Golden Set curator with strict bootstrap (쟁점-06)`
4. `feat(training): training_run with phase_plan + trigger_reason (쟁점-01·07)`
5. `feat(evaluation): Evaluation Engine 7 submodules + Bleed formula A (§4·§9.1)`
6. `feat(release): model_release + release_meta + applicability policy (쟁점-01·05·07)`
7. `feat(field_feedback): event collection + blinded verification + tombstone (쟁점-02)`
8. `feat(impact): label_change_impact_report state machine (쟁점-07)`
9. `feat(config): register cycle 2 domain default keys (Bleed·Release·Class)`
10. `test: unit tests for cycle 2 modules (~25 new tests)`

모든 커밋에 `Co-Authored-By: Codex (gpt-6-luna) <noreply@openai.com>` + 사용자가 승인한 결정 인용 (쟁점-N).

**푸시 하지 말 것**. Claude 검토 후 사용자 승인 시 수동 병합.

## 산출 보고

완료 후: `docs/agents/phase3-리팩토링/cycle-02/01_변경요약_codex.md`

리포트 포함:
1. V003 테이블 20개 + FK 4개 요약
2. 모듈 7개 (snapshot·golden·training·evaluation·release·field_feedback·impact) 각 파일 수·총 라인
3. Evaluation Engine 7 서브모듈 상세
4. 테스트 결과 (목표 50+ passing)
5. 쟁점 반영 체크 (쟁점-01~07 각각)
6. Cycle 3 이관 사항 (feeder·admin UI·HTTP API 등)
7. C1~C9 자체 평가 (특히 C1·C4·C6·C7 — Cycle 2 범위)

## 작성 규칙

- **한국어 주석·docstring** (사용자 규칙)
- 쉬운 한국어 (어려운 용어 괄호 풀이)
- 기존 Cycle 1 코드 스타일 일관성
- 민감 정보 로그 금지
- 품질 임계값은 환경변수 아닌 config-registry
- 각 신규 함수 상단에 Phase 2 §/§9 쟁점 번호 주석

## 범위가 너무 크면

Codex가 **한 번에 완성하기 어렵다고 판단되면**:
- 섹션별로 쪼개서 보고하라 (예: V003만 먼저 완료 → 모듈 A~G 순차)
- 완성된 단위까지만 커밋하고 "나머지는 후속 지시 대기" 보고
- **완성 못 한 내용을 완성 된 것처럼 보고 금지**

## 종료 조건

- V003 생성 + Cycle 1 FK 4건 추가
- 7개 신규 모듈 모두 구현 + 테스트
- 기존 테스트 유지 + 신규 ~25 테스트 통과
- 리포트 저장
- 푸시 없음
