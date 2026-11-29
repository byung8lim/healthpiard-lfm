# 쟁점-06 — 최선안 (Claude)

> 작성자: Claude · 작성일: 2026-11-29
> 입력: `01_다각도분석_claude.md`, `02_검토_codex.md`
> 결과: **사용자 재확인 필요** (Codex 지적으로 1차 추천 일부 수정)

---

## ⚠️ 중요한 변경 (1차 → 최선안)

Codex가 **Y 접근 조건 대폭 엄격화**와 **역할 설계 Phase 지연**을 지적해 추천이 바뀌었습니다.

### 변경 1: Y 접근의 기본 노출 제거

**1차 제안**: Y "스냅샷 TEST 복사" = 빠른 시작 보조 (일반 TEST 허용)

**Codex 반대 이유**: 일반 TEST는 **학습·모델 선택·조기 종료·임계값 조정·Bleed 판단**에 이미 쓰였을 수 있음 → Golden으로 재사용 시 **데이터 누출(data leakage)** 발생. 수치는 재현 가능해도 **일반화 성능의 독립 증거 아님**.

**수정안**: Y는 **엄격한 조건 충족 시에만** 허용:
- TEST가 **사전에 Golden 용도로 따로 추출된 독립 표본**임을 증명
- 학습·튜닝·모델 선택에 쓰이지 않았다는 **`development_exposure_status` 플래그**
- 이 전제 없으면 **Y 금지**
- 기본 경로에서는 Y 노출 안 함 (X만 기본)

### 변경 2: `golden_set_curator` 신규 역할 안 만듦

**1차 제안**: 신규 역할 추가

**Codex 반대 이유**: 쟁점-02 결론(운영자 엔티티·범용 역할은 Phase 2.5/3 후속)과 일관되게, **Phase 2에는 권한(capability) 단위만** 정의.

**수정안**: `golden.candidate.create`·`golden.version.review`·`golden.version.approve` **권한만 명시**. 역할 매핑은 Phase 2.5/3.

### 변경 3: 10장 "임시 하한" 명시

**1차 제안**: `min_items_per_class=10` 기본값

**Codex 지적**: scikit-learn에 최소 N 권고 없음. "통계적 신뢰성 보증"으로 오해 소지.

**수정안**: 10을 **"운영 시작 제안값 — 통계적 충분성 미보장"**으로 표기. Gate 자동 통과 아님.

---

## 1. 쉬운 말로 최종 요약

플랫폼 첫 Golden Set 만들기:

- **방식**: **접근 X만 기본** — 운영자가 처음부터 수동 선택
- **Y 조건부 허용**: "원래 Golden 용도로 따로 떼어낸 사진"이면 OK. 그냥 스냅샷 TEST 복사는 **금지**
- **Z 배제**: 자동 샘플링 알고리즘은 Phase 3
- **최소 10장/클래스**: **임시 하한**. 통과해도 자동 OK 아님. 표본수·신뢰구간 함께 봐야 함
- **권한 분리**: 후보 생성자 ≠ 승인자 (자기 승인 금지)
- **역할 체계**: Phase 2.5/3에서 통합 설계

---

## 2. Codex 지적 전원 수용

| 지적 | 수용 |
|---|---|
| Y 조건 엄격화 | 기본 Y 제거, 사전 보류 split만 허용 |
| 10장 "통계 보증 아님" 명시 | §6.1 각주로 추가 |
| 평가 분모 vs. 학습 30장 분리 | `golden_set.min_items_per_class` 키 이름 분리 |
| curator 신규 역할 지연 | capability 단위 정의, Phase 2.5/3 역할 매핑 |
| 추가 필드 다수 | 아래 §3.1 반영 |
| 발행 API 검증 조건 | §3.3 반영 (자기 승인 금지 등) |

---

## 3. 최종 설계 (수정판)

### 3.1 §3.2 `golden_set_version` 확장 필드

