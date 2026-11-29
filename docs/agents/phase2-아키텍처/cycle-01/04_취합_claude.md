# Phase 2 Cycle 1 — 취합본 (Claude 오케스트레이터)

> 취합자: Claude (오케스트레이터) · 작성일: 2026-11-29
> 대상 사이클: Phase 2 Cycle 1 (Author=Codex / Reviewer=Claude)
> 산출물: `01_초안_codex.md` (74 KB · 576줄) · `02_검토_claude.md` (18 KB) · `03_재작성_codex.md` (88 KB · 652줄)
> 결론: **사용자 Gate 2 승인 요청 가능**

---

## 1. 사이클 요약

Phase 2 Cycle 1은 AGENTS.md §4 홀수 사이클 순서(Codex 초안 → Claude 검토 → Codex 재작성 → Claude 취합)를 완료했다.

- **Step 1 (Codex 초안)**: §4.2 다섯 필수 항목 + 7 이관 쟁점 + OOS + 출처 모두 포함. 15개 컴포넌트·20여 개 엔티티·7 서브모듈 Evaluation Engine.
- **Step 2 (Claude 검토)**: 잘된 점 6건, 개선 제안 9건 (필수 4 / 권장 3 / 참고 2). 제안은 **"스키마 또는 흐름의 작은 공백"** 중심.
- **Step 3 (Codex 재작성)**: 9건 **모두 [채택]**. 변경 로그 테이블 명시 + 각 반영 위치에 `(검토 번호: XX 반영)` 주석.
- **Step 4 (본 취합본)**: 실제 반영 여부 재검증 + Phase 3 이관 쟁점 정리 + Gate 2 제출.

---

## 2. 제안 처리 결과 재검증 (AGENTS.md §4)

| 검토 번호 | 등급 | Codex 처리 | 반영 섹션 | Claude 재검증 결과 |
|---|---|---|---|---|
| **[필수-1]** Evaluation 오케스트레이션 체인 | 필수 | [채택] | §2.6, §3.3, §4 | ✅ 확인 — `evaluation_run` 엔티티(§3.3 10필드) + 자동 트리거 규칙(training_run 성공 → Golden/TFLite/계약 병렬 트리거, Golden 성공 → Bleed 트리거) + Release `release_meta.gate_flags`에 evaluation ID 리스트 |
| **[필수-2]** Config 반영 지연 측정 포인트 | 필수 | [채택] | §3.3, §4.6 | ✅ 확인 — `training_run.config_version_bound_at` 필드 + `config_version_propagation_sample` 엔티티로 trainer·평가·수집 consumer 모두 샘플링. p95 산출식 `bound_at - published_at` 명시 |
| **[필수-3]** class_assignment 선택 규칙 + 영향 분석 | 필수 | [채택] | §2.4, §2.3, §3.1, §4.6 | ✅ 확인 — snapshot 생성 시 유효 assignment 선택 규칙 명시 + `label_change_impact_report` 엔티티 신설 + Processing 단계에서 "활성 릴리스·진행 중 평가 자동 조회" 책임 부여 |
| **[필수-4]** field_feedback 삭제-집계 분리 | 필수 | [채택] | §2.7, §3.4, §4.6 | ✅ 확인 — `field_feedback_tombstone` 엔티티(tombstone_id, original_object_key_hash, deleted_at, deleted_by, legal_basis_ref, backup_purged_at) + `field_feedback_event.tombstone_ref` FK + 집계 불변 원칙(confusion 행렬·분기 리포트 당시 수치 동결) |
| **[권장-1]** ingest 로직 단일 서비스 | 권장 | [채택] | §1.1, §2.2 | ✅ 확인 — "수집 비즈니스 규칙을 단일 Python 내부 서비스에 둔다. admin-api·ingest-api는 어댑터" 명시 |
| **[권장-2]** iteration_no 비정규화 / auto_pretrain_cycle | 권장 | [채택] | §3.3, §4.6 | ✅ 확인 — `auto_pretrain_cycle` 상위 엔티티(target_classes, quality_target, max_iterations, termination_reason) + `training_run.cycle_id` FK + `iteration_no` 비정규화 |
| **[권장-3]** Device Agreement 자동 블로킹 | 권장 | [채택] | §2.6, §4.4, §4.7 | ✅ 확인 — `release_meta.gate_flags.device_agreement_below_threshold` 플래그 + 조합별 수치 저장 + 자동 차단 로직 |
| **[참고-1]** evidence_refs 확장 | 참고 | [채택] | §3.4 | ✅ 확인 — `approval_event.evidence_refs: JSON<{hash, object_key, kind}[]>`로 확장 |
| **[참고-2]** Golden 익스포저 최소화 | 참고 | [채택] | §4.4 | ✅ 확인 — "테스트 세션별 Golden 표본 묶음 제한" 원칙 + 샘플링 정책은 [Cycle 2 쟁점]으로 표시 |

