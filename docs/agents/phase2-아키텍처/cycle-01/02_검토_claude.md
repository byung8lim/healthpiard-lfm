# Phase 2 Cycle 1 — 초안 검토 (Claude)

> 검토 대상: `01_초안_codex.md` (74 KB · 576줄) · 검토자: Claude · 작성일: 2026-11-29
> 피드백 구조: AGENTS.md §7.2 (잘된 점 → 개선 필요점 → 구체적 제안 → 근거 → 기대 효과)
> 제안 등급: [필수]=P1~P8/C1~C9 미충족, [권장]=개선, [참고]=확장 아이디어

---

## A. 전체 평가 (잘된 점)

1. **AGENTS.md §4.2 다섯 필수 항목 + §6 이관 쟁점 7건 + §7 OOS + §8 출처가 모두 포함**됨. 제시된 범위를 전부 충족한다.
2. **데이터 스키마가 "P1~P8의 요구를 영속할 수 있는가"의 관점에서 설계됨**: `confusion_matrix_entry`(scope_type으로 snapshot/release/device/field 구분), `bleed_candidate`, `golden_set_version/item`, `field_feedback_event + verification`(self-label vs 블라인드 분리), `dynamic_config_entry + version`(네임스페이스 원자 발행), `approval_event`(승인 공통 원장), `isolation_access_control`(기본 거부 + 범위·만료·목적) 모두 Phase 1 지표가 기록될 자리를 제공.
3. **§2.8 "단일 설정 원장으로의 마이그레이션"**이 v3의 3중 분산(pipeline_policy + env + UI 하드코딩)을 config-registry로 수렴시키는 **shadow-read → 비교 → 승인 발행 → 구 저장소 쓰기 차단** 순서까지 명시 — 실행 가능한 전환 전략.
4. **Trust boundary 4계층(운영자·서버·디바이스·외부)**이 §1.2에 명시되고 feeder를 "외부 단말로 간주"로 분류 — 설치별 임의 토큰 정책(§3.4 `installation_token_hash`)과 결합해 Phase 1 참고-1 반영이 아키텍처 차원에서 일관.
5. **Release Gate의 "예외 승인" 조건**이 §6.6에서 완전 명세: 허용 범위·근거·분모·영향·완화·회귀 계획·만료·대체·승인자 + 계약 해시/Golden 바이트 오염 우회 금지 — 예외가 Gate를 무력화하지 않는 설계.
6. **미측정의 진실성 보존**이 전 문서에 일관: §4.1 "낮은 점수·0으로 채우지 않고 `미측정` 산출", §3.4 `quarterly_report.missingness`, §6.1의 "충분한 표본이 없는 클래스는 수치 통과로 간주하지 않고 미측정" — 플랫폼의 수치 왜곡 방지가 구조적으로 작동.

---

## B. 개선 필요점 ([필수] 4건 · [권장] 3건 · [참고] 2건)

### [필수-1] Evaluation Engine 트리거/오케스트레이션 체인이 비어있다

**[개선 필요점]** §4는 7개 서브모듈(Golden 러너·행렬·Bleed·디바이스·계약·리포트·TFLite 변환)의 입력·출력·경계를 잘 정의했지만, **"어떤 이벤트가 어떤 평가를 트리거하고, 평가 결과가 다음 서브모듈·Release Gate로 어떻게 전파되는가"**의 오케스트레이션 흐름이 비어있다. 결과적으로 §2 파이프라인과 §4 모듈 사이에 **다리가 없다** — Phase 1 P8의 "5단계 상태 전이 성공률 ≥99%" 지표는 평가 트리거 체인이 상태 전이에 묶여야 측정이 성립한다.

**[구체적 제안]** §4에 다음 소절 신설 또는 §2에 Evaluation 단계 추가:

- **`evaluation_run` 엔티티 신설** (§3): `{evaluation_id, training_run_id, evaluation_type(golden|device|preprocess_contract|bleed|tflite_consistency), triggered_by, status, started_at, finished_at, result_ref_hashes[]}`. 평가 자체도 상태 전이와 재시도를 가진 1급 객체.
- **트리거 규칙**:
  - training_run `succeeded` → Golden·TFLite 변환 검증·전처리 계약 자동 트리거 (병렬).
  - Golden 평가 `succeeded` → Bleed 자동 트리거 (행렬 데이터 의존).
  - 모든 평가 `succeeded` → release-builder 호출 가능 (gate 체크).
  - 디바이스 재현은 feeder 응답 비동기 수집 (별도 상태 전이).
