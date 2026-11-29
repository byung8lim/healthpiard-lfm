# 쟁점-07 — 클래스 병합 후 release 처리: 다각도 분석 (Claude)

> 작성자: Claude · 작성일: 2026-11-29
> 쟁점 원 번호: V-1 치명 7.1
> 참조: Phase 2 §3.1 food_class_version, §4.9 label_change_impact, 쟁점-01 (Bleed 제외 모델 처리)
> 적용 개선: v3 선조사·검증/가정 분리·직교 3접근·구체 스키마

---

## 1. 공백 요약 (쉬운 말)

**상황**: 운영자가 두 음식 클래스를 하나로 합치기로 결정 (예: "참치김밥"과 "참치마요김밥" → 통합 "참치김밥").

**현재 설계 (Phase 2)**:
- `food_class_version.change_type='merge'` + `parent_class_ids` 신규 버전 생성 가능 (§3.1)
- `label_change_impact_report` 자동 생성 (§4.9) — 영향받는 active release·evaluation_run 조회
- "보고 생성만으로 live 릴리스나 기존 행렬을 변경하지 않는다" 원칙

**공백**:
- 영향 보고서는 생성되지만 **"그 다음 뭐 하는가"**가 비어있음
- **기존 active release**들을 어떻게 처리?
  - 유지? → 신규 release 나올 때까지 사용자는 **구 라벨 맵(두 클래스)**으로 계속 받음
  - 즉시 중단? → 사용자 서비스 끊김
  - 유예 기간? → 균형

**왜 중요한가**: 클래스 병합은 **운영 중 자주 발생**(유사 음식 통합·오인식 해결 등). 처리 방식이 모호하면 사용자 영향·운영 혼선.

---

## 2. v3 참조 선조사 결과

**v3에 클래스 병합 개념 자체 없음**:
- 쟁점-01 때 확인: v3는 `food_class.status='ACTIVE'`만 관리, 병합·버전 이력 없음
- 참조할 기존 구현 없음

**Phase 2에 이미 있는 것** (쟁점-01에서 보강됨):
- §3.1 `food_class.lifecycle_state: enum('draft', 'active', 'merged', 'retired')` — `merged` 상태 정의 있음
- §4.9 label_change_impact_report 자동 생성
- 쟁점-01 결정: "기존 release는 명시 신규 승인 전까지 유지, 활성 시 기존 deprecated" (Q2 ②)

**쟁점-01과 연관성**:
- 쟁점-01(Bleed 제외) 흐름: 라벨 변경 → 재학습 → 신규 release → 승인 → 기존 deprecated
- 쟁점-07(클래스 병합)도 **같은 흐름 재사용 가능** — "라벨 맵 변경 → 재학습 → 신규 release"

---

## 3. 직교 3가지 접근

### 접근 X — 명시 승인까지 유지 (Conservative Hold)

**축**: "기존 active release를 **운영자 명시 승인 전까지 그대로** 유지"

**뭘 하는가**:
1. 병합 승인 → 신규 `food_class_version{change_type='merge'}` 발행
2. `label_change_impact_report` 자동 생성 — 영향받는 active release·snapshot 리스트
3. 운영자 대시보드에 **"영향 받는 release N개" 알림**
4. 운영자가 **신규 release 발행 결정** 시 → 재학습 (쟁점-01 접근 C 재사용) → 신규 release 승인 → 기존 자동 deprecated
5. 운영자가 **결정 전까지** 기존 release 그대로 쓰임 (구 라벨 맵)

**구체 스키마**:
- 쟁점-01에서 이미 설계된 `training_run.trigger_reason` enum에 `class_merge` 추가
- `food_class_version` 발행 즉시 `label_change_impact_report` 자동 생성 (§4.9 기존 로직)
- 신규 API: `GET /admin-api/classes/merge-impacts?class_version_id=X` → 영향 분석 보고 조회
- 운영자 재학습 트리거: `POST /admin-api/training-runs {trigger_reason='class_merge', source_merge_version_id=X}`