**요약**: 9건 **모두 [채택]**, **[보류]·[미반영] 없음**. Phase 2 Cycle 1의 재작성 품질이 Gate 2 승인 요청 요건을 충족한다.

---

## 3. 재작성본의 질적 추가 평가

Claude 재검증 과정에서 추가로 확인한 강점:

1. **Phase 1 지표가 아키텍처에서 "측정 가능한 쌍"으로 전환됨**: Phase 1의 p95 ≤60초 지표가 Phase 2에서 `published_at`/`bound_at` **쌍 기록**으로, Lab–Field Delta가 `golden_item` ↔ `field_feedback_event.score_vector` **동일 입력 쌍**으로 구체화. "측정 가능성"이 아키텍처 레벨에서 보증.
2. **승인 경계의 자동 집행**: `release_meta.gate_flags`가 평가 완전성·커버리지 불일치·디바이스 미달·계약 불일치·삭제 영향 등 모든 자동 차단 사유를 통합 플래그 테이블로 제공 — 운영자 승인이 "표시"가 아닌 "증적"이 됨.
3. **반복 사이클 그룹핑의 자연스러운 쿼리 가능성**: `auto_pretrain_cycle` 상위 엔티티로 Phase 1 P5의 "반복간 Δ 지표 3종"이 **단순 집계 쿼리**로 산출되며, 독립 실행(`cycle_id=null`)과 자동 반복(`cycle_id≠null, iteration_no≥1`)이 명확히 구분.
4. **삭제 증적의 법무-운영 분리**: `field_feedback_tombstone`이 바이너리는 없고 삭제 증거(`original_object_key_hash`, `legal_basis_ref`, `backup_purged_at`)만 보존 — 삭제 요청 수용과 집계 감사 가능성 동시 보증.
5. **마이그레이션 전략의 현실성**: §2.8 config shadow-read가 "비교 읽기로 차이 기록 → 승인 발행 → 구 저장소 쓰기 차단"의 **5단계** 순서를 명시. v3 운영을 중단 없이 전환 가능.

---

## 4. 남은 열린 쟁점 (Phase 3 / Cycle 2 이관)

### 4.1 [Phase 3에서 확정] — 구현 단계에서 결정될 세부
- 코드 패키지 레이아웃, 모듈 디렉토리, 빌드 시스템, 의존성 고정, CI 설계
- Kubernetes/Docker 토폴로지, 운영 배포·롤백 프로토콜, 용량 산정·비용 추정
- MySQL 격리 수준·잠금 충돌 오류 포맷·캐시 무효화/반영 시간 세부
- API 인증 프로토콜 세부, 비밀값 보관·키 순환, 네트워크 방화벽·침해 대응
- 객체 저장소의 물리 삭제·백업 만료·전파 순서
- `quality_owner` 그룹, 수용자 대리·부재 처리, 보고 배포 대상·내보내기 권한
- isolation 접근 승인자 분리, presigned 링크 수명, 대량 추출 제한, 운영 감사 알림
- API 오류 코드·리트라이 설정값·페이지네이션
- feeder 테스트 모드의 Golden 세션당 샘플링 비율(참고-2 관련)의 구체 수치

### 4.2 [Cycle 2 쟁점] — Phase 추가 사이클에서 재조정될 수치/정책
- Golden 클래스별 최소 표본 수, 불균형 클래스 표본 배분, 신뢰구간 기준
- Lab–Field Delta 초기 목표 ≤10%p의 실측 기준선 확보 후 재조정
- 디바이스별 Agreement 95% 초기값의 실측 후 재조정
- 간섭 시각화 API p95 ≤2초 목표의 실측 후 재조정
- Config CRUD 반영 지연 p95 ≤60초의 실측 후 재조정
- Bleed 수식 A의 사전 민감도 분석 후 임계값 재검토 (`τF`, `τpair`)
- Bleed A→B 전환 트리거 60%의 실측 후 재조정
- 지원 기기·OS·delegate 목록 및 평가 주기
- 전처리 수치 허용오차, 경계 벡터의 최종 출력, 지표 0분모 정책
- Release 예외의 수치 하한·다중 승인 인원·만료값
- 클래스 변경 승인 역할의 실제 사용자 그룹 매핑

### 4.3 법무/정책 영역 (설계 범위 밖)
- 현장 원본의 법적 보존·삭제 기간·동의 문구·관할별 적법 근거 — 법무가 결정. 아키텍처는 **수용 구조만** 제공.

---

## 5. 사용자 Gate 2 승인 요청

AGENTS.md §2에 따라 **Phase 2 → Phase 3 진입 전 사용자 승인 Gate 2**를 요청한다.

