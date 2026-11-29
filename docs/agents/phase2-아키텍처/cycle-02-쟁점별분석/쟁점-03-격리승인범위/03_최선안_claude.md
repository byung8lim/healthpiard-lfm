# 쟁점-03 — 최선안 (Claude)

> 작성자: Claude · 작성일: 2026-11-29
> 입력: `01_다각도분석_claude.md`, `02_검토_codex.md`
> 결과: **사용자 승인 요청**

---

## 1. 쉬운 말로 요약

운영자가 격리 후보 묶음을 승인할 때 **정확히 어느 묶음인지**를 명확히 식별하는 방식:

- **기본 (접근 X)**: 집합 전체를 **해시 하나로 식별**. 승인 요청 시점에 서버가 다시 계산해서 일치 확인. 불일치면 `409`.
- **보조 (접근 Y)**: 운영자가 **일부만** 선택할 때 ID 리스트 전송 (상한 1000)
- **자동 반복 (추가)**: 수천 장 넘는 대량은 **서버가 미리 만든 manifest(불변 명세) 참조**로 승인
- **별도 기능 (접근 Z 변형)**: "**규칙 기반 자동 격리**"를 **다른 기능**으로 분리. 승인 API 자체에는 넣지 않음

---

## 2. Codex가 가져온 중요한 지적 (제가 수용)

### 2.1 해시 알고리즘 전면 보강

**제 1차 분석**: 정렬된 UUID + 콜론 연결 + SHA-256

**Codex 지적**:
- UUID만으로는 **"같은 UUID인데 이미지 내용이 바뀐 경우"** 감지 못 함
- `scope_hash_version` 필드 필요 (알고리즘 버전)
- canonical JSON 또는 길이 접두 인코딩 권장
- 승인 사유·운영자 정보는 해시에 **섞지 말고** approval_event에 따로

**수정안 (Codex 권고 수용)**:
- `scope_hash_version: int` 신규 필드
- 해시 입력 = **각 항목에 UUID + object_sha256**을 함께 포함하는 canonical JSON
- 또는 `scope_hash` (UUID만) + `content_manifest_hash` (내용 포함) **분리 필드** 중 선택

### 2.2 Y 1000 상한의 실제 의미

**Codex 분석**: v3 `auto_pruning`은 `max_prune_ratio=0.15` (15%). 클래스당 **6,667장 넘으면** 15%만으로도 **1000 초과**. 여러 약한 클래스 합치면 훨씬 더 큼.

**함의**:
- Y는 **수동 선택 보조**에만 사용. 자동 반복엔 부적합
- 자동 반복 대량 처리는 **서버 생성 manifest 참조** 방식 필요 (X 외 추가 경로)

### 2.3 Z 재평가 — 완전 배제 반대

**Codex 지적**: Z의 조건 재사용은 **독립 가치**가 있음 (정기 정화, 반복 규칙). 완전 폐기는 과함.

**조정안**:
- **승인 API에서 Z 배제** (유지)
- Z의 조건 재사용을 **별도 "규칙 기반 자동 격리" 기능**으로 분리
- 이 규칙은 매 실행마다 **결과 manifest를 X처럼 불변 고정**
- Phase 2.5 또는 Phase 3에서 상세 설계 (현 Phase 2에는 "존재한다" 수준의 참조만)

---

## 3. Phase 2 반영 상세 (최종안)

### 3.1 §6.4 `isolation_access_control.scope_hash` 알고리즘 명세

**새 규약**:
```
scope_hash_version: 1
입력: canonical JSON 배열, 각 원소 = {
  "isolation_id": UUID (하이픈 포함 소문자 36자),
  "object_sha256": char(64) (이미지 바이너리 SHA-256)
}
배열은 isolation_id ASCII 바이트 오름차순 정렬
빈 집합, 중복, 유효하지 않은 UUID는 거부
해시 출력: SHA-256의 소문자 16진 64자
```

**신규 필드** (§3.1 `isolation_access_control`):
- `scope_hash_version: int NOT NULL DEFAULT 1` — 알고리즘 버전
- `scope_item_count: int NOT NULL` — 참고용 건수 (해시와 중복 안전장치)

### 3.2 §2.3 Processing — 신규 API

```
POST /admin-api/isolation/bulk-approvals
  { mode: enum('hash', 'ids', 'manifest_ref'),
    // mode=hash:
    scope_hash: char(64)?, scope_hash_version: int?, expected_count: int?,
    query_spec: JSON?, // 서버가 재계산 시 쓰는 조건
    // mode=ids:
    isolation_ids: UUID[]?, // 1~1000
    // mode=manifest_ref:
    manifest_id: UUID?, // 서버가 사전 생성한 불변 manifest
    reason: string,
    idempotency_key: UUID }
  → 201 { approval_event_id, scope_hash, scope_item_count,
          processed_ids_count }
  → 409 { current_hash, current_count, changed_at } (hash mode 불일치)
  → 422 (ids mode에서 1000 초과)
```

### 3.3 자동 반복 대량 처리용 manifest 엔티티

