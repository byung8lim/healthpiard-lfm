# 쟁점-02 — 맹검 검증 서버 집행: 다각도 분석 (Claude)

> 작성자: Claude · 작성일: 2026-11-29
> 쟁점 원 번호: V-1 치명 4.1
> 참조: Phase 2 §2.7, §3.4 (`field_feedback_event`, `field_feedback_verification`), V-1 §1.3 B.5
> 적용 개선 (쟁점-01 교훈): v3 선조사·검증/가정 분리·직교 3접근·구체 스키마

---

## 1. 공백 요약 (쉬운 말)

**상황**: 스마트폰에서 들어온 테스트 결과를 운영자가 다시 확인(맹검 검증)할 때, **답(모델 예측·사용자가 적은 라벨)을 가리고** 운영자가 사진만 보고 정답을 적어야 합니다.

**문제**: Phase 2에는 "맹검 검증을 한다"는 원칙과 `blinded=true` 상태 필드만 있고, **실제로 답을 어떻게 숨기는지**가 안 적혀 있습니다.

**왜 중요한가**: 답을 **서버가 안 숨기고 화면만 가리면** 운영자가 Chrome DevTools(개발자 도구)로 숨겨진 값을 쉽게 볼 수 있어 맹검이 무의미해집니다. 무의미한 맹검은 Phase 1의 Lab→Field 격차 측정 신뢰도를 흔듭니다.

---

## 2. v3 참조 선조사 결과

**v3에 해당 기능 없음**. 확인 결과:
- v3 feeder는 **이미지 업로드만** (`feeder/lib/main.dart:37-50`), 추론 결과 피드백 미구현
- v3 admin-server는 이미지별 PASS/REJECT 토글만 있음 (`admin-server/frontend/src/image-review-enhancements.js`), 맹검 검증 개념 없음
- 따라서 **v4 신규 설계**이며 v3 코드 패턴을 재활용할 수 없음

**함의**: 참조할 기존 구현이 없으므로 이번 설계 선택이 **구현자에게 그대로 전달**됨. 모호한 결정이 남으면 보안 취약점으로 직결.

---

## 3. 직교적인 3가지 접근

세 접근은 서로 다른 **설계 축**을 가집니다.

### 접근 X — API 자체 분리 (경로 분리)

**축**: "같은 데이터를 보는 API를 **URL 자체를 쪼개서** 분리"

**뭘 하는가**:
- `GET /admin-api/field-feedback/{event_id}/for-verification`: 검증자가 호출. 응답에 **예측 라벨·self-label 없음**. 사진·메타(기기·시각·릴리스)만.
- `GET /admin-api/field-feedback/{event_id}/full-view`: 검증 완료 후 조회용. 모든 필드 포함.
- 검증자의 세션은 `/for-verification`만 호출 가능. `/full-view`는 **권한 부족으로 거부**.

**신규 스키마·API**:
```
GET /admin-api/field-feedback/{event_id}/for-verification
  → 200 { event_id, release_id, input_image_url, captured_at,
          device_meta: { os, model }, contract_hash }
  (predicted_class, self_label은 응답에 포함 안 됨)

GET /admin-api/field-feedback/{event_id}/full-view
  → 200 { 위 필드 전부 + predicted_class_version_id,
          self_label_version_id, score_vector }
  (verifier 역할은 403 Forbidden)

POST /admin-api/field-feedback/{event_id}/blind-verifications
  { verified_class_id, decision, reason }
  → 201 { verification_id }
  (이후 full-view 접근 가능해지는 조건: 본인의 verification 완료)
```

**필드 변경 없음** (Phase 2 §3.4 유지)

---

### 접근 Y — 응답 필드 필터 (단일 API)

**축**: "하나의 API, 서버가 **응답에서 필드를 지워** 가린 뷰 제공"

**뭘 하는가**:
- `GET /admin-api/field-feedback/{event_id}?verification_mode=blinded|full`
- 서버가 `verification_mode` 파라미터 + 세션 사용자 상태 + 이벤트 검증 상태를 보고 **응답 필드를 동적으로 결정**:
  - `blinded`: 예측·self-label 응답 제외
  - `full`: 포함 (단, 사용자 역할이 full-view 권한 있을 때만)

**신규 스키마·API**:
```
GET /admin-api/field-feedback/{event_id}?verification_mode=blinded
  → 200 { event_id, release_id, input_image_url, ...,
          predicted_class: null, self_label: null,
          score_vector: null,
          _mode: "blinded" }

GET /admin-api/field-feedback/{event_id}?verification_mode=full
  → 200 { 전체 필드 }
  (권한 없는 사용자가 full 요청 시 응답은 blinded 자동 적용)
```

