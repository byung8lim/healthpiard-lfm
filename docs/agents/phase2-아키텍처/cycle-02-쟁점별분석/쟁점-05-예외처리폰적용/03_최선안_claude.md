# 쟁점-05 — 최선안 (Claude)

> 작성자: Claude · 작성일: 2026-11-29
> 입력: `01_다각도분석_claude.md`, `02_검토_codex.md`
> 결과: **사용자 재확인 필요** (Codex 지적으로 1차 추천 일부 수정)

---

## ⚠️ 중요한 변경 사항 (1차 분석 → 최선안)

Codex 검토가 **제 1차 추천을 2개 부분에서 반대**해서 수정이 필요합니다.

### 변경 1: "접근 X"를 다르게 재정의

**1차 제안**: model_meta.json에 exception_scope 포함 (device_certification_ids, mitigation_message 등)

**Codex 반대 이유**: 쟁점-02 결정 — **exception_scope는 서버 측 전용** — 과 어긋남. 모델 파일에 상세가 포함되면 외부 유출 가능성.

**수정안**: X를 "**최초 다운로드 시 서버에 /applicability 1회 호출**"로 좁힘. model_meta.json에는 상세 안 넣음.

### 변경 2: "block" severity 집행 범위 축소

**1차 제안**: `severity='block'` 시 feeder가 **추론 완전 차단** + "이 기기 사용 불가" 안내

**Codex 반대 이유**: 사용자 신뢰 손상. 운영자 결정은 "특정 릴리스·조합의 자동 추론만 차단"인데 앱 전체 차단은 **집행 범위 초과**.

**수정안**: `block` = **해당 릴리스·조합의 자동 추론만 중단**. 앱 다른 기능·수동 입력은 계속 허용. 새로운 `fallback_mode` 필드로 대안 명시.

---

## 1. 쉬운 말로 최종 요약

운영자가 예외 처리한 폰에게 **"이 모델은 당신 폰에서는 제한됨"을 알리는 방법**:

- **방식**: 폰이 **서버에 주기적으로 묻기** (1시간마다). 최초 다운로드 때도 한 번 물음.
- **반영 지연**: 최대 1시간 (jitter로 서버 부하 분산)
- **오프라인 허용**: 24시간 (제 1차 7일 → Codex 지적 반영)
- **block 범위**: **해당 자동 추론만 차단**. 앱 다른 기능·수동 입력은 계속 쓸 수 있음.
- **푸시 알림(Z)**: **배제** (외부 인프라 부담 과함)
- **상세 노출 금지**: `class_version_ids`·운영자 신원·내부 평가 수치는 응답에 **절대** 포함 안 함

---

## 2. Codex가 가져온 중요한 지적 (전원 수용)

| 항목 | Codex 지적 | 수용 반영 |
|---|---|---|
| X 재정의 | model_meta에 exception 넣지 말 것 | X를 "최초 1회 서버 조회"로 좁힘 |
| 폴링 jitter | 매 정시 몰리면 서버 부하 | `recheck_after_seconds`에 ±10분 jitter 적용 |
| 조건부 GET | ETag/304로 응답 본문 줄임 | API에 ETag 지원 추가 |
| 오프라인 grace | 7일 과함 | **24시간**으로 축소 |
| block severity | 앱 전체 차단은 과함 | 해당 자동 추론만, 앱은 계속 사용 가능 |
| fallback_mode | block 시 대안 명시 필요 | API 응답에 `fallback_mode` 필드 신규 |
| mitigation_ref | URL 노출 위험 | 기본 생략, 공개 확인 시만 포함 |
| class_version_ids | 응답에 절대 포함 금지 | 응답 스키마에 명시 금지 |
| 정책 충돌 우선순위 | 여러 scope 겹침 처리 | 전역 revoked > 기기/클래스 제한 > 기본 승인 |
| policy_version | 변경 추적용 응답 필드 | 응답에 포함 |

---

## 3. 최종 설계 (수정판)