- **Release Gate의 평가 완전성 Gate**: `release_meta.gate_flags`에 각 평가 ID가 리스트되고, 누락 시 자동 차단.

**[근거·출처]** Phase 1 §1 P8 "5단계 상태 전이 성공률 ≥99% · 승인 경계 위반 0건"은 평가 트리거까지 상태 전이 원장에 묶여야 측정 가능. 현 §2 Release `candidate → gate_passed`는 "평가가 성공했는가"의 조건이 명시적이지 않음.

**[기대 효과]** C7(파이프라인 일치성)과 C8(코드·품질 기준)이 "각 단계 Gate"가 아닌 "단계 간 흐름"으로도 검증 가능해진다.

---

### [필수-2] Config 변경 반영 지연 측정 매커니즘이 스키마에 부재

**[개선 필요점]** §2.8과 §6.5가 config-registry의 원자 발행·낙관적 잠금을 잘 설계했으나, **Phase 1 §1 P2 "Dynamic Config CRUD 반영 지연 p95 ≤60초"**를 실제 측정할 데이터 수집 포인트가 스키마에 없다. 현재 `dynamic_config_version.content_hash`로 발행 시점은 알 수 있지만, 각 파이프라인 실행이 "해당 버전을 언제 처음 읽었는가"의 짝 기록이 비어 `read_latency = first_read_at - published_at` 계산이 불가.

**[구체적 제안]** 스키마에 다음 추가 (§3.2 또는 §3.4):
- `training_run.config_version_id`는 이미 있음. **추가 필드**: `config_version_bound_at: datetime` (실행 시작 시각이 아니라 "이 run이 이 config 버전을 실제 바인딩한 시각").
- 또는 **별도 집계 엔티티** `config_version_propagation_sample {sample_id, version_id, consumer_type(trainer|evaluation|ingest), consumer_run_id, bound_at}`. 분기 리포트 생성기가 이 테이블에서 p95 자동 계산.
- 반대로 "활성 설정 버전 조회" 캐시가 있다면 캐시 무효화 이벤트도 샘플링 대상.

**[근거·출처]** Phase 1 §1 P2 지표표. 측정 분모·분자가 정의되지 않으면 p95라는 수치는 **계산 불가**하거나 **사후 조작 가능**해진다.

**[기대 효과]** C3(Dynamic Configuration 변경 즉시 반영)의 **실시간 모니터링**이 가능하며, 개선 궤적을 분기 리포트 §3.4 `metric_payload`에 포함할 근거가 생긴다.

---

### [필수-3] `class_assignment` "현재 유효" 선택 규칙과 변경 시 재검증 책임이 비어있다

**[개선 필요점]** §3.1의 `class_assignment`가 `valid_from/valid_to`로 이력을 기록하고 `label_source`로 출처를 구분하는 것은 훌륭하나, **snapshot 생성 시 "어느 assignment를 사용할 것인가"의 선택 규칙**과 **class_assignment가 바뀌었을 때 영향받는 live snapshot/release가 있는지 재검사하는 책임**이 명시되지 않는다. 특히 label change가 Bleed 후보 산출에 영향을 미치면 P3·P4 수치가 **은밀하게** 바뀔 수 있다.

**[구체적 제안]**:
- §3.1 `class_assignment` 테이블 아래 원칙 추가: "snapshot 생성 시 `snapshot.created_at <= assignment.valid_to OR valid_to IS NULL AND assignment.valid_from <= snapshot.created_at`인 레코드를 선택한다. snapshot은 선택된 assignment_id를 FK로 고정하므로 이후 assignment 변경이 snapshot item을 바꾸지 않는다."
- **Impact Analysis 책임 신설**: §2.3 Processing 소절 또는 §4에 "class_assignment 신규 레코드 발행 시, 영향받는 `active` 상태 model_release와 open `evaluation_run`을 자동 조회하여 `label_change_impact_report`를 생성한다. 보고는 승인 없이는 어떤 live 자료도 수정하지 않는다."
- `label_change_impact_report` 엔티티 신설 — 또는 기존 `quarterly_report`의 필수 항목 (5)에 "라벨 변경 영향 집계"를 추가.