**장점**:
- **사용자 영향 최소** — 구 모델 계속 작동
- **쟁점-01과 일관** — 이미 결정된 패턴 재사용
- 운영자 자유도 (재학습 타이밍 선택)

**단점**:
- **운영자가 잊으면 영원히 구 모델** 사용
- 구 라벨 맵과 신규 라벨 맵의 **혼재 기간** 길 수 있음
- 영향 보고서가 쌓이고 조치 안 됨

---

### 접근 Y — 자동 revoke (Aggressive Immediate)

**축**: "병합 승인 **즉시** 영향받는 기존 release 모두 revoke"

**뭘 하는가**:
1. 병합 승인 → 영향받는 active release를 **즉시 `revoked`** 전환
2. 쟁점-05 `/applicability` 응답이 `release_state='revoked'` 반환
3. 사용자 앱이 폴링 시 "이 모델 사용 중지" 안내
4. 운영자는 신규 release 급히 준비 필요

**구체 스키마**:
- `food_class_version` 발행 시 서버가 영향 release에 `status='revoked'` 트랜잭션
- `revoke_reason: 'class_merge'` 기록

**장점**:
- **데이터 일관성 최상** — 병합 이후 구 라벨 맵 추론 불가
- **운영 명확성** — "병합 승인 = 기존 release 즉시 종료"
- 신규 release 발행 압박 (운영자 조치 유도)

**단점**:
- **사용자 서비스 즉시 중단**
- 신규 release 준비 시간 전 "모델 없음" 공백 발생
- 사용자 신뢰 손상

---

### 접근 Z — 유예 기간 (Grace Period)

**축**: "병합 승인 시 기존 release에 **만료 시각** 설정, 유예 기간 동안 작동"

**뭘 하는가**:
1. 병합 승인 → 영향받는 active release에 `expires_at = now + grace_period` 설정 (기본 7일)
2. 유예 기간 동안 release는 계속 `active` 상태
3. 유예 기간 끝나면 자동 `revoked`
4. 유예 기간 중 신규 release 승인되면 즉시 전환

**구체 스키마**:
- `model_release.expires_at: datetime|null` 신규 필드
- 자동 revoke 작업: 매일 실행, `expires_at < now AND status='active'` 체크
- config 키: `release.merge_grace_period_days` (기본 7)

**장점**:
- **균형** — X의 유지와 Y의 자동 전환 사이
- 운영자가 신규 release 준비할 **시간 보장**
- 자동 revoke로 "잊음 방지"

**단점**:
- **유예 기간 설정값 임의** — 7일 근거 없음 (Codex가 쟁점-04·05에서 반복 지적)
- 7일 안에 신규 release 준비 못 하면 서비스 중단
- 복잡도 증가 (만료 체크 작업 추가)

---

## 4. 비교 표 (검증됨 / 가정)

| 기준 | X: 유지 | Y: 자동 revoke | Z: 유예 기간 |
|---|---|---|---|
| **사용자 영향** (가정) | ★★★ (영향 없음) | ★ (즉시 중단) | ★★ (유예 후 중단) |
| **데이터 일관성** (검증됨) | ★ (구·신 혼재) | ★★★ (즉시 통일) | ★★ (유예 중 혼재) |
| **쟁점-01과의 일관성** (검증됨) | ★★★ (동일 패턴) | ★ (다름) | ★★ (일부 다름) |
| **운영자 자유도** (가정) | ★★★ | ★ (급박) | ★★ |
| **"잊음" 방지** (가정) | ★ (알림만) | ★★★ (강제) | ★★ (자동 만료) |
| **구현 복잡도** (가정) | ★★★ (기존 패턴) | ★★ (revoke 로직) | ★ (만료 체크 추가) |
| **임의 숫자 포함** (검증됨) | 없음 | 없음 | **7일 임의** |
| **플랫폼 자동화 비전** (가정) | ★★ (수동 조치) | ★★★ (자동 집행) | ★★★ (유예 자동) |

