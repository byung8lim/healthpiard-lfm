# 쟁점-05 — 예외 처리 스마트폰 적용: 다각도 분석 (Claude)

> 작성자: Claude · 작성일: 2026-11-29
> 쟁점 원 번호: V-1 "신규 11" + 치명 9.1 통합
> 참조: Phase 2 §2.6 Release, §3.4 release_approval.exception_scope, §4.4 device_certification, V-1 §C.D.1
> 적용 개선: v3 선조사·검증/가정 분리·직교 3접근·구체 스키마

---

## 1. 공백 요약 (쉬운 말)

**상황**: 운영자가 **"S23 Android 14 NNAPI 조합에서는 정확도 93%로 낮음"** 확인 후 그 조합을 릴리스에서 **예외 처리(제외)** 승인했다.

**현 설계 (Phase 2)**:
- 예외 승인 자체는 저장됨 — `release_approval.exception_scope`, `approval_event`
- 저장된 필드: 허용 범위, 근거, 완화 계획, 만료 시각 등

**공백**:
- **그 폰(S23/NNAPI)에서 실제로 이 릴리스 모델을 쓰지 말라고 어떻게 전달**하는가?
- 운영자 승인은 DB에만 있고, **단말까지 실제 집행되는 경로**가 설계에 없음
- 설치된 앱이 그 모델을 이미 받아간 상태라면 어떻게 하나?

**왜 중요한가**: 승인 경계가 **"기록"으로 끝나면 집행이 안 됨**. 사용자는 93%짜리 추론을 계속 쓰게 되고, Phase 1 P1의 Lab→Field 격차 측정 데이터도 오염.

---

## 2. v3 참조 선조사 결과

**v3 feeder** (`main.dart`):
- `GET /api/v1/foodClasses?q=...` 호출만 (클래스 목록 검색)
- **릴리스 다운로드·호환성 체크 API 없음**
- 릴리스 적용·제외 개념 자체가 feeder에 없음

**Phase 2 §3.4**:
- `release_approval.decision: enum('approve','reject','exception')` 존재
- `exception_scope: JSON` — 세부 구조는 쟁점-02에서 보강 예정

**함의**:
- v4의 "예외 폰 집행"은 **완전 신규 설계**
- feeder 통신 프로토콜 자체를 만드는 작업

---

## 3. 직교 3가지 접근

### 접근 X — 메타 포함 (Meta-Embedded)

**축**: "모델 릴리스 파일 **자체에 예외 범위 포함**. 다운로드 시점에 폰이 체크"

**뭘 하는가**:
1. `release_builder`가 `model_meta.json`에 `exception_scope.device_certification_ids` 포함
2. feeder가 모델 다운로드 → `model_meta.json` 파싱 → 자기 `device_certification_id` 확인
3. 포함되면 **릴리스 적용 중단** + 사용자에게 "이 기기에선 제한" 배너
4. 포함 안 되면 정상 적용

**구체 스키마**:
```json
// model_meta.json 추가
{
  "release_id": "...",
  "exception_scope": {
    "device_certification_ids": ["cert-s23-nnapi"],
    "class_version_ids": [],
    "mitigation_message": "이 기기에서는 모델 신뢰도가 낮아 추론 결과를 참고용으로만 사용하세요",
    "expires_at": "2026-12-31T00:00:00Z"
  }
}
```

**API 변경 없음** (feeder가 로컬 파일 읽음)

**장점**:
- API 호출 추가 **없음** — 서버 부담 최소
- 오프라인에서도 작동
- 구현 단순

**단점**:
- **다운로드 이후 예외 추가**되면 **그 모델은 계속 쓰임** — 기존 설치 앱이 반응 못 함
- 운영자가 "방금 S24 NNAPI도 제외" 추가해도 이미 설치된 S24 사용자는 영향 없음
- "긴급 차단" 불가

---

### 접근 Y — 폴링 (Pull by Client)

**축**: "feeder가 **주기적으로 서버에 묻기**: 이 모델 아직 써도 되나?"

**뭘 하는가**:
1. feeder가 앱 시작 + 주기적(기본 1시간)으로 호출:
   ```
   GET /api/v1/releases/{release_id}/applicability?device_cert_id=X
   ```
2. 서버 응답:
   ```json
   {
     "applicable": true | false,
     "exception_notification": null | "이 기기에선 신뢰도 낮음",
     "mitigation_ref": "https://...",
     "recheck_after_seconds": 3600
   }
   ```
3. `applicable=false` 응답 시 feeder가 추론 **중단** 또는 배너 표시

**구체 스키마**:
- 신규 API `GET /api/v1/releases/{release_id}/applicability`
- `release_meta.exception_scope` DB 필드 (쟁점-02 보강 포함)
- feeder 로컬 캐시: 응답 + `expires_at` + `recheck_at`