**[근거·출처]** Phase 1 §1 P3 "Confusion Matrix 수집 완전성 100%"는 라벨 변경이 소급 적용되지 않을 때만 성립. 소급 변경되면 "같은 릴리스 평가"의 숫자가 뒤늦게 바뀌어 **감사 가능성**이 깨짐.

**[기대 효과]** C4(Bleed 자동 탐지·제외)와 C5(격리 저장소 회귀 재사용)의 **수치 재현성**이 소급 변경으로부터 보호된다.

---

### [필수-4] `field_feedback_event` 삭제 처리와 집계 보존의 분리가 스키마에서 불명확

**[개선 필요점]** §6.3에서 "이미지 삭제 시 이벤트·평가 통계의 익명화/유지 여부를 분리할 수 있게 바이너리와 집계 결과를 분리 저장한다"고 원칙은 명시했지만, **실제 스키마에서는 그 분리가 보이지 않는다**. `field_feedback_event.object_key: string(512) Nullable=예`, `retention_state: enum`만으로는:
- `retention_state=deleted`일 때 `object_key`가 NULL로 가는지, tombstone 참조로 바뀌는지 미정.
- `confusion_matrix_entry.sample_ref_hash`가 field 이벤트를 참조할 때, 바이너리 삭제 후 집계 수치의 **증명 가능성(provenance)**이 어떻게 유지되는지 미정.
- `quarterly_report`가 "삭제된 이미지가 포함된 과거 분기의 수치"를 어떻게 다루는지 미정 (사후 재계산 vs. 당시 결과 동결).

**[구체적 제안]**:
- `field_feedback_event` 테이블에 추가: `tombstone_ref: UUID|NULL FK→field_feedback_tombstone`. `object_key`는 NULL로 두되 삭제 증거는 별도 엔티티.
- **신규 엔티티** `field_feedback_tombstone {tombstone_id, original_object_key_hash, deleted_at, deleted_by, legal_basis_ref, consent_withdrawal_ref, backup_purged_at}`. 바이너리는 없고 삭제 증적만 보존.
- **집계 불변 원칙 명시**: `quarterly_report.metric_payload`와 `confusion_matrix_entry`는 **당시의 수치로 동결**되며, 삭제 발생 시에도 수치는 재계산하지 않는다. 다만 보고 뷰에 "이 집계의 N건이 이후 삭제됨" 표시.

**[근거·출처]** GDPR·개인정보보호법의 "삭제권 행사가 과거 집계 통계 폐기까지 요구하지 않음"의 일반 해석과 평가 수치의 **감사 가능성** 유지 요구는 양립 가능. Phase 1 §3 루프 폐곡선의 "데이터 이동 또는 클래스 제거는 승인 필수 + 모든 단계 출처 연결"과 정합.

**[기대 효과]** 삭제 요청이 와도 P1 Lab–Field Delta 과거 수치의 **재현 가능성**이 깨지지 않고, 법무 검토에서 "저장 구조가 정책을 수용 가능한가" 질문에 긍정으로 답할 수 있다.

---

### [권장-1] ingest-api와 admin-api 공통 ingest 로직의 서비스 계층 분리 원칙

**[개선 필요점]** §1.1에서 ingest-api(FastAPI, 피더·USDA 수용)와 admin-api(Spring, 운영자)가 **둘 다 ingest 작업을 생성**한다 (`POST /api/v1/ingests/items` vs `POST /admin-api/ingests/batches`). 두 API에 검증·중복 처리·큐잉 로직이 각각 들어가면 **드리프트** 위험이 크다.

**[구체적 제안]** §1에 원칙 추가: "ingest 검증·중복 판정·큐잉 로직은 Python 내부 서비스(`processing-worker` 또는 별도 `ingest-service` 모듈)에 단일 구현한다. ingest-api는 feeder/USDA 입력을 받는 얇은 어댑터이며, admin-api는 운영자 명령을 받아 **같은 내부 서비스**를 호출한다. 두 API는 인증 경계·입력 포맷 변환·감사 필드 부가만 담당한다."

