# 쟁점-03 — 격리 일괄 승인 범위: 다각도 분석 (Claude)

> 작성자: Claude · 작성일: 2026-11-29
> 쟁점 원 번호: V-1 치명 3.1
> 참조: Phase 2 §2.3, §3.1, §6.4, v3 `BulkQualityService.java`, V-1 §1.3 B.3
> 적용 개선 (쟁점-01·02 교훈): v3 선조사·검증/가정 분리·직교 3접근·구체 스키마

---

## 1. 공백 요약 (쉬운 말)

**상황**: 자동 사전학습이 끝났을 때 품질 나쁜 사진 수십~수백 장이 격리 후보로 뜬다. 운영자가 "이 묶음 격리하자"라고 승인해야 한다.

**문제**: Phase 2에 **"어느 묶음인지 명확히 식별"**하는 방법이 없다.

예시 상황:
- 저녁 6시: 운영자가 화면에서 "격리 후보 50장" 확인
- 저녁 6시 05분: 새 이미지 3장이 자동 재분석으로 격리 후보 추가 (총 53장)
- 저녁 6시 10분: 운영자가 "격리 OK" 버튼 클릭
- → **어느 50장을 승인했나? 53장 전부? 처음 50장만? 어떻게 알 수 있나?**

**왜 중요한가**: 자동화 비전의 핵심이 자동 루프인데, 일괄 승인의 범위가 모호하면 **운영자가 매번 개별 확인**해야 한다 → 수동 루프로 전락.

---

## 2. v3 참조 선조사 결과

**v3 `BulkQualityService.java` 핵심 패턴**:
- **`selected(List<Long> ids, source, target)`**: 1~1000개 ID 리스트 명시 승인 (상한 1000)
- **`foodClass(classId, source, target, expectedCount)`**: 특정 클래스 PENDING 전체 승인, **`expectedCount`로 낙관적 잠금** — DB 실제 건수와 일치 안 하면 `409 CONFLICT`
- **`classes(List<ClassItem>, source, target)`**: 여러 클래스 일괄, 클래스당 최대 20,000장
- 트랜잭션 처리, 중복 ID 제거(`LinkedHashSet`)

**함의**:
- v3는 "낙관적 잠금"(expectedCount 비교)으로 **범위 변경 감지**를 이미 함
- "ID 리스트" 방식(Y 접근)도 이미 구현
- **"쿼리 조건"**(classes 메서드처럼 전체 승인) 방식도 이미 있음
- **해시 기반**은 v3에 없음

**Phase 2 §6.4 현 설계**:
- `isolation_access_control.scope_hash: char(64)` 필드 **존재** — "허용 ID 집합 해시"
- 그러나 "이 해시를 어떻게 산출하는지"와 "승인 요청 흐름"은 공백

---

## 3. 직교적인 3가지 접근

### 접근 X — 불변 범위 해시 (Immutable Range Hash)

**축**: "집합을 **해시 하나로 식별**"

**뭘 하는가**:
1. 운영자 UI가 격리 후보 조회 → 서버가 **정렬된 ID 리스트**로 범위 해시 산출 (`SHA-256(sort(ids))`)
2. UI에 해시·건수·범위 요약 표시
3. 운영자가 "이 범위 승인" 클릭 → 요청: `{range_hash, expected_count, reason}`
4. 서버가 현재 쿼리로 다시 집합 산출 → 해시 재계산 → **일치 시 승인, 불일치 시 거부**
5. 거부 시: `409 range_changed` + 새 해시·건수 응답 → 운영자가 재조회 후 다시 승인

**구체 스키마·API**:
```
POST /admin-api/isolation/bulk-approvals
  { range_hash: char(64),
    expected_count: int,
    query_spec: JSON { training_run_id, loss_threshold, class_id? }, // 재계산용
    reason: string,
    idempotency_key: UUID }
  → 201 { approval_event_id, isolation_ids: [...] }
  → 409 { current_hash, current_count, changed_at } (범위 변경)

approval_event.evidence_refs에 추가:
  { kind: "isolation_range", hash: range_hash, count: expected_count,
    query_spec: {...} }
```

**v3 참조**: `foodClass`의 `expectedCount` 아이디어 확장 (건수 → 해시)

