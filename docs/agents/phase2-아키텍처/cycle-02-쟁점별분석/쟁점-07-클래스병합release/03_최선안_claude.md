# 쟁점-07 — 최선안 (Claude)

> 작성자: Claude · 작성일: 2026-11-29
> 입력: `01_다각도분석_claude.md`, `02_검토_codex.md`
> 결과: **사용자 재확인 필요** (Codex 지적으로 1차 추천 일부 수정)

---

## ⚠️ 중요한 변경 (1차 → 최선안)

Codex가 **재학습 방식 자동 고정 반대**와 **알림 상세 정보 요구**를 지적해 수정했습니다.

### 변경 1: 쟁점-01 접근 C "자동 기본값" 보류

**1차 제안**: 병합 시 기본 재학습 방식 = 접근 C (분류기만 재학습)

**Codex 반대 이유**: 병합은 **출력 차원과 라벨 매핑이 바뀜** — 두 클래스의 soft­max 출력을 하나로 합쳐야 하므로 Bleed 제외와는 다른 학습 설계 필요. C를 자동 고정하면 품질 리스크.

**수정안**: 병합 전용 학습 계획은 **Phase 2에서 입력·평가 요건만 정의**, 실제 알고리즘 선택은 운영자 판단 + Phase 3 실측.

### 변경 2: 알림의 상세 정보 요구

**1차 제안**: 대시보드 알림 (미해결 건수)

**Codex 지적**: 단순 배지는 안 읽힘. **담당자·상태·영향·경과 시간·다음 조치**까지 표시해야 실제 운영에 도움.

**수정안**: 알림 필드 명세 추가 + 분기 리포트에 추세 지표 추가.

### 변경 3: label_change_impact_report 상태 구분

**Codex 지적**: `resolved` 불리언 모호. "분석 완료" vs. "사용자 전환 완료"를 구분해야 대시보드 정확성 확보.

**수정안**: `resolved_state` enum으로 세분화.

---

## 1. 쉬운 말로 최종 요약

운영자가 두 음식 클래스를 합쳤을 때:

- **기본**: 접근 **X** — 기존 release는 운영자가 신규 승인할 때까지 유지
- **재학습**: 병합 전용 학습 계획 **별도 설계** (쟁점-01 C 자동 재사용 안 함)
- **상태 머신**: 쟁점-01과 **공통 흐름 재사용**하되 change handler(변경 처리기) 분리
- **알림**: 대시보드에 담당자·상태·경과 시간·영향·다음 조치 표시
- **유예 기간**: 완전 배제 (쟁점-04·05 임의 숫자 회피 원칙)

---

## 2. Codex 지적 전원 수용

| 항목 | 지적 | 수용 반영 |
|---|---|---|
| 공통 상태 머신 | 재사용 OK, 분기 분리 | `trigger_reason` 구분 + change handler 분리 |
| 재학습 방식 | C 자동 기본 반대 | 병합 전용 학습 계획 설계, C 자동 고정 금지 |
| Z 유예 기간 | 완전 배제 | 7일 유예 안 함 |
| 알림 상세 | 단순 배지 금지 | 담당자·상태·영향·경과시간·조치 포함 |
| 분기 보고 | 추세 지표 | 신규/해결/잔량 분리 기록 |
| resolved 모호 | "분석 완료 vs. 전환 완료" | enum으로 세분화 |
| label_change 매핑 | source→target 매핑 구조 | 보고서에 명시 |

---

## 3. 최종 설계

### 3.1 §4.9 `label_change_impact_report` 보강

**기존** (쟁점-01에서 보강됨):
```
report_id, assignment_id, scope_hash, affected_refs: JSON
```