**[근거·출처]** Phase 0 §5.4에서 지적한 admin-web의 "DOM 패치 누적"의 반대편 문제(백엔드 로직 중복). Spring과 FastAPI가 각각 비즈니스 로직을 가지면 수정 비용이 두 배.

**[기대 효과]** C8(코드·품질 기준)의 유지보수성 확보, 향후 Phase 3 리팩토링 시 로직 변경이 한 곳으로 집중.

---

### [권장-2] `training_run.iteration_no`와 `auto_pretrain_cycle` 상위 엔티티 도입

**[개선 필요점]** §3.3의 `training_run.parent_run_id`가 자동 반복 계보를 기록하지만, Phase 1 P5의 "격리 안정화 반복 번호" 지표를 계산하려면 **그래프 traversal**이 필요 (parent 체인을 거슬러 올라가며 반복 번호 산정). 이는 분기 리포트 집계 쿼리를 복잡하게 하고, 실수로 두 개의 독립 루프가 공통 조상을 가지면 그룹핑이 깨진다.

**[구체적 제안]**:
- `training_run`에 **비정규화 필드** `iteration_no: int` 추가 (같은 cycle 내에서 1부터 증가, 독립 run은 1).
- 또는 상위 엔티티 **`auto_pretrain_cycle`** 신설: `{cycle_id, target_classes[], quality_target, max_iterations, started_at, finished_at, termination_reason}`. `training_run.cycle_id`가 FK로 그룹핑. Phase 1 P5의 "격리 안정화 반복 번호"가 `cycle_id` 스코프에서 `MIN(iteration_no WHERE isolation_set_hash = prev_iteration.isolation_set_hash)`로 단순 쿼리로 산정 가능.

**[근거·출처]** Phase 1 §1 P5 "반복간 Δ 지표 3종"의 집계 효율. DB 비정규화는 분기 리포트 생성이 매번 복잡한 traversal을 수행하지 않게 한다.

**[기대 효과]** 분기 리포트 생성기(§4.6)가 Phase 1 궤적 지표를 **단순 집계 쿼리**로 산출.

---

### [권장-3] Release Gate가 "Device Agreement"를 자동 블로킹에 포함

**[개선 필요점]** §4.4(기기 런타임 재현)와 §4.7(TFLite 변환 검증)이 **각각 별도 서브모듈**로 설계됐지만, Phase 1 §1 P1의 "디바이스별 Agreement ≥95% 초기 목표"가 **Release Gate의 자동 블로킹 조건으로 묶여 있는지** 명시가 모호하다. §2.6 Release "품질 Gate"가 "기기 재현 검사" 통과를 요구한다고 하지만, 임계값·블로킹 플래그가 구체적이지 않다.

**[구체적 제안]** §4.7 끝 또는 §4.4에 추가: "`release_meta.gate_flags`에 `device_agreement_below_threshold: bool`과 함께 조합별 수치(`device_results: JSON`)를 저장한다. Phase 1 P1의 ≥95% 초기 목표에 미달한 **인증 기기 조합**이 1개라도 있으면 `active` 전환을 차단한다. 예외 승인은 §6.6의 규칙을 따른다." §2.6 Release Admin API 응답(`gate_status`)에도 이 플래그를 포함.

**[근거·출처]** Phase 1 §1 P1 "디바이스별 Agreement ≥95%". 지표가 Gate에 묶이지 않으면 "측정은 하되 영향 없음"이 되어 P1 측정축 4의 의미가 약해짐.

**[기대 효과]** C1(TFLite 클래스별 정확도)과 C2(양자화 정밀도 - 여기선 Float32 변환 일관성)가 **릴리스 차단**으로 자동 집행.

---

### [참고-1] `approval_event.evidence_hashes`에 object_key 레퍼런스 병기

**[참고]** §3.4 `approval_event.evidence_hashes: JSON<string[]>`는 증거 파일 해시만 저장한다. 사후 운영자가 승인 이력을 조회할 때 **실제 자료로 drill-down**하려면 object_storage의 저장 키가 필요. 해시만으로는 역조회가 어렵다.