---

### 접근 Y — 명시적 ID 리스트 (Explicit ID List)

**축**: "집합을 **ID 전체 리스트로 전달**"

**뭘 하는가**:
1. 운영자 UI가 격리 후보 조회 → ID 리스트 수신
2. 운영자가 리스트에서 선택(일부) 또는 전체 선택 → "승인" 클릭
3. 요청: `{isolation_ids: [uuid, ...], reason}`
4. 서버가 ID 전체를 승인 이벤트에 영속화
5. 리스트가 비어있거나 유효하지 않은 ID 있으면 거부

**구체 스키마·API**:
```
POST /admin-api/isolation/bulk-approvals
  { isolation_ids: UUID[] (1~1000),
    reason: string,
    idempotency_key: UUID }
  → 201 { approval_event_id, accepted_count, rejected_count,
         rejection_details: [{isolation_id, reason}] }

approval_event.evidence_refs에 추가:
  { kind: "isolation_id_list", ids: [...], count: N }
```

**v3 참조**: `selected(List<Long> ids, ...)` 패턴 그대로. 1000개 상한 유지.

---

### 접근 Z — 동적 쿼리 기반 (Query-Based)

**축**: "집합을 **조건으로 전달**, 서버가 그 시점에 범위 계산"

**뭘 하는가**:
1. 운영자가 "이 조건의 격리 후보 전체 승인" 조건 지정 (예: "training_run_id=X AND auto_detected=true AND loss > 0.8")
2. 요청: `{query_spec, max_items_expected, reason}`
3. 서버가 조건 실행 → 범위 산출 → 승인 적용
4. 결과 스냅샷(실제 포함된 ID들)을 승인 이벤트에 영속화

**구체 스키마·API**:
```
POST /admin-api/isolation/bulk-approvals
  { query_spec: JSON {
      training_run_id: UUID?,
      reason_codes: string[]?,
      loss_threshold: float?,
      class_id: UUID?,
      detection_method: enum('auto_prune', 'operator_flag')?
    },
    max_items_expected: int (상한, 초과 시 거부),
    reason: string,
    idempotency_key: UUID }
  → 201 { approval_event_id,
          resolved_count,
          resolved_ids_snapshot_hash,
          resolved_ids_snapshot_object_key } (전체 리스트는 object_storage에)

approval_event.evidence_refs에 추가:
  { kind: "isolation_query", query_spec, resolved_count,
    snapshot_hash, snapshot_object_key }
```

**v3 참조**: `classes`/`foodClass` 패턴 (조건 기반)

---

## 4. 비교 표 (검증됨 / 가정)

| 기준 | X: 해시 | Y: ID 리스트 | Z: 쿼리 |
|---|---|---|---|
| **범위 모호성 방지** (검증됨) | ★★★ (해시 불일치 거부) | ★★★ (ID 명시) | ★★ (조건 평가 시점 결과 영속) |
| **대규모 범위 지원** (검증됨) | ★★★ (해시는 N에 무관) | ★ (1000개 상한) | ★★★ (쿼리로 수만 장) |
| **승인 이벤트 크기** (검증됨) | 작음 (해시 하나) | 큼 (ID 전체) | 중간 (조건 + 스냅샷 해시) |
| **운영자 UX — 작은 범위** (가정) | ★★ (해시 확인 추상) | ★★★ (명시적) | ★★ (조건 명확) |
| **운영자 UX — 큰 범위** (가정) | ★★★ (해시 요약) | ★ (ID 많으면 비실용) | ★★★ (조건으로 간결) |
| **구현 복잡도** (가정) | ★★ (해시 산출·정규화) | ★ (v3 패턴 직접 재사용) | ★★★ (쿼리 파서·결과 스냅샷 저장) |
| **감사 재현** (검증됨) | ★★★ (해시로 범위 재구성 가능 + query_spec 보관) | ★★★ (ID 명시) | ★★ (쿼리 재실행 결과는 다를 수 있음, 스냅샷 영속화 필요) |
| **동시성 충돌 처리** (검증됨) | ★★★ (409 명확) | ★★ (일부 ID 변경 시 어떻게?) | ★ (조건 평가 시점 결과 고정 어려움) |
| **반복 재사용** (가정) | ★ (해시는 일회성) | ★ (ID 리스트 재사용 의미 없음) | ★★★ (같은 조건 반복 적용 가능) |
| **플랫폼 자동화 비전** (가정) | ★★★ (운영자가 큰 범위 한 번에 승인) | ★★ (수동 선택 필요) | ★★★ (조건 지정만 하면 자동 반복 가능) |