**신규 테이블 `isolation_bulk_manifest`** (§3.1):
```
{ manifest_id: UUID PK,
  created_by: UUID (운영자 또는 시스템),
  triggered_by_training_run_id: UUID|null FK,
  triggered_by_cycle_id: UUID|null FK→auto_pretrain_cycle,
  scope_hash: char(64),
  scope_hash_version: int,
  item_count: int,
  item_list_object_key: string(512), // object_storage에 UUID 리스트 JSON
  state: enum('pending_approval', 'approved', 'expired'),
  created_at: datetime,
  expires_at: datetime (기본 7일) }
```

### 3.4 §4.8 `isolation_set_hash`와 §6.4 `scope_hash` 관계

**Codex 지적 반영**:
- `isolation_set_hash` (§4.8): **반복 간 격리 집합 변화 추적용** (안정화 반복 번호 지표)
- `scope_hash` (§6.4): **승인 범위 식별용**
- 두 해시는 **같은 알고리즘(scope_hash_version=1)** 사용하되 **용도가 다름**
- Phase 2 §4.8에 명시 문장 추가: "isolation_set_hash는 scope_hash와 동일 알고리즘 사용"

### 3.5 §6.4 접근 Z 처리

**현 Phase 2**: "Z(규칙 기반 자동 격리)는 별도 기능으로 분리된다. 상세는 Phase 2.5 또는 Phase 3에서 설계" 한 문장 추가

**후속 설계 목록** (Phase 2.5/3에서):
- `isolation_rule` 엔티티: 규칙 정의 (조건 · 활성 기간 · 한도 · 작성자)
- `isolation_rule_execution`: 각 실행의 manifest 생성
- 실행 결과 승인은 **본 쟁점의 bulk-approvals API로 위임** (manifest_ref 모드)

---

## 4. 가정 vs. 실측 필요

| 항목 | 가정 | 실측 필요 |
|---|---|---|
| v4 자동 반복 1회 평균 격리 건수 | 수백~수천 | 실운영 데이터 (Codex 지적대로 v3 수치는 기준선) |
| manifest 저장소 크기 | 수천 장 UUID 리스트 ~수백 KB | 실측 |
| 운영자가 수동 선택 모드 쓰는 비율 | 25% 정도 | 실측 |

---

## 5. 남은 설계 질문 (사용자 결정)

### Q1. scope_hash 입력에 UUID + object_sha256 **같이** 넣기 vs. **분리 필드**

**선택지 ①**: `scope_hash` 하나에 **UUID + object_sha256 통합** (해시 하나로 집합+내용 보증)
**선택지 ②**: `scope_hash`(UUID만) + `content_manifest_hash`(내용 포함) **별도 필드** (목적 분리)

**Claude 추천**: **②** — Codex 지적대로 "두 의미를 한 해시에 섞지 말고 필드 이름으로 구별". 감사 시 추적 명확.

### Q2. manifest 참조 모드 추가 시점

**선택지 ①**: 지금 Phase 2에 **포함** — 자동 반복 대량 처리를 Phase 2에서 완전 해결
**선택지 ②**: 지금은 **X + Y만**, manifest 참조는 Phase 3 구현 때 추가 (다음에 발견되는 쟁점으로)

**Claude 추천**: **①** — Codex가 "자동 반복은 Y 못 쓴다"고 명확히 지적. manifest 참조가 **필수 설계 요소**이므로 지금 포함.

### Q3. Z의 "규칙 기반 자동 격리" 기능 시점

**선택지 ①**: 본 쟁점에서 **"별도 기능으로 분리" 한 줄 언급만** 추가. 설계는 Phase 2.5/3에서.
**선택지 ②**: 본 쟁점에서 **최소 엔티티(isolation_rule, isolation_rule_execution)까지 추가** 설계.

**Claude 추천**: **①** — Z 기능은 본 쟁점의 "승인 범위 식별" 주제와 축이 다름. Phase 2.5/3에서 독립 설계가 깔끔.

---

## 6. 사용자 승인 요청

- **(가) 이대로 OK** — X 기본 + Y 보조 + manifest 참조 + Z 별도 기능 참조. Q1=②, Q2=①, Q3=①
- **(나) 부분 수정** — Q1/Q2/Q3 바꾸고 싶음
- **(다) 접근 반대** — X 아닌 다른 방식
- **(라) 질문 있음**

---

## 7. 승인 후 반영 사항 (Phase 2 본문 업데이트 시)

- §6.4 scope_hash 알고리즘 명세 (version·canonical JSON·중복 제거)
- §3.1 `isolation_access_control`에 `scope_hash_version`, `scope_item_count` 추가
- §3.1 신규 테이블 `isolation_bulk_manifest`
- §2.3 신규 API `POST /admin-api/isolation/bulk-approvals` (hash·ids·manifest_ref 3모드)
- §4.8 isolation_set_hash와 scope_hash 알고리즘 공유 명시
- §6.4 "규칙 기반 자동 격리 기능은 별도 기능으로 분리, Phase 2.5/3 설계 대상" 추가
- (선택지 ②) `content_manifest_hash` 별도 필드 (Q1 결정 시)