```sql
version_no INT UNIQUE NOT NULL,
state ENUM('candidate', 'approved', 'retired') NOT NULL,
creation_mode ENUM('manual_curation', 'bootstrap_from_hold_out_split') NOT NULL,
derived_from_snapshot_id UUID NULL FK→dataset_snapshot,
source_manifest_hash CHAR(64) NOT NULL,
curation_policy_version VARCHAR(40) NOT NULL,
class_map_hash CHAR(64) NOT NULL,
preprocess_contract_hash CHAR(64) NOT NULL,
item_count_by_class JSON NOT NULL, -- {class_version_id: count}
overlap_check_hash CHAR(64) NOT NULL, -- TEST 중복 검사 결과
development_exposure_status ENUM('isolated', 'tested_only', 'exposed') NOT NULL,
  -- isolated=학습 미노출, tested_only=별도 평가에만, exposed=학습/튜닝 사용됨(Y 금지 사유)
created_by UUID NOT NULL,
approved_by UUID NULL, -- state=approved 시 필수
approval_event_id UUID NULL FK→approval_event,
created_at DATETIME NOT NULL,
approved_at DATETIME NULL
```

### 3.2 §3.2 `golden_set_item` 확장 필드

```sql
assignment_id UUID NOT NULL FK→class_assignment,
byte_hash CHAR(64) NOT NULL, -- 바이너리 중복 검사용
label_verification_state ENUM('verified', 'pending') NOT NULL,
label_verified_by UUID NULL,
inclusion_reason TEXT NULL
```

### 3.3 §3.2 신규 테이블 `golden_set_candidate`

```sql
candidate_id UUID PK,
golden_version_id UUID NULL FK→golden_set_version,
class_version_id UUID NOT NULL FK→food_class_version,
image_id UUID NOT NULL FK→image_object,
assignment_id UUID NOT NULL FK→class_assignment,
state ENUM('pending', 'selected', 'rejected') NOT NULL,
added_by UUID NOT NULL,
added_at DATETIME NOT NULL,
reviewed_by UUID NULL,
reviewed_at DATETIME NULL,
rejection_reason TEXT NULL,
INDEX (golden_version_id, state),
INDEX (class_version_id, state)
```

### 3.4 §2.4 Admin API — Golden 발행

```
POST /admin-api/golden-sets/candidates
  { class_version_id, image_ids: UUID[] }
  → 후보 생성 (권한: golden.candidate.create)

PATCH /admin-api/golden-sets/candidates/{id}
  { state: 'selected'|'rejected', reason }
  → 후보 심사 (권한: golden.version.review)

POST /admin-api/golden-sets/versions
  { candidate_ids: UUID[], reason, idempotency_key }
  → 선택 후보로 Golden 버전 발행 (권한: golden.version.approve)
  → 검증 조건 (모두 통과해야):
    1. 각 클래스별 최소 표본 수(10) 충족
    2. TEST 이미지와 byte_hash 중복 없음 (overlap_check_hash 산출·저장)
    3. 라벨 verified 상태
    4. **창작자(added_by) ≠ 승인자(approved_by)**
    5. idempotency_key 멱등성
  → 응답: { golden_version_id, overlap_check_hash, item_count_by_class }
  → 422 (검증 실패 사유 명시)

POST /admin-api/golden-sets/bootstrap-from-hold-out-split (Y, 엄격 조건)
  { snapshot_id, reason, development_exposure_status, idempotency_key }
  → **입력 snapshot이 'isolated' 상태 증명** 필요
  → development_exposure_status='exposed'면 즉시 거부
  → TEST 복사가 아니라 "별도 보류 split"만 허용
```

### 3.5 §6.1 Golden Set 운영 보강

**추가할 문장들**:
- "Golden 평가 분모와 Phase 1 P2의 **학습 이미지 분모는 서로 다른 모집단**이다. 한쪽 충족으로 다른 쪽을 충족하지 않는다."
- "클래스별 최소 10장(`golden_set.min_items_per_class`)은 **운영 시작 제안값**이며, 통계적 충분성을 보증하지 않는다. 표본수 산정과 신뢰구간은 Phase 3에서 확정한다."
- "표본수 10 미만은 `insufficient_support`. 10 이상이어도 클래스별 정밀도·재현율·F1과 신뢰구간을 표본수와 함께 보고하며, Gate 합격을 자동으로 의미하지 않는다."
- "80% 품질 기준 통과/실패 판정은 신뢰구간 하한 기준을 Phase 3 전에 정하기 전에는 '관측값'과 '판정 가능 여부'를 분리해 표시한다."