**신규 필드**:
- `field_feedback_event._response_mode_at_serve: enum('blinded', 'full')` — 응답 시점에 어느 모드였는지 기록 (감사용, 테이블에 영속 저장 X, 로그에만)

---

### 접근 Z — 역할 기반 접근 통제 (RBAC)

**축**: "운영자 **역할을 쪼개어** 가린 뷰만 보는 역할 생성"

**뭘 하는가**:
- 운영자 역할에 **`feedback_verifier`** 신규 추가 (기존 역할에 추가되는 새 역할)
- `feedback_verifier`는 field_feedback 테이블의 **특정 컬럼만** 읽을 수 있음 (DB 또는 API 미들웨어 레벨에서 집행)
- **quality_owner** 등 다른 역할은 전체 접근
- 검증자가 `/full-view`에 접근하려 하면 역할 미스매치로 거부

**신규 스키마·API**:
```
운영자 역할 enum에 'feedback_verifier' 추가
→ admin-api 미들웨어가 요청마다 역할 확인
→ feedback_verifier는 응답 빌드 시 자동으로 predicted/self_label 필드 제거

GET /admin-api/field-feedback/{event_id}
  → 200 (feedback_verifier 세션이면 자동으로 가린 응답)
  → 200 (quality_owner 세션이면 전체 응답)
```

**신규 필드**:
- `operator_role` 테이블 (Phase 2 §3.4에 없음. 신규): `{role_id, role_name, permissions: JSON, created_at}`
- `operator_role_assignment` (신규): `{assignment_id, operator_id, role_id, scope, expires_at, granted_by}`

---

## 4. 비교 표 (검증됨 / 가정 명시)

| 기준 | X: API 분리 | Y: 응답 필터 | Z: 역할 분리 |
|---|---|---|---|
| **보안 강도** (검증됨) | ★★★ 경로 다름 → URL 외부 노출로도 못 봄 | ★★ 서버 로직 버그 시 필드 유출 위험 | ★★★ 역할 체크 미들웨어 통과 전엔 못 봄 |
| **구현 복잡도** (가정) | ★★ 라우트 하나 추가 | ★ 기존 API에 파라미터만 추가 | ★★★ 역할·권한 체계 전체 구축 필요 |
| **운영자 UX** (가정) | ★★★ 명확 (검증 모드와 조회 모드 분리) | ★★ 같은 화면 쓰면서 모드 토글 | ★★ 로그인 시 역할에 따라 뷰 결정 |
| **감사 가능성** (검증됨) | ★★★ 어느 API를 호출했는지 로그로 명확 | ★★ `_mode` 로그 기록 필요 (별도 설계) | ★★★ 역할 사용 로그로 추적 |
| **Phase 2 영향 범위** (검증됨) | §2.7 API 명세에 1개 추가 | §2.7에 파라미터 설명 추가 | §3.4에 **신규 테이블 2개**, §1.1 admin-api 권한 체계 전반 |
| **데이터 유출 리스크** (가정 — 구현 품질 의존) | 낮음 (경로 자체가 분리) | 중 (코드 버그 시 유출) | 낮음 (미들웨어 통과 전 차단) |
| **운영자 역할 변경 유연성** (가정) | ★★ 역할 추가 없이도 작동 | ★★ 역할 추가 없이도 작동 | ★ 역할 체계 확장 필요 |
| **Chrome DevTools 우회 가능?** (검증됨) | 불가 (응답에 필드 아예 없음) | 불가 (서버 측 필터) | 불가 (역할 미들웨어가 서버에서 처리) |
| **감시 테스트 쉬움** (검증됨) | ★★★ 응답 JSON 보면 필드 없음 바로 확인 | ★★ 응답 필드 있으면 null인지 체크 필요 | ★★ 역할별로 테스트 세션 필요 |

**검증됨** = Phase 2 설계·공식 보안 모델 기반으로 사실 판정 가능
**가정** = 운영 실측 전 추정

---

## 5. 각 접근의 Phase 2 반영 상세

### 접근 X 반영

**§2.7 Admin APIs 수정**:
```diff
- `GET /admin-api/field-feedback?release_id=...&status=...` → 목록
+ `GET /admin-api/field-feedback?release_id=...&status=...&role_view=verifier|owner` → 목록 (role_view에 따라 응답 필드 차등)
+ `GET /admin-api/field-feedback/{event_id}/for-verification` → 가린 단일 이벤트 (신규)
+ `GET /admin-api/field-feedback/{event_id}/full-view` → 전체 단일 이벤트 (기존 접근 패턴을 명확화)
  `POST /admin-api/field-feedback/{event_id}/blind-verifications` → 검증 생성 (기존)
```

