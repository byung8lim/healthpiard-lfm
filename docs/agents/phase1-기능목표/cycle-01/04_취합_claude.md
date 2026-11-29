# Phase 1 Cycle 1 — 취합본 (Claude 오케스트레이터)

> 취합자: Claude (오케스트레이터) · 작성일: 2026-11-29
> 대상 사이클: Phase 1 Cycle 1 (Author=Codex / Reviewer=Claude)
> 산출물: `01_초안_codex.md` (33KB) · `02_검토_claude.md` (14KB) · `03_재작성_codex.md` (40KB)
> 결론: **사용자 Gate 1 승인 요청 가능**

---

## 1. 사이클 요약

Phase 1 Cycle 1은 AGENTS.md 4절의 홀수 사이클 순서(Codex 초안 → Claude 검토 → Codex 재작성 → Claude 취합)를 모두 수행했다.

- **Step 1 (Codex 초안)**: AGENTS.md 4.1 네 필수 항목(지표·설정·파이프라인·OOS) + Bleed 수식 2종 + 추적 매트릭스 + 출처 13건. Gate 0에서 확정된 8개 결정과 두 최상위 전제(플랫폼 비전, Lab→Field 재정의)를 설계에 반영.
- **Step 2 (Claude 검토)**: 잘된 점 6건, 개선 제안 9건 (필수 4 / 권장 3 / 참고 2). 각 제안은 피드백 구조(잘된 점 → 개선 필요점 → 구체적 제안 → 근거 → 기대 효과)를 준수.
- **Step 3 (Codex 재작성)**: 9건 모두 **[채택]**. 변경 로그 테이블을 문서 서두에 포함하고 각 반영 위치에 `(검토 번호: XX 반영)` 주석.
- **Step 4 (본 취합본)**: 반영 결과의 실제 반영 여부 재검증 + 열린 쟁점 명시 + Gate 1 제출.

---

## 2. 제안 처리 결과 (AGENTS.md 4절 분류)

Codex 재작성본의 변경 로그를 Claude가 **실제 반영 여부**로 재검증한 결과:

| 검토 번호 | 등급 | Codex 처리 | 반영 섹션 | Claude 재검증 결과 |
|---|---|---|---|---|
| **[필수-1]** P5 반복 궤적 지표 | 필수 | 채택 | §1 P5 | ✅ 확인 — Golden Top-1 Δ / Bleed 후보 수 변화 / 격리 안정화 반복 번호 3종 지표 추가, 각각 정의·측정 프로토콜·측정 주기 완비 |
| **[필수-2]** Lab–Field 라벨 2단계 확정 | 필수 | 채택 | §1 서두 + §3 루프 폐곡선 | ✅ 확인 — "1차 self-label 후 운영자 블라인드 검증" 원칙이 §1 서두 측정 전제에 명시, §3 현장 폐곡선과 연계 |
| **[필수-3]** Release Golden↔라벨맵 자동 검사 | 필수 | 채택 | §3 Release 품질 Gate | ✅ 확인 — (1)표본 커버리지 검사 (2)`release.goldenset.coverage_mismatch` 플래그 (3)승인 이벤트 ID 영속화 3항목 모두 반영 |
| **[필수-4]** P-공통 분기 품질 리포트 | 필수 | 채택 | §1 P-공통 (P1 다음 신설) | ✅ 확인 — 5종 필수 항목 · Gate(7일 이내, 모집단·버전·기간 기록) · 수용자(어드민 품질 책임자) · 후속 조치 모두 명시 |
| **[권장-1]** Config 네임스페이스 트랜잭션 | 권장 | 채택 | §2 서두 | ✅ 확인 — "동일 네임스페이스의 여러 키 변경은 하나의 버전 전환 트랜잭션" + 롤백 정책 명시 |
| **[권장-2]** Train 반복간 Snapshot 불변성 | 권장 | 채택 | §3 Train 어드민 개입 지점 | ✅ 확인 — "각 반복은 새 `snapshot_id` + 이전 Snapshot 불변 + 격리 자동 복귀 금지" 반영 |
| **[권장-3]** Bleed 수식 A 민감도 사전 분석 | 권장 | 채택 | §5 끝 | ✅ 확인 — "Phase 3 진입 전 과거/합성 Confusion Matrix로 `τF`·`τpair` 민감도 분석, 합성 결과는 실측으로 표시하지 않음" 명시 |
| **[참고-1]** feeder 설치별 랜덤 토큰 | 참고 | 채택 | §3 Loading 입출력 + 루프 폐곡선 | ✅ 확인 — `FieldFeedbackBatch.installation_token`로 스키마화, "OS 전역 식별자는 수집하지 않는다" 명시 |
| **[참고-2]** Bleed A→B 전환 데이터 기반 트리거 | 참고 | 채택 | §5 끝 | ✅ 확인 — "분기 검증 블라인드 판정 A 후보 중 60% 이상이 비-Bleed → B 병렬 비교 필수 검토", 분모 10개 미만 시 표본 부족 처리 명시 |

**요약**: 9건 **모두 [채택]**, **[보류]·[미반영] 없음**. 재작성본은 Cycle 2 승인 요청에 필요한 조건을 충족한다.

---

## 3. 재작성본의 추가적 질적 평가

Claude 재검증 과정에서 추가로 확인한 강점:

