# 쟁점-02 — 최선안 (Claude)

> 작성자: Claude · 작성일: 2026-11-29
> 입력: `01_다각도분석_claude.md`, `02_검토_codex.md`
> 결과: **사용자 승인 요청**

---

## 1. 쉬운 말로 요약

운영자가 스마트폰 테스트 결과를 **다시 확인(맹검 검증)**할 때, **서버가 응답에서 정답 힌트를 전부 제거**합니다.

**이렇게 처리하자**:
- **방식**: 접근 X (API 분리) 채택. `/for-verification` 경로 응답에는 **정답·힌트가 될 모든 필드가 아예 없음**.
- **감사 로그**: 거부·오류까지 포함한 접근 기록 테이블 추가 (설계는 Codex 권고대로 보강).
- **역할 분리 (접근 Z)**: 지금은 **최소한만** — "검증자"와 "품질 책임자" 구분 정도. 범용 역할 체계는 **Phase 2.5 또는 3에서 후속** 설계.

---

## 2. Codex가 가져온 중요한 지적 (제가 수용)

### 2.1 필드 커버리지 전면 수정

**제가 1차 분석에서**: "사진·메타만 제공" (너무 느슨)

**Codex 지적 → 수정**: 응답은 **허용 목록(allowlist) 방식**. 아래 전부 **응답 키 자체 삭제** (null로 넣지 않음 — null도 "필드가 있었다"는 힌트).

### 2.2 **숨겨야 할 완전 목록**

| 필드·자료 | 왜 가려야 하나 |
|---|---|
| `predicted_class_version_id`와 파생값(표시명·코드·색상·아이콘) | 검증 대상 예측 그 자체 |
| `self_label_version_id`와 파생값 | 사용자 1차 답 — 독립 검증 오염 |
| `score_vector`, top-k, 신뢰도, 엔트로피, 임계 결과 | 점수 순서로 예측 재구성 가능 |
| `device_certification_id` | 단말 조합이 특정 모델·클래스 성능과 결합되면 힌트 |
| `contract_hash` | 알려진 해시 대조로 추론 단서 |
| `release_id`, 모델 버전·배포 채널 | 릴리스에 포함된 클래스 목록이 좁혀 힌트 |
| `golden_item_id`, 원본 경로·파일명·수집 배치·소스 ID | 알려진 Golden 샘플/경로 규칙으로 정답 검색 가능 |
| EXIF 메타 (GPS·촬영 시각·기종·소프트웨어·방향·설명·키워드) | 장소·기종·EXIF 설명이 정답 포함 |
| 캡션, OCR 텍스트, 사용자 메모, 라벨 포함된 경로/URL | 정답이 직접 들어갈 수 있음 |
| `captured_at` (원문 시각) | 작업 배치·사건을 아는 사람에게 힌트 → **거친 구간**(예: 일 단위)으로 변환 |

### 2.3 **허용할 필드 (한정)**

- 이미지 픽셀 (**EXIF 제거본**)
- 이벤트의 **불투명 난수 식별자**(event_id는 유지하되 외부 추론 불가한 UUID)
- 거친 촬영 시각 (일 단위 또는 "최근 N일 이내")
- 검증 큐의 작업 배치 ID (일반 식별자)

### 2.4 접근 Z의 단계적 도입

**Codex 지적**: 완전 배제 근거 부족. §2.7 "운영자 또는 지정 검증자", `approval_event.actor_id`가 operator 전제.

**조정안**:
- **지금 집행**: verifier 전용 경로 + 전체 조회 권한 분리 (X의 보안 요구 집행)
- **후속**: 범용 역할 체계 (Phase 2.5 또는 Phase 3) — operator 엔티티·역할 할당·회수 정책 완성

### 2.5 감사 로그 테이블 전면 보강

**제가 1차에서**: `{audit_id, event_id, operator_id, verification_mode, accessed_at, user_agent_hash}` (6필드)

**Codex 권고 → 수정**: 아래 11필드 + 인덱스

---

## 3. Phase 2 반영 상세 (수정된 최종안)

### 3.1 §2.7 Admin APIs (수정)

**신규·수정 API**:

```
GET /admin-api/field-feedback?release_id=...&status=...&role_view=verifier|owner
  → 목록. role_view=verifier는 민감 필드 모두 제외
  → role_view=owner는 품질 책임자 세션만 허용

GET /admin-api/field-feedback/{event_id}/for-verification
  → 200 { event_id (opaque UUID), input_image_url (EXIF 제거본),
          captured_at_bucket: "2026-11-25" (일 단위),
          batch_id (작업 배치) }
  → 응답에 다른 필드 없음

GET /admin-api/field-feedback/{event_id}/full-view
  → 200 { 전체 필드 }
  → 접근 조건:
    (a) 세션 사용자가 quality_owner 역할, 또는
    (b) 세션 사용자가 해당 event의 verification 작성자 AND verification 완료 상태 (이 정책은 Q1에서 재검토)

POST /admin-api/field-feedback/{event_id}/blind-verifications
  { verified_class_id, decision, reason }
  → 201 { verification_id }
  (제출 즉시 for-verification 경로에서 해당 event가 큐에서 빠짐)
```

**원본 이미지 보관**:
- `field_feedback_event.object_key`는 원본(EXIF 포함) 보관
- 신규: `field_feedback_event.verification_image_object_key: string(512)|null` — EXIF 제거본 경로
- 수집 즉시 서버가 EXIF 제거본 생성 (지연 로딩 안 함 — 요청 시점 처리 금지)

### 3.2 §3.4 신규 테이블 `field_feedback_access_audit` (보강된 설계)