**추가 필드**:
```sql
change_type ENUM('bleed_exclusion', 'class_merge') NOT NULL,
source_class_version_ids JSON<UUID[]> NOT NULL,  -- 병합 원본
target_class_version_id UUID NOT NULL FK→food_class_version,
label_mapping JSON NULL,  -- 병합 시 source→target 매핑
affected_image_count INT NOT NULL,
affected_golden_item_count INT NOT NULL,
recommended_training_plan ENUM('classifier_only_finetune', 'full_retrain', 'merge_specific') NOT NULL,
resolved_state ENUM('open', 'analysis_complete', 'training_in_progress', 'release_approved', 'user_transition_complete') NOT NULL,
assigned_to UUID NULL,  -- 담당자
last_state_changed_at DATETIME NOT NULL
```

### 3.2 §3.3 `training_run.trigger_reason` enum 확장

쟁점-01에서 이미 추가된 enum에 `class_merge` 추가:
```sql
trigger_reason ENUM(
  'user_request',
  'auto_pretrain_iteration',
  'bleed_exclusion',       -- 쟁점-01
  'class_merge'            -- 쟁점-07 신규
) NOT NULL
```

**병합 전용 학습 추적 필드** (쟁점-01 계보 필드 확장):
```sql
source_merge_version_id UUID NULL FK→food_class_version,
  -- 병합 승인된 version 참조 (trigger_reason='class_merge'일 때)
source_impact_report_id UUID NULL FK→label_change_impact_report
```

### 3.3 §2.6 Release 흐름에 병합 분기 추가

```
병합 승인:
  1. food_class_version {change_type='merge', parent_class_ids=[A,B], approval_event_id}
  2. 원본 food_class.lifecycle_state → 'merged'
  3. §4.9 자동 영향 분석 실행:
     - label_change_impact_report 생성
     - resolved_state='open'
     - affected_refs: 영향 active release·snapshot·evaluation_run·golden_set_version
  4. 운영자 대시보드 알림 (미해결 리스트에 추가)

운영자 조치:
  - impact report 확인 → 학습 계획 선택 (병합 전용 또는 운영자 판단)
  - POST /admin-api/training-runs {
      trigger_reason='class_merge',
      source_merge_version_id,
      source_impact_report_id,
      phase_plan: (운영자 선택),
      ... }
  - impact report.resolved_state → 'training_in_progress'
  - 학습 완료 → 신규 release candidate
  - 운영자 승인 → impact report.resolved_state → 'release_approved'
  - 활성화 시점:
    * 신규 release.status → 'active'
    * 영향받던 기존 active release → 'deprecated' (쟁점-01 일관, 설치 앱은 유지)
    * impact report.resolved_state → 'user_transition_complete'
  - 승인 없이 **자동 revoke 금지** (쟁점-01과 일관)
```

### 3.4 §2 Admin API 보강

```
GET /admin-api/classes/{class_version_id}/merge-impact
  → 196 { label_change_impact_report }

GET /admin-api/impact-reports?resolved_state=open,analysis_complete,training_in_progress
  → 미해결 보고서 목록 (운영자 대시보드용)
  → 응답 필드 포함:
    - report_id, change_type
    - source/target class_version_ids
    - affected_releases: [{release_id, tenant_info?, active_since}]
    - assigned_to, last_state_changed_at
    - elapsed_hours (경과 시간)
    - recommended_training_plan
    - current_training_run_id (있다면)
    - new_release_candidate_id (있다면)

PATCH /admin-api/impact-reports/{id}/assign
  { assigned_to: UUID } → 담당자 할당

PATCH /admin-api/impact-reports/{id}/state
  { resolved_state: enum } → 상태 전이 (서비스 레이어가 검증)
```

### 3.5 분기 품질 리포트에 추세 추가 (쟁점-02 §5 보강)

쟁점-02 분기 리포트 5종 필수 항목 중 "라벨 변경 영향 집계"를 세분화:
- 기간 시작 미해결 수
- 기간 중 신규 수
- 기간 중 해결 수 (state='user_transition_complete' 도달)
- 기간 종료 잔량
- 유형별(bleed·merge) 분포
- 가장 오래 열린 보고의 경과 시간
- 다음 분기 조치 계획

### 3.6 병합 전용 학습 계획 Phase 2 입력·평가 요건