1. **"초기 운영 목표"와 "요구사항 확정값"의 수치 분리**가 재작성본에서도 유지됨 — 표에 임계값을 명시할 때마다 반복적으로 "제안값 / 업계 표준 아님"을 병기하여 측정 성숙도에 대한 투명성 유지.
2. **"미측정" 표기 원칙**: §1 P-공통 리포트 Gate에서 "값이 없으면 0으로 대체하지 않고 `미측정`과 사유를 기록"으로 명시 — 품질 리포트의 현실 왜곡을 구조적으로 차단.
3. **"분모 공개" 반복**: P5 통과율, Bleed 트리거 60% 등에서 분모 크기(표본 수)를 함께 공개하도록 강제 — 작은 분모로 과대 의미부여를 방지.
4. **승인 이벤트 ID의 메타 영속화**: Release Gate에서 Golden 버전·라벨 맵 해시·승인자·사유를 `ReleaseMeta.approvals[]`에 영속 — 운영자 승인 경계가 "표시"가 아닌 "증적"이 됨.

---

## 4. 남은 열린 쟁점 (Cycle 2 / Phase 2 이관)

Cycle 1 범위에서 **의도적으로** 확정하지 않은 항목 (재작성본 §7 "초안 단계의 미확정 항목" 통합 정리):

### 4.1 [Phase 2에서 확정] — 아키텍처 설계 레벨에서 해결
- Golden Set 최소 표본 수, 클래스 변경 이력의 승인 권한 세부값
- 디바이스 인증 매트릭스와 delegate 지원 목록
- 현장 이미지 보존·동의·삭제 법무 정책
- 격리 데이터 재사용의 개인정보 정책
- Dynamic Config 저장소 격리 수준과 동시 수정 충돌 정책
- Release Gate의 "예외 승인" 조건(불일치 클래스 허용 조건)
- 분기 품질 리포트의 보고 스키마와 수용자 권한 세부값

### 4.2 [Cycle 2 쟁점] — Phase 1 추가 사이클에서 재조정
- Lab–Field Delta 초기 목표 ≤10%p의 실측 기준선 확보 후 재조정
- 클래스 쌍별 F1의 정의와 0분모 처리 정책
- Bleed 수식 선택(A vs B 또는 병렬 유지) 및 임계값 `τF`·`τpair`·`δ` 확정
- 디바이스별 Agreement 95% 초기값의 실측 후 재조정
- 간섭 시각화 API p95 ≤2초 목표의 실측 후 재조정
- Config CRUD 반영 지연 p95 ≤60초의 실측 후 재조정
- Bleed A→B 전환 트리거 60%의 실측 후 재조정
- Bleed 수식 A의 사전 민감도 분석 결과 기반 기본값 재검토
- P5 "반복간 Δ 지표"의 개선 목표값(단순 측정 → 목표 임계로 승격 시점)

### 4.3 Codex의 자율 확장 항목 (선택적 반영)
- (해당 없음 — 모든 제안이 명시 반영됨)

---

## 5. 사용자 Gate 1 승인 요청

AGENTS.md §2에 따라 **Phase 1 → Phase 2 진입 전 사용자 승인 Gate 1**을 요청한다.

### 5.1 승인 요청 대상 결정 사항

사용자는 다음 중 하나로 응답:
- **(A) 승인**: Cycle 1 취합본을 Phase 1 최종본으로 확정하고 Phase 2(아키텍처 설계)로 진입.
- **(B) 조건부 승인 + Cycle 2 요청**: 승인하되 §4.2 Cycle 2 쟁점 중 특정 항목을 다음 사이클에서 다룰 것을 지시.
- **(C) 반려 + 지시**: 특정 섹션/결정에 수정을 요청. 수정 범위에 따라 Cycle 2(재작성·검토) 또는 원안 수정.

### 5.2 Phase 1 최종본 제출 범위

아래 세트가 Phase 1 최종 산출물이 된다 (Gate 1 승인 시):
- `docs/agents/phase1-기능목표/cycle-01/03_재작성_codex.md` — Phase 1 기능목표 본문
- `docs/agents/phase1-기능목표/cycle-01/04_취합_claude.md` — 본 취합본 (처리 결과와 쟁점 정리)
- `docs/agents/phase1-기능목표/cycle-01/05_승인기록.md` — 사용자 결정 기록 (Gate 승인 시 작성 완료)

### 5.3 Phase 2 진행 예정 (승인 시)

- Phase 2 Cycle 1(홀수 사이클)부터 시작: **Codex 초안 → Claude 검토 → Codex 재작성 → Claude 취합** (AGENTS.md 4절).
- *(초안본의 동일 소절에서 "짝수 사이클 / Claude 초안"으로 잘못 기재한 부분을 본 버전에서 정정함. AGENTS.md 4절 표 기준 Cycle 1=홀수=Codex 초안.)*
- Phase 2 필수 포함 항목 (AGENTS.md 4.2):
  1. System Component Diagram & Responsibilities
  2. Step-by-Step Data Pipeline 명세 (I/O, Storage Path, Admin APIs)
  3. Data Schema (Class, Image, Isolation Repository, Snapshot, Model Artifacts, Release Meta)
  4. Evaluation Engine (Confusion Matrix 기반 Bleed-Class 자동 탐지, TFLite PTQ 변환 검증)
  5. Requirement Traceability Matrix (P1~P8 vs. Architecture Components)
- Phase 1에서 넘긴 [Phase 2에서 확정] 7개 항목이 Phase 2 Cycle 1의 입력.

---

## 6. 오케스트레이터의 권고

- **"승인 (A)" 권고**: 재작성본은 Cycle 1에서 해결 가능한 모든 쟁점을 다루었고, 남은 쟁점은 성격상 Phase 2(아키텍처) 또는 Cycle 2(실측 재조정) 영역이다. 추가 Cycle 1 반복은 **한계 효용이 낮다**.
- 단, 사용자가 **(B) 조건부 승인**을 선택하여 Cycle 2에서 특정 쟁점(예: Bleed 수식 선택, P5 "반복 궤적" 목표값 승격 시점)을 선행 다루길 원하는 경우 충분히 합리적이다.