---

## 5. 1차 추천 (최종 결정 전)

**추천: 접근 X (명시 승인까지 유지)** — 쟁점-01 일관성 + 사용자 영향 최소

**이유**:
1. **쟁점-01과 완전히 같은 패턴**:
   - 쟁점-01 "Bleed 제외" = 라벨 맵 변경 → 재학습 → 신규 release → 기존 deprecated
   - 쟁점-07 "클래스 병합" = 라벨 맵 변경 → 재학습 → 신규 release → 기존 deprecated
   - **동일 흐름 재사용**이 설계 단순성·구현 일관성 모두 유리
2. **사용자 영향 최소** — 구 모델 계속 작동, 끊김 없음
3. **Y의 "즉시 revoke"는 플랫폼 성숙도 이전에 과함** — 운영자가 신규 release 준비할 시간 필요
4. **Z의 "7일 유예"는 임의 숫자** — Codex가 쟁점-04·05에서 반복 지적한 함정

**"잊음" 방지 보완**:
- `label_change_impact_report`가 운영자 대시보드에 **지속 표시** (해결될 때까지)
- 영향 받는 release 수 → 분기 리포트에 포함 (쟁점-02 결정)
- config로 "미해결 impact report 경고" 자동 알림 가능

---

## 6. Phase 2 반영 상세

### 6.1 §3.1 `food_class_version` 기존 필드 활용

쟁점-01에서 이미 보강된 것 재사용:
- `change_type: enum('create', 'rename', 'merge', 'retire', 'reopen')` — merge 있음
- `parent_class_ids: JSON<UUID[]>` — 병합 원본 보관
- `approval_event_id` — 승인 증적

### 6.2 §3.3 `training_run.trigger_reason` enum 확장

쟁점-01에서 추가한 enum에 `class_merge` 추가:
```sql
trigger_reason ENUM(
  'user_request',
  'auto_pretrain_iteration',
  'bleed_exclusion',       -- 쟁점-01
  'class_merge'            -- 쟁점-07 신규
) NOT NULL
```

### 6.3 §4.9 label_change_impact_report 확장

기존 자동 생성 로직에 **병합 케이스 포함**:
- `food_class_version.change_type='merge'` 승인 시 → 자동 생성
- `affected_refs`에 영향받는 active release·snapshot·evaluation_run 리스트

### 6.4 §2.6 Release 흐름에 병합 처리 추가

```
병합 승인 (approval_event):
  1. food_class_version {change_type='merge', parent_class_ids=[...]} 생성
  2. food_class.lifecycle_state → 'merged' (병합된 원본 클래스)
  3. label_change_impact_report 자동 생성 (§4.9)
  4. 운영자 대시보드 알림

운영자 조치 결정:
  - "재학습 시작": POST /admin-api/training-runs {trigger_reason='class_merge', ...}
    → 쟁점-01 접근 C (분류기 재학습) 또는 A (전체 재학습) 선택
    → 신규 training_run 생성
    → 신규 release candidate
    → 운영자 승인
    → 활성화
    → 기존 active release 자동 `deprecated` (쟁점-01 Q2 결정과 일관)
```

### 6.5 Admin API

```
GET /admin-api/classes/{class_version_id}/merge-impact
  → 196 { label_change_impact_report, affected_releases: [...],
          affected_snapshots: [...], recommended_action: 'retrain' }

GET /admin-api/impact-reports?resolved=false
  → 미해결 영향 보고서 목록 (운영자 대시보드용)

POST /admin-api/training-runs
  { trigger_reason: 'class_merge',
    source_merge_version_id: UUID,
    phase_plan: 'classifier_only_finetune' | 'full_pretrain',
    ... }
```

### 6.6 "잊음" 방지 — 분기 리포트 포함