Codex 지적 반영 — Phase 2는 **알고리즘 선택 안 함**, 요건만 명시:

**입력 요건**:
- 병합 전 각 부모 클래스의 모든 학습 이미지가 target class_version_id로 **재라벨링된 새 snapshot**
- 재라벨링 이력은 `class_assignment`에 신규 레코드로 기록 (기존 assignment valid_to 설정)
- `label_change_impact_report.label_mapping`에 source→target 매핑 명시

**평가 요건**:
- 새 모델의 Golden 평가에서 target class에 대한 지표 측정
- 부모 클래스 전체 분기의 혼동 행렬 비교 (병합 전 vs. 병합 후)
- Golden Set 커버리지 재검증 (쟁점-06 insufficient_support 체크 적용)

**학습 알고리즘 선택**:
- [Phase 3에서 확정] — Phase 2는 요건만, 실제 알고리즘은 실측 후 결정
- 운영자가 쟁점-01 접근 C·A 중 선택하거나 병합 전용 알고리즘 사용

---

## 4. 가정 vs. 실측

| 항목 | 가정 | 실측 필요 |
|---|---|---|
| 알림 상세 정보가 운영자 처리에 도움 | 참 | UX 측정 |
| 병합 발생 빈도 | 월 수회 | 운영 데이터 |
| C vs. 병합 전용 학습 성능 차이 | C가 부족할 수 있음 | Phase 3 실측 |

---

## 5. 남은 설계 질문 (사용자 결정)

### Q1. 공통 흐름 재사용 범위

- **선택지 ①**: **상태 머신 재사용 + change handler 분리** (Codex·Claude 추천)
- **선택지 ②**: 완전 통합 (`trigger_reason`만 다르고 모든 로직 동일)
- **선택지 ③**: 완전 분리

**Claude 추천**: **①** — 설계 단순성과 정확성 균형

### Q2. 병합 재학습 방식

- **선택지 ①**: **Phase 2에는 요건만 정의**, 알고리즘은 운영자 선택 + Phase 3 확정 (Codex·Claude 추천)
- **선택지 ②**: 쟁점-01 C를 자동 기본값으로 설정 (1차 Claude 추천)
- **선택지 ③**: 지금 전용 알고리즘 설계

**Claude 추천**: **①** — 병합은 출력 차원 변경이라 Bleed 제외와 다른 리스크, 실측 전 알고리즘 고정 위험

### Q3. 알림 상세 범위

- **선택지 ①**: Codex 권고대로 **담당자·상태·경과·영향·다음 조치 포함** (Claude 추천)
- **선택지 ②**: 단순 미해결 건수만

**Claude 추천**: **①** — 단순 배지는 실무에서 안 읽힘

---

## 6. 사용자 승인 요청

- **(가) 수정된 추천 OK** — Codex 지적 전원 수용. Q1=①, Q2=①, Q3=①
- **(나) 부분 수정** — Q1/Q2/Q3 바꾸고 싶음
- **(다) 접근 반대**

---

## 7. 승인 후 반영 사항 (마지막 쟁점)

- §4.9 `label_change_impact_report` 10필드 확장 (change_type, source/target, label_mapping, affected 수, recommended_training_plan, resolved_state enum, assigned_to, last_state_changed_at)
- §3.3 `training_run.trigger_reason`에 `class_merge` + source_merge_version_id + source_impact_report_id
- §2.6 Release 흐름에 병합 분기 추가 (쟁점-01 상태 머신 재사용, change handler 분리)
- §2 신규 API: /classes/{id}/merge-impact, /impact-reports, PATCH /impact-reports/{id}/assign/state
- 분기 품질 리포트의 "라벨 변경 영향 집계"를 신규/해결/잔량 세분화 (쟁점-02 §5 보강)
- 병합 전용 학습 입력·평가 요건 명시 (알고리즘은 [Phase 3에서 확정])
- 운영자 승인 전 자동 revoke 금지, 활성화 시 기존 deprecated