**장점**:
- **실시간성 좋음** — 1시간 안에 모든 폰이 최신 예외 반영
- 운영자가 긴급 차단 가능 (다음 폴링 때 집행)
- 오프라인 시 마지막 응답 사용 (grace period)

**단점**:
- 서버 **부하 발생** — N명 사용자 × 시간당 1회
- feeder 네트워크 요구 증가
- 폰이 꺼져있으면 재부팅 전까지 반영 안 됨

---

### 접근 Z — 푸시 (Push by Server)

**축**: "서버가 예외 승인 발생 즉시 **영향받는 폰에 알림 전송**"

**뭘 하는가**:
1. 운영자 예외 승인 → 서버가 Firebase/APNS 같은 외부 푸시 서비스로 알림
2. 영향받는 폰(`device_certification_id` 일치 설치들)에 알림
3. feeder가 알림 받고 즉시 반응

**구체 스키마**:
- feeder 설치 시 push token 등록 — 신규 테이블 `feeder_push_registration`
- 외부 푸시 서비스 (Firebase Cloud Messaging / Apple Push)
- 메시지 포맷: `{release_id, action: 'apply_exception', mitigation_message}`

**장점**:
- **즉각 반영** (초 단위)
- 서버 부하 적음 (이벤트 기반)
- 긴급 상황 대응 최적

**단점**:
- **외부 인프라 의존** (FCM/APNS)
- 플랫폼 이식성 ↓
- 푸시 전송 실패 시 폴백 필요 → 결국 Y도 병행
- feeder 측 구현 복잡
- 사용자 privacy/배터리 영향

---

## 4. 비교 표 (검증됨 / 가정)

| 기준 | X: 메타 포함 | Y: 폴링 | Z: 푸시 |
|---|---|---|---|
| **예외 반영 지연** (검증됨) | ★ (다음 모델 다운로드 때) | ★★ (최대 1시간) | ★★★ (초 단위) |
| **서버 부하** (가정) | ★★★ (거의 없음) | ★★ (사용자 × 시간당 1회) | ★★★ (이벤트만) |
| **구현 복잡도** (검증됨) | ★★★ (모델 파일만) | ★★ (API 하나 + 캐시) | ★ (외부 서비스 통합) |
| **오프라인 대응** (검증됨) | ★★★ (로컬 체크) | ★★ (캐시 grace) | ★ (푸시 수신 필요) |
| **긴급 차단 가능성** (검증됨) | ★ (불가) | ★★ (1시간 내) | ★★★ (즉시) |
| **플랫폼 이식성** (검증됨) | ★★★ (파일만) | ★★★ (HTTP만) | ★★ (FCM/APNS 종속) |
| **Phase 2 영향 범위** (가정) | release_meta·feeder 로직 | 신규 API + feeder 폴링 | 신규 테이블·외부 서비스 |
| **배터리·네트워크** (가정) | 영향 없음 | 약간 (1시간 ping) | 알림 받을 때만 |
| **쟁점-02와 궁합** (검증됨) | model_meta에만 노출 | **exception_scope 서버 측 전용 유지** 가능 | 알림 메시지에 민감 데이터 노출 위험 |

---

## 5. 1차 추천 (최종 결정 전)

**추천: 접근 Y (폴링) 기본 + 접근 X (메타 포함) 보조**

**이유**:
1. **Y가 실시간성·구현 균형이 가장 좋음** — 1시간 지연은 "운영 알림" 수준에서 충분
2. **X는 "다운로드 시점 1차 체크" 보조**로 결합 — 앱 처음 받을 때 명백한 제외 폰은 걸러짐
3. **Z는 외부 인프라 부담 과함** — Phase 2 범위에서 Firebase 결합은 플랫폼 이식성 저해. 긴급 차단이 정말 필요하면 Phase 3에서 선택적 추가

**혼합 흐름**:
- 운영자 예외 승인 → `release_meta.exception_scope` DB 업데이트 + `model_meta.json` 다음 릴리스에 반영(X)
- 기존 설치 앱: 1시간마다 `/applicability` 폴링(Y) → 예외 반영
- 긴급 차단: 운영자가 수동으로 `release_approval.state='revoked'` 전환 → 다음 폴링에 반영

---

## 6. Phase 2 반영 상세 (수정 예정)

### 6.1 §3.4 `release_meta.exception_scope` 구조 명세

```json
{
  "device_certification_ids": ["cert-uuid-1", ...],
  "class_version_ids": ["class-v-uuid-1", ...],
  "user_notification": {
    "required": true | false,
    "message_template": "이 기기에서는 모델 신뢰도가 낮습니다. ...",
    "severity": "info" | "warning" | "block"
  },
  "mitigation_plan_ref": "https://.../plan-123",
  "expires_at": "ISO-8601",
  "approved_by": "operator-uuid",
  "approval_event_id": "uuid"
}
```

### 6.2 §2 신규 feeder API