### 3.1 §3.4 `release_meta.exception_scope` DB 저장 (서버 전용)

**이전 쟁점-02에서 결정한 그대로**:
```json
{
  "device_certification_ids": [...],
  "class_version_ids": [...],
  "user_notification": { "required": bool, "severity": "info"|"warning"|"block", "message_template": "..." },
  "fallback_mode": "none" | "manual_input_only",
  "mitigation_plan_ref": "...",
  "expires_at": "ISO-8601",
  "approved_by": "operator-uuid",
  "approval_event_id": "uuid",
  "scope_policy_version": int
}
```

**중요**: 이 전체 구조는 **서버 측 DB에만** 저장. feeder 응답에는 **요약만** 전달.

### 3.2 §2 신규 feeder API

```
GET /api/v1/releases/{release_id}/applicability
  Headers: {
    Authorization: Bearer <token>,
    X-Device-Cert-Id: <cert_id>,
    X-Installation-Token-Hash: <hash>,
    If-None-Match: <etag>?  // 조건부 GET
  }
  → 200 {
      applicable: bool,
      release_state: enum('active','deprecated','revoked'),
      exception: {
        severity: 'info'|'warning'|'block',
        message: string (서버 생성, 안전한 문구)
      } | null,
      fallback_mode: enum('none','manual_input_only') | null,
      policy_version: int,
      server_time: ISO-8601,
      checked_at: ISO-8601,
      valid_until: ISO-8601,
      recheck_after_seconds: int (base + jitter)
    }
    ETag: <version-hash>
  → 304 Not Modified (If-None-Match 일치)
  → 401/403 (인증 실패)
  → 404 (release 없음)
  → 429 (rate limit)
```

**응답에 포함 금지**:
- `class_version_ids`
- `approved_by`, `approval_event_id`
- `device_certification_ids` 전체 목록 (요청자 자신이 포함되는지만 응답)
- 평가 수치·내부 scope JSON

### 3.3 §2.6 Release 활성화 흐름 보강

예외 승인 발생 시:
1. `release_approval.exception_scope` 저장 (쟁점-02에서 결정)
2. `release_meta.exception_scope` DB 반영
3. **`policy_version` 증가** — ETag 캐시 무효화
4. 서버는 `/applicability` 응답에 즉시 반영 (DB 기반)
5. feeder는 다음 폴링 또는 최초 다운로드 시 반영

**정책 충돌 우선순위** (서버 응답 계산 규칙):
```
1. release_state='revoked' → applicable=false (전역 차단)
2. release_state='active' AND 요청 device_cert가 exception_scope.device_certification_ids에 포함 → severity 적용
3. release_state='deprecated' → warning 자동 노출 + applicable=true (호환성 유지)
4. 그 외 → applicable=true
```

### 3.4 feeder 측 로직 (Phase 3 구현 가이드)

**최초 다운로드 (X로 재정의된 보조)**:
- 모델 파일 다운로드 후 `/applicability` **1회 호출**
- `applicable=false`이면 **설치 중단** + 사용자 알림
- `applicable=true`이면 설치 완료, 다음 폴링까지 사용

**운영 중 폴링 (Y 기본)**:
- 앱 활성 상태에서 `recheck_after_seconds`마다 호출 (기본 3600 + jitter)
- ETag 기반 조건부 GET으로 본문 부하 최소화
- 응답에 따라 추론 허용/중단/제한 모드

**block severity 시 (수정판)**:
- **해당 릴리스의 자동 추론만 중단**
- 앱 전체는 정상 사용 (촬영·자료 조회·기존 결과 열람 등)
- `fallback_mode='manual_input_only'`이면 사용자가 라벨 수동 입력 가능 (별도 "사용자 입력, 미검증" 플래그로 저장)
- 다른 release가 있으면 그 모델로 자동 전환 (서버가 응답에 대체 release ID 명시 가능)