### 3.6 권한(capability) 정의

```
golden.candidate.create     - 후보 이미지 추가
golden.candidate.review     - 후보 심사(선택/거부)
golden.version.approve      - 버전 발행 승인 (창작자와 분리)
golden.version.retire       - 버전 은퇴 (사용 중지)
```

**역할 매핑은 Phase 2.5/3에서 확정**. Phase 2는 capability 단위 보장만 명시.

### 3.7 config-registry 신규 키

```
golden_set.min_items_per_class: int DEFAULT 10 (범위 1~1000)
  -- 설명: 운영 시작 제안값, 통계적 충분성 미보장
golden_set.require_distinct_creator_approver: bool DEFAULT true
  -- 설명: 창작자-승인자 분리 강제
```

---

## 4. 가정 vs. 실측

| 항목 | 가정 | 실측 필요 |
|---|---|---|
| 10장 하한 | 임시, 통계 미보증 | Phase 3 표본수 산정 |
| X 수동 큐레이션 시간 | 클래스당 15~30분 | 실제 사용성 |
| Y 조건 충족 케이스 발생 빈도 | 거의 없음 | 운영 중 관찰 |

---

## 5. 남은 설계 질문 (사용자 결정)

### Q1. Y 접근 완전 금지 vs. 엄격 조건부 허용

- **선택지 ①**: **엄격 조건부 허용** — `development_exposure_status='isolated'` 증명 시만 (Codex·Claude 추천)
- **선택지 ②**: **완전 금지** — API 자체 없음, 수동 큐레이션만
- **선택지 ③**: 지금 그대로 허용 (1차 Claude 분석대로, Codex 반대 거부)

**Claude 추천**: **①** — 미래 유용성 열어두되 조건으로 데이터 누출 방지

### Q2. 최소 표본 기준 10장

- **선택지 ①**: 10장 "운영 시작 제안값" 표기 (Codex·Claude 추천)
- **선택지 ②**: 더 보수적으로 20장 또는 30장
- **선택지 ③**: [Phase 3에서 확정]만 명시 (지금 기본값 없음)

**Claude 추천**: **①** — 콜드 스타트 가능하도록 하한 필요, 단 통계 미보증 명시

### Q3. 역할 체계

- **선택지 ①**: Phase 2에는 **capability만** 정의, 역할 매핑 Phase 2.5/3 (Codex·Claude 추천)
- **선택지 ②**: 지금 `golden_set_curator` 신규 역할 정의
- **선택지 ③**: 기존 `quality_owner`가 Golden도 담당

**Claude 추천**: **①** — 쟁점-02 결정과 일관, 역할 전체 설계는 통합

---

## 6. 사용자 확인 요청

**중요**: 이전 "추천대로"와 Codex 지적 반영 상태.

- **(가) 수정된 추천 OK** — Y 조건부 + 10장 임시 + capability만. Q1=①, Q2=①, Q3=①
- **(나) 부분 수정** — Q1/Q2/Q3 바꾸고 싶음
- **(다) 질문 있음**

---

## 7. 승인 후 반영 사항

- §3.2 `golden_set_version` 15필드 (기존 + 신규), `golden_set_item` 추가 필드, 신규 `golden_set_candidate` 테이블
- §2.4 신규 API 4개 (candidates·version·bootstrap-from-hold-out-split)
- §6.1 "평가 vs. 학습 분모 분리" + "10장 통계 미보증" 문구
- capability 4개 정의 (`golden.candidate.create` 등)
- config 키 2개 (`min_items_per_class`, `require_distinct_creator_approver`)
- 발행 검증 조건 5개 (표본수·중복·라벨 verified·분리·idempotency)
- `development_exposure_status` enum으로 Y 허용 조건 명문화
- 역할 매핑은 Phase 2.5/3에서 완성 명시 (쟁점-02와 일관)