쟁점-02 분기 리포트의 5종 필수 항목에 추가:
- **미해결 label_change_impact_report 수** (병합·Bleed 제외 공통)
- 운영자 대시보드 상단 영구 알림

---

## 7. 가정 vs. 실측

| 항목 | 가정 | 실측 필요 |
|---|---|---|
| 운영자가 알림 보고 재학습 결정까지 평균 시간 | 하루~며칠 | Phase 3 운영 데이터 |
| 병합 케이스 발생 빈도 | 월 몇 건 | 실제 운영 |
| 미해결 보고서 누적 리스크 | 중간 | 대시보드 효과 측정 |

---

## 8. 남은 설계 질문 (사용자 결정)

### Q1. 기본 접근

- **선택지 ①**: X (명시 승인까지 유지, 쟁점-01 일관) (Claude 추천)
- **선택지 ②**: Y (자동 revoke, 데이터 일관성 우선)
- **선택지 ③**: Z (7일 유예 기간)

**Claude 추천**: **①** — 쟁점-01 패턴 재사용, 사용자 영향 최소, Codex가 쟁점-04·05에서 반복 지적한 "임의 숫자(7일)" 회피

### Q2. 재학습 방식 기본값

- **선택지 ①**: 쟁점-01 접근 C (분류기만 재학습) 기본, 운영자가 선택
- **선택지 ②**: 쟁점-01 접근 A (전체 재학습) 기본, 운영자가 선택
- **선택지 ③**: 매번 운영자 선택 (기본값 없음)

**Claude 추천**: **①** — 쟁점-01과 일관, 빠른 재학습이 운영 자동화에 유리

### Q3. "잊음" 방지 강도

- **선택지 ①**: 대시보드 알림만 (Claude 추천)
- **선택지 ②**: 미해결 N일 경과 시 운영자 이메일·알림 자동 발송
- **선택지 ③**: 미해결 N일 경과 시 자동 revoke (강제)

**Claude 추천**: **①** — 지금은 알림만, 강제 수단은 Phase 3 운영 데이터 보고 추가

---

## 9. 사용자 승인 요청

- **(가) 이대로 OK** — X 기본 + C 재학습 + 알림만. Q1=①, Q2=①, Q3=①
- **(나) 부분 수정**
- **(다) 접근 반대**
- **(라) 질문**

---

## 10. 승인 후 반영 사항

- §3.3 `training_run.trigger_reason` enum에 `class_merge` 추가
- §4.9 label_change_impact_report 자동 생성 로직에 merge 케이스 포함
- §2.6 Release 흐름에 병합 처리 단계 추가 (쟁점-01 패턴 재사용)
- §2 Admin API: `GET /classes/{id}/merge-impact`, `GET /impact-reports?resolved=false`
- 분기 리포트 필수 항목에 "미해결 label_change_impact_report 수" 추가
- `food_class_version.change_type='merge'` 승인 시 `label_change_impact_report` 자동 생성 명시
- 쟁점-01과 "라벨 맵 변경" 통합 흐름 재사용 (Bleed 제외·클래스 병합 공통 경로) 명시
- 기존 active release는 **자동 revoke 금지**, 신규 release 승인 활성화 시 자동 `deprecated`

## 11. Codex에게 핵심 질문 3개

1. **쟁점-01 "Bleed 제외"와 쟁점-07 "클래스 병합"의 라벨 맵 변경 흐름을 완전히 통합**해야 하는가, 아니면 trigger_reason만 다르고 별도 분기 문서화가 좋은가?
2. Z (7일 유예)가 운영 안정성에 **실제 필요한 경우**가 있는가? (예: 다중 테넌트 운영이면 유예가 필수?)
3. "미해결 보고서 누적" 대시보드 알림만으로 **충분한가**, 아니면 자동 에스컬레이션(일정 기간 후 운영자 이메일 등) 필요한가?