**§3.4 스키마**: 변경 없음

**§6.7 분기 리포트 수용자 권한에 추가**: "검증자(feedback_verifier)는 `for-verification` 경로만, 품질 책임자(quality_owner)는 `full-view` 포함 전체 접근"

### 접근 Y 반영

**§2.7**:
```diff
- `GET /admin-api/field-feedback?release_id=...&status=...` → 목록
+ `GET /admin-api/field-feedback?release_id=...&status=...&verification_mode=blinded|full` → 목록
  `POST /admin-api/field-feedback/{event_id}/blind-verifications` → 검증 (기존)
```

**§3.4 스키마 추가**:
```
field_feedback_access_audit (신규):
  { audit_id, event_id, operator_id, verification_mode, accessed_at, user_agent_hash }
```
(응답 모드 감사 로그 — 테이블로 영속화)

**보안 보강 지침** 추가: "서버는 응답 빌드 시 verification_mode에 따라 필드를 반드시 제거하되, 동일 핸들러 내 조건문으로 처리하고 두 모드를 다른 함수로 분리하지 않는다. 테스트는 두 모드 응답을 비교하여 blinded 모드에 필드가 없음을 확인한다."

### 접근 Z 반영

**§3.4 신규 테이블 2개 (큰 변경)**:
```
operator_role:
  { role_id: UUID PK, role_name: string(80) UK, permissions: JSON,
    description: string, created_at, created_by }
  기본 레코드: 'feedback_verifier', 'quality_owner', 'admin'

operator_role_assignment:
  { assignment_id: UUID PK,
    operator_id: UUID (FK로 가정 — operator 테이블은 아직 미정),
    role_id: UUID FK→operator_role,
    scope: JSON (optional, 특정 release_id·class 범위 제한),
    granted_by: UUID,
    granted_at: datetime,
    expires_at: datetime|null,
    revoked_at: datetime|null }
```

**§1.1 admin-api 책임 재정의**: "요청마다 session → operator_id → active role_assignments 조회 → permissions 집합 확인 → 응답 빌드"

**§2.7 API**: 변경 없음 (역할 레이어가 투명하게 처리)

**주의**: Phase 2에 **운영자(operator) 엔티티 자체가 없다**. Z를 도입하려면 `operator`, `operator_role`, `operator_role_assignment` 3개 테이블 모두 신규. Phase 2의 다른 승인 흐름(`approval_event.actor_id`)과도 연결 설계 필요.

---

## 6. 1차 추천 (최종 결정 전)

**추천: 접근 X (API 분리)** · 변형: Y의 감사 로그 아이디어 결합

**이유**:
1. **구현 복잡도 최소** — 라우트 2개 추가가 끝. Z처럼 역할 체계 전체 구축 필요 없음
2. **보안 강도 최상** — 응답에 아예 필드가 없으므로 DevTools·중간자 공격으로도 못 봄
3. **감사 쉬움** — URL 경로로 명확 (`/for-verification` 호출 건수 = 맹검 검증 횟수)
4. **Phase 2 영향 최소** — §2.7만 수정, 스키마 그대로
5. **Z는 Phase 2 범위 초과** — 운영자 엔티티 자체가 없는 상태에서 Z 도입은 Phase 2 전면 재설계 요구

**변형 결합**: 접근 Y에서 가져올 아이디어 → **감사 로그 테이블** `field_feedback_access_audit` 추가. 누가 `/full-view`에 접근했는지 영속 기록.

**단**: 이것은 1차 의견. Codex가 반론·개선 제안할 수 있음.

---

## 7. Codex에게 전달할 핵심 질문 (간소화 — 3개로)

1. **접근 X의 `/for-verification` 응답에 빠지는 필드 집합**이 완전한가? (예: `score_vector`도 가려야 하는가? `device_certification_id`는 예측 힌트가 되나?)
2. **접근 Z를 완전 배제해도 되나**, 아니면 Phase 2.5 또는 Phase 3에서 운영자 역할 체계가 어차피 필요해서 Z가 더 자연스러운가?
3. **감사 로그 `field_feedback_access_audit`가 Phase 2 §4.9 집계 불변 원칙과 충돌**하지 않는가? (별도 저장이라 영향 없을 것 같지만 확인)