| Field | Type | Nullable | Index | 설명 |
|---|---|---|---|---|
| `audit_id` | UUID | X | PK | |
| `event_id` | UUID | O | FK(soft)→field_feedback_event, Ix | 거부·대상 미존재 케이스 위해 nullable |
| `actor_id` | UUID | O | Ix | 인증 안 됐으면 null |
| `action` | enum | X | Ix | `for_verification` / `full_view` / `blind_verification_submit` |
| `access_outcome` | enum | X | Ix | `granted` / `denied` / `error` |
| `denial_reason` | enum | O | | `unauthenticated` / `forbidden_role` / `verification_incomplete` / `event_not_found` / `policy_blocked` |
| `effective_view` | enum | O | | `blinded` / `full` / `none` |
| `occurred_at` | datetime UTC | X | Ix | |
| `request_id` | string(64) | O | | 상관 ID (요청 추적) |
| `user_agent_hash` | char(64) | O | | IP 등 고위험 식별자 저장 안 함 |
| `created_at` | datetime | X | | |

**인덱스**: `(event_id, occurred_at)`, `(actor_id, occurred_at)`, `(action, occurred_at)`, `occurred_at`(만료 작업용)

**원칙 (§4.9에 추가 문장)**:
- 이 테이블은 **보안 감사용**이며 품질 집계(혼동 행렬·분기 리포트)의 분모로 쓰지 않음
- 수정·삭제 금지 (append-only)
- FK soft reference — 원본 event 삭제돼도 감사 로그 보존

### 3.3 §1.1 admin-api 책임 보강

- **기본 거부**: 모든 field_feedback 접근은 먼저 역할 확인 → 허용된 경로만 응답 빌드
- **사용자 역할 enum** (지금 집행하는 최소):
  - `feedback_verifier` — `/for-verification`, `POST /blind-verifications`만
  - `quality_owner` — 위 + `/full-view` + 분기 리포트 수용
- (운영자 엔티티·역할 할당 테이블은 Phase 2.5 또는 Phase 3에서 완성)

### 3.4 §6.6 예외 승인 범위 추가 문장

"맹검 검증 응답의 필드 제거 정책은 예외 승인으로 우회할 수 없다. `full-view` 접근은 역할 또는 검증 완료 조건으로만 획득."

---

## 4. 가정 vs. 실측 필요

| 항목 | 지금 가정 | 실측해야 할 것 |
|---|---|---|
| 접근 X 구현 복잡도 | 라우트 1개 추가 + DTO 재정의 | 실제 코딩 시 EXIF 제거 로직·역할 미들웨어 비용 |
| EXIF 제거본 저장 공간 | 원본 대비 약 95~99% 크기 | 실측 (일부 포맷은 메타 많음) |
| 감사 로그 쌓이는 속도 | 일 수백~수천 건 가정 | 실제 운영 데이터 |

---

## 5. 남은 설계 질문 (사용자 결정 필요)

### Q1. 본인 검증 제출 직후 `full-view` 접근 허용 여부

**Codex 지적**: "본인이 답 제출 후 같은 이벤트 정답 노출"이 독립 검증을 유지하는가 재검토 필요.

- **선택지 ①**: 본인은 제출 후에도 `full-view` 접근 **불가**. 오직 quality_owner만 조회 가능. 가장 엄격.
- **선택지 ②**: 본인은 **자기 제출한 이벤트만** 제출 후 `full-view` 가능. 다른 이벤트는 불가.
- **선택지 ③**: 본인은 자유 접근, 다른 검증자는 제출 후에만.

**Claude 추천**: **①** — 독립 검증을 가장 명확히 보호. 궁금하면 quality_owner에게 묻는 운영 흐름.

### Q2. 감사 로그 보존 기간

**Codex 지적**: 보존 기간은 [Phase 3 정책 확정] 권고.

- **선택지 ①**: 지금 **임시 기본값**(예: 365일) 설정하되 "운영 정책 확정 시 변경 예정" 표시
- **선택지 ②**: 기본값 없이 [Phase 3에서 확정]만 명시 — Phase 3 구현자가 결정

**Claude 추천**: **②** — 보안·개인정보 정책은 법무 영역이라 임시값도 리스크

### Q3. EXIF 제거본 생성 시점

- **선택지 ①**: **수집 즉시** 서버가 EXIF 제거본 생성 (저장소 2배 사용)
- **선택지 ②**: **검증 요청 시점**에 실시간 변환 (저장 공간 ↓, 응답 지연 ↑)

**Claude 추천**: **①** — Codex가 지적했듯 요청 시점 변환은 "맹검 보장을 코드 신뢰에 의존" → 즉시 생성이 안전

---

## 6. 사용자 승인 요청

- **(가) 이대로 OK** — 접근 X + 감사 로그 보강 + 역할 2개 (verifier/quality_owner) + Q1=①, Q2=②, Q3=①
- **(나) 부분 수정** — Q1·Q2·Q3 중 바꾸고 싶음 또는 세부 수정
- **(다) 접근 반대** — X가 아닌 Z 전면 도입 등 원함
- **(라) 질문 있음** — 추가 설명 필요

---

## 7. 승인 후 반영 사이클 입력

쟁점-02에서 결정된 사항이 Phase 2 아키텍처 본문에 반영될 때 포함:
- `/for-verification`·`/full-view` API 분리 (§2.7)
- 응답 DTO의 허용 목록 방식 (§2.7)
- `verification_image_object_key` 필드 + 수집 시점 EXIF 제거 로직 (§3.4)
- `field_feedback_access_audit` 신규 테이블 (§3.4)
- `feedback_verifier`·`quality_owner` 역할 2개 (§1.1)
- **운영자 엔티티·범용 역할 체계는 Phase 2.5 또는 Phase 3에서 후속** 명시
- §4.9에 "감사 로그는 집계 불변 원칙 밖, 별도 보안 영역" 문장 추가