**오프라인 (24시간 grace)**:
- 마지막 응답 + 24시간까지만 캐시 유효
- 24시간 초과 시 기본 추론 중단 + "오프라인 상태 오래됨" 안내
- `applicable=false` 캐시는 **즉시 적용** (grace 적용 안 함)

### 3.5 config-registry 신규 키

```
feeder.applicability.poll_interval_seconds: int DEFAULT 3600 (범위 300~21600)
feeder.applicability.jitter_seconds: int DEFAULT 600 (범위 0~1800)
feeder.applicability.cache_grace_hours: int DEFAULT 24 (범위 1~168)
```

### 3.6 쟁점-02와의 분리 명시

- `/api/v1/field-feedback/*` (쟁점-02 맹검 검증) 응답에는 **exception 정보 포함 안 함**
- `/api/v1/releases/*/applicability` (쟁점-05 예외 집행) 응답에는 **블라인드 대상 필드 포함 안 함**
- 두 API는 **경로·DTO·권한 모두 분리**

---

## 4. 가정 vs. 실측

| 항목 | 가정 | 실측 필요 |
|---|---|---|
| 폴링 1시간 + 10분 jitter | 부하 균형 | Phase 3 설치 수별 요청률 측정 |
| 오프라인 grace 24시간 | 안전 보수적 | 실제 네트워크 끊김 패턴 |
| ETag로 본문 50%+ 절약 | 일반 관측 | 실측 |

---

## 5. 남은 설계 질문 (사용자 결정)

### Q1. Codex 지적을 모두 수용한 **수정된 추천**에 OK?

- **선택지 ①**: **(가) OK — 수정된 추천 그대로** (X 재정의 + block 범위 축소 + 7일→24시간 + jitter + ETag + 상세 노출 금지)
- **선택지 ②**: 일부만 수용 (어떤 Codex 지적 **거부**할지 지정)
- **선택지 ③**: 완전 다른 접근

**Claude 추천**: **①** — Codex 지적 모두 타당하고 쟁점-02 결정과도 일관

### Q2. 오프라인 grace 24시간 vs. 다른 값?

- **선택지 ①**: 24시간 (Codex 권고)
- **선택지 ②**: 48시간 (중간값)
- **선택지 ③**: 12시간 (더 엄격)
- **선택지 ④**: Phase 3에서 확정 (지금 기본값 없음)

**Claude 추천**: **①** — Codex 권고 수용

### Q3. fallback_mode에서 수동 입력 허용 범위

- **선택지 ①**: `fallback_mode` 신규 필드로 `none` / `manual_input_only` 둘만 (Codex·Claude 추천)
- **선택지 ②**: 더 많은 모드 (`alternative_release` 포함) — Phase 3에서 확장

**Claude 추천**: **①** — 지금은 간단하게, 확장은 Phase 3

---

## 6. 사용자 확인 요청

**중요**: 사용자가 이전에 "추천대로 진행"이라 하셨지만, **Codex 지적으로 추천이 바뀌었습니다**. 재확인이 필요합니다.

- **(가) 수정된 추천대로 OK** — Codex 지적 전원 수용, X 재정의 + block 범위 축소 + 24시간 + fallback_mode
- **(나) 부분 수정** — Codex 지적 중 일부 거부, 바꾸고 싶음
- **(다) 질문 있음** — 특정 변경 사항 추가 설명 필요

---

## 7. 승인 후 반영 사항

- §3.4 `release_meta.exception_scope` 전체 구조 (서버 전용 저장)
- §2 신규 API `GET /api/v1/releases/{id}/applicability` (최소 응답 + ETag + jitter)
- §2.6 예외 승인 → policy_version 증가 → applicability 반영
- 정책 충돌 우선순위 (revoked > 제한 > 기본)
- feeder 측 로직 가이드 (Phase 3)
- config 키 3개 (poll_interval, jitter, cache_grace)
- 쟁점-02 맹검 검증과의 경로·DTO·권한 완전 분리 명시
- `fallback_mode`로 수동 입력 허용 (별도 "미검증" 플래그로 저장)