**[구체적 제안]** `evidence_hashes`를 `evidence_refs: JSON<{hash, object_key, kind}[]>`로 확장. `kind`는 `confusion_matrix_snapshot | evaluation_result_json | release_artifact | field_feedback_batch` 등.

**[기대 효과]** 감사 시 승인 이벤트 → 근거 자료로 1-click drill-down 가능. 분기 리포트의 "승인·차단 이벤트와 미해결 조치" 항목이 **실제 근거 조회**가 되는 서비스로 상향.

---

### [참고-2] feeder 테스트 모드의 Golden 바이트 익스포저 최소화

**[참고]** §4.4의 "단말이 원본 이미지를 전송하지 않아도 Golden 재현은 가능하도록 Golden 바이트를 서명·수명 제한 다운로드로 제공"은 합리적이나, **Golden Set 전체가 외부 단말에 유출되면** 이후 "학습·평가·실 제품"의 분리 보장 의미가 희석될 수 있다. 특히 feeder가 공격받거나 유출되면 Golden이 복사될 수 있다.

**[구체적 제안]** 다음 중 하나를 참고:
- (옵션 A) 테스트 세션당 **인증 기기 조합별 샘플링된 subset**만 전송 (전체 Golden의 20~30%). 세션간 랜덤 샘플링하면 어떤 단일 세션도 전체를 얻지 못함.
- (옵션 B) 서버-측 "proxy 추론" 경로 — feeder가 Golden ID만 요청하고 서버가 feeder 쪽 TFLite 실행 환경을 흉내낸 추론 결과를 반환. Phase 1의 "디바이스 런타임 재현"이 약해지므로 옵션 A가 더 적합.

**[기대 효과]** Golden Set의 **자산 가치 보전**과 외부 노출 리스크 감소. 보안 운영 범위를 초과하는 결정이므로 "참고" 등급.

---

## C. 재작성 시 Codex에게 전달할 요약

**[필수 반영 4건]**
1. **Evaluation 오케스트레이션**: `evaluation_run` 엔티티 신설 + 트리거 규칙 (§2 또는 §4 신설 소절) + Release Gate에 "평가 완전성" 검사.
2. **Config 반영 지연 측정**: `training_run.config_version_bound_at` 또는 `config_version_propagation_sample` 엔티티 신설 — Phase 1 P2 p95 측정의 데이터 기반.
3. **`class_assignment` 선택 규칙 + 영향 분석 책임**: snapshot 생성 시 유효 assignment 선택 규칙 명시 + label change 발생 시 영향 자동 보고(`label_change_impact_report` 또는 분기 리포트 확장).
4. **field_feedback 삭제-집계 분리**: `field_feedback_tombstone` 엔티티 신설 + 집계 불변 원칙 명시 (confusion 행렬·분기 리포트는 당시 수치 동결).

**[권장 반영 3건]**
5. ingest 비즈니스 로직의 Python 내부 서비스 단일 구현 원칙 (§1 추가).
6. `training_run.iteration_no` 비정규화 또는 `auto_pretrain_cycle` 상위 엔티티 (§3 추가) — 분기 리포트 쿼리 단순화.
7. Release Gate에 Device Agreement 자동 블로킹 플래그(`device_agreement_below_threshold`)와 임계값 명시 (§4.4/§4.7 또는 §2.6).

**[참고 반영 2건, 재작성자 재량]**
8. `approval_event.evidence_hashes`를 `evidence_refs: JSON<{hash, object_key, kind}[]>`로 확장.
9. feeder 테스트 모드의 Golden 익스포저 최소화(세션당 샘플링 subset) — 보안 운영 범위 경계에 있으므로 재량.

**취합 주의**: 본 검토는 초안의 뼈대를 **강하게 긍정**하며, 모든 지적은 "스키마 또는 흐름의 작은 공백을 채우는" 성격이다. [필수] 4건은 Phase 1 지표의 **측정 가능성·수치 재현성·감사 가능성**이 아키텍처에서 보장되도록 하는 것이며, Gate 2 승인 요청에 반드시 반영되어야 한다.