---

## 5. 1차 추천 (최종 결정 전)

**추천: 접근 X (해시) 기본 + Y (ID 리스트) 보조**

**이유**:
1. **동시성 안전** — X가 범위 변경 감지에 가장 명확 (`409 range_changed`)
2. **대규모 지원 + 승인 이벤트 가벼움** — 해시 하나로 수천 장 범위 식별
3. **감사 재현 가능** — `query_spec`을 함께 저장하면 나중에 재검증 가능
4. **v3 `foodClass` expectedCount 아이디어와 호환** — 운영자가 익숙한 흐름

**Y 보조**: 운영자가 **개별 ID 몇 개만** 선택 승인하는 경우 Y 사용 (리스트 짧음). 둘 다 지원하되 UI는 주로 X 흐름.

**Z 배제**: 조건 평가 시점에 따라 결과가 달라지는 리스크. 자동 반복에서 **같은 조건 다른 결과**로 중복 승인·누락 발생 가능. 반복 재사용성은 매력적이나 **Phase 2 §4.9 집계 불변** 원칙과 긴장.

---

## 6. Phase 2 반영 상세 (수정 예정 위치)

### 6.1 §2.3 Processing Admin APIs 신규

```
POST /admin-api/isolation/bulk-approvals (신규)
  (접근 X 기본, Y 리스트 모드도 허용)
```

### 6.2 §3.1 신규 필드

**`approval_event`**:
- 기존 `evidence_refs`에 isolation_range 또는 isolation_id_list kind 사용 (스키마 변경 없음, 사용 규약만 추가)

**`isolation_image`** 변경 없음

**신규 테이블 `isolation_bulk_approval_snapshot` (접근 Z 혹시 쓸 경우용 — 보조)**:
```
{ snapshot_id: UUID PK,
  approval_event_id: UUID FK→approval_event,
  query_spec: JSON,
  resolved_count: int,
  resolved_at: datetime,
  resolved_ids_object_key: string(512) }  -- object_storage 경로
```
(X만 쓰면 이 테이블 필요 없음)

### 6.3 §6.4 보강

- `isolation_access_control.scope_hash`의 **산출 알고리즘** 명시:
  - 정렬된 `isolation_id` UUID 리스트를 ASCII 콜론(`:`)로 연결한 뒤 SHA-256
  - 예: `sha256("uuid1:uuid2:uuid3")`
- 일괄 승인은 **approval_event.evidence_refs**에 `{kind, hash|ids, count, query_spec}` 반드시 포함
- 1000개 넘는 범위는 해시 방식(X)만 허용

### 6.4 §4.9 집계 불변 원칙 상충 재확인

- 격리 승인은 **새 레코드 발행만**, 기존 평가·집계는 불변 — 상충 없음

---

## 7. 가정 vs. 실측

| 항목 | 가정 | 실측 필요 |
|---|---|---|
| 해시 산출 성능 | 수천 UUID 정렬·해시 < 100ms | 실제 DB 크기에서 측정 |
| 운영자 UX 선호 | 해시 요약 OK | 사용성 테스트 |
| 범위 변경 빈도 | 분당 1회 이하 | 운영 데이터 |

---

## 8. Codex에게 물을 핵심 3개 질문

1. **접근 X의 `scope_hash` 알고리즘**이 Phase 2 §6.4 기존 필드 의미와 일치하는가, 아니면 별도 산출 규칙 필요한가?
2. **접근 Y의 상한 1000**이 자동 사전학습 반복의 "매 반복 수만 장 격리" 시나리오와 충돌하지 않는가? (실제 1회 반복에서 격리 건수 추정)
3. **접근 Z의 "조건 재사용"** 기능이 Phase 2 플랫폼 비전에 가치가 있는가, 아니면 "조건 저장 + 재적용"을 별도 승인 흐름으로 분리하는 것이 깨끗한가?