```
GET /api/v1/releases/{release_id}/applicability
  Headers: { Authorization: Bearer <token>,
             X-Device-Cert-Id: <cert_id>,
             X-Installation-Token: <token_hash> }
  → 200 {
      applicable: bool,
      release_state: enum('active','deprecated','revoked'),
      exception: {
        severity: 'info'|'warning'|'block',
        message: string,
        mitigation_ref: string|null
      } | null,
      recheck_after_seconds: int (기본 3600),
      server_time: ISO-8601
    }
  → 404 (release 없음 또는 접근 불가)
```

### 6.3 §2.6 Release 활성화 흐름 보강

- 예외 승인 발생 시:
  1. `release_approval.exception_scope` 저장 (이미 있음)
  2. `release_meta.exception_scope` DB 반영 (신규)
  3. 다음 release 빌드부터 `model_meta.json`에 포함 (X)
  4. `/applicability` 응답에 즉시 반영 (Y)

### 6.4 feeder 측 로직 (Phase 3 구현 가이드)

- **다운로드 시점**: `model_meta.json` 파싱, `device_certification_ids`에 자기 폰 포함되면 **다운로드 중단** + 배너 표시
- **운영 중 폴링**: `applicable=false` 응답 수신 시 **즉시 추론 중단**, 사용자 알림. 다음 recheck 시 재확인
- **오프라인**: 마지막 캐시 응답 사용 + "오프라인 상태" 표시. 7일 지난 캐시는 무효

### 6.5 쟁점-02와의 연결

- **exception_scope 자체는 서버 측 전용 저장 유지** (쟁점-02 결론과 호환)
- feeder에는 `/applicability` 응답의 **요약된 메시지만** 전달
- 민감 정보(class_version_ids·운영자 신원 등)는 응답에 포함 안 함

---

## 7. 가정 vs. 실측

| 항목 | 가정 | 실측 필요 |
|---|---|---|
| 1시간 폴링 주기 | 균형 적절 | 사용자 수 많아지면 부하 측정 |
| grace period 7일 | 안전 수준 | 오프라인 사용자 실태 |
| `/applicability` 응답 포맷 | feeder 구현 시 적합 | feeder 팀 리뷰 |

---

## 8. 남은 설계 질문 (사용자 결정)

### Q1. Z (푸시) 완전 배제 vs. Phase 3 선택적 추가

- **선택지 ①**: Z 완전 배제. 긴급 차단 필요 시 운영자가 X·Y로 커버 (Claude 추천)
- **선택지 ②**: 지금은 Y+X만 설계, Z는 Phase 3에서 선택적 모듈로 추가 가능성 열어둠
- **선택지 ③**: 지금 Z도 함께 설계 (FCM/APNS 통합)

**Claude 추천**: **①** — 긴급성 필요 시 폴링 주기를 5분으로 줄이는 것이 FCM 도입보다 가벼움

### Q2. 폴링 주기 기본값

- **선택지 ①**: 지금 **1시간 기본값** 명시 (운영 시작 제안값)
- **선택지 ②**: **미설정 기본** (Phase 3에서 실측 후 확정, 쟁점-04와 같은 원칙)

**Claude 추천**: **①** — 쟁점-04 타임아웃과 달리 **폴링 간격은 단말 동작**이라 "없음" = 불가능. 기본값 필요하되 config로 조정 가능 명시

### Q3. "block" severity 시 추론 완전 차단 vs. 경고만

- **선택지 ①**: `severity='block'` 시 feeder가 **추론 완전 차단** + 사용자에게 "이 기기에선 사용 불가" 안내
- **선택지 ②**: `severity='block'`이어도 추론은 허용하되 **강한 경고** 표시 (사용자 선택권)

**Claude 추천**: **①** — 운영자가 명시적 "block" 결정한 것이므로 집행도 강하게. 단, 결정 메시지 명확 표시.

---

## 9. 사용자 승인 요청

- **(가) 이대로 OK** — Y 기본 + X 보조, Z 배제. Q1=①, Q2=①, Q3=①
- **(나) 부분 수정** — Q1/Q2/Q3 바꾸고 싶음
- **(다) 접근 반대**
- **(라) 질문 있음**

---

## 10. 승인 후 반영 사항 (Phase 2 본문 업데이트 시)

- §3.4 `release_meta.exception_scope` JSON 구조 명세
- §2 신규 API `GET /api/v1/releases/{id}/applicability`
- §2.6 예외 승인 → feeder 적용 흐름 보강
- `model_meta.json`에 `exception_scope` 포함 규약 (§4.4)
- config 키: `feeder.applicability.poll_interval_seconds`, `feeder.applicability.cache_grace_days`
- feeder 측 다운로드·폴링·오프라인 로직 가이드
- 쟁점-02 맹검 검증과의 분리 명시 (exception_scope 상세는 응답에 포함 안 함)