### 5.1 승인 요청 대상 결정 사항

사용자는 다음 중 하나로 응답:
- **(A) 승인**: Cycle 1 취합본을 Phase 2 최종본으로 확정하고 Phase 3(리팩토링·구현)로 진입.
- **(B) 조건부 승인 + Cycle 2 요청**: 승인하되 §4.2 Cycle 2 쟁점 중 특정 항목을 다음 사이클에서 다룰 것을 지시.
- **(C) 반려 + 지시**: 특정 섹션/결정에 수정을 요청. 수정 범위에 따라 Cycle 2(재작성·검토) 또는 원안 수정.

### 5.2 Phase 2 최종본 제출 범위

Gate 2 승인 시 다음 세트가 Phase 2 최종 산출물이 된다:
- `docs/agents/phase2-아키텍처/cycle-01/03_재작성_codex.md` — Phase 2 아키텍처 본문 (88 KB)
- `docs/agents/phase2-아키텍처/cycle-01/04_취합_claude.md` — 본 취합본
- `docs/agents/phase2-아키텍처/cycle-01/05_승인기록.md` — 사용자 결정 기록

### 5.3 Phase 3 진행 예정 (승인 시)

- Phase 3는 **리팩토링 워크플로** (AGENTS.md §5). 문서 사이클과 달리 **구현 사이클**이며 역할은:
  - Cycle 1, 3, 5 (홀수): 리팩토링=Codex, 검토=Claude, 완료 판단 보고=Claude
  - Cycle 2, 4 (짝수): 리팩토링=Claude, 검토=Codex, 완료 판단 보고=Codex
- 각 사이클은 **승인된 아키텍처의 모듈 단위**로 분할되고, **독립 Git 브랜치**를 생성(`refactor/cycle-01`, ...)하며, 완료 판단 기준표 C1~C9(AGENTS.md §6)을 업데이트.
- Phase 3 Cycle 1의 범위 분할은 사용자가 지정하거나 오케스트레이터가 제안(예: 데이터 레이어 → 평가 엔진 → 운영 API → feeder 순).

### 5.4 Phase 3 모듈 분할 제안 (승인 시 참고)

재작성본의 §3 스키마와 §1 컴포넌트를 바탕으로 **사이클 범위 제안**:

| 사이클 | 범위 | 핵심 산출 |
|---|---|---|
| Cycle 1 (Codex) | 데이터 레이어 — 스키마 마이그레이션 + config-registry + approval-ledger + pipeline_run_ledger + isolation 기본 거부 | 신규 테이블·FK·MySQL 트랜잭션 원자화, v3 pipeline_policy↔v4 config 매핑 shadow-read |
| Cycle 2 (Claude) | Evaluation Engine 7 서브모듈 + `evaluation_run` 오케스트레이션 | Golden 러너, 혼동 행렬 영속, Bleed 수식 A, 계약 적합성, 디바이스 재현, 분기 리포트 생성기 |
| Cycle 3 (Codex) | 파이프라인 워크플로 — Loading/Processing/Snapshot/Train 상태머신 + `auto_pretrain_cycle` + `label_change_impact_report` | 상태 전이 원장, 자동 반복 궤적 지표 수집, 영향 분석 자동화 |
| Cycle 4 (Claude) | Release Builder + feeder 테스트 모드 + field_feedback 폐곡선 | Golden 익스포저 세션 제한, self-label + 블라인드 2단계, tombstone 생성 |
| Cycle 5 (Codex) | Admin UI 재구성 + 분기 리포트 UI + 운영 승인 흐름 | MutationObserver 전량 폐기, 컴포넌트 재구성, `evidence_refs` drill-down |

---

## 6. 오케스트레이터 권고

**"승인 (A)" 권고**: 재작성본은 초안 대비 **측정 가능성·수치 재현성·감사 가능성**을 아키텍처 레벨에서 구체화했고, Claude 검토 9건 전원을 명시적 스키마·플로우 변경으로 수용했다. Phase 1 지표 ↔ Phase 2 데이터 수집 포인트 매핑이 **쌍으로 일치**하는 상태 — Phase 3 구현의 **대상 명세가 충분히 결정됨**.

Cycle 2 쟁점들은 성격상 **실측 기준선 확보 후 조정**되는 수치이며, 지금 사이클을 추가 반복해 결정하기에는 **증거가 부족**하다. Phase 3 구현 결과를 돌려 첫 기준선을 받고 Phase 2 Cycle 2 또는 Phase 3 중간 Gate에서 조정하는 것이 효율적이다.

단, 사용자가 **(B) 조건부 승인**을 선택하여 특정 쟁점(예: Bleed 수식 사전 민감도 분석 선행, 초기 디바이스 지원 목록 선정)을 **Phase 3 진입 전에 다루고 싶다면** 합리적이다.
