# 쟁점-06 — 첫 릴리스 Golden 콜드 스타트: 다각도 분석 (Claude)

> 작성자: Claude · 작성일: 2026-11-29
> 쟁점 원 번호: V-1 치명 1.1 (PARTIAL)
> 참조: Phase 2 §2.4 Snapshot·§3.2 golden_set_version·§6.1 Golden Set 운영, V-1 §1.3 B.1
> 적용 개선: v3 선조사·검증/가정 분리·직교 3접근·구체 스키마

---

## 1. 공백 요약 (쉬운 말)

**상황**: 플랫폼을 처음 시작. 첫 번째 모델 릴리스 후보가 평가를 받아야 함. 그런데 **평가 기준이 될 Golden Set(불변 평가 사진 묶음)이 아직 없음**.

**현재 설계 (Phase 2)**:
- `golden_set_version` 테이블 있음 (불변 버전 관리)
- §2.4: "Golden 후보 생성은 별도 권한·절차로 운영"
- §6.1: 새 클래스가 기존 Golden에 없으면 `coverage_mismatch` + `insufficient_support`

**공백**:
- **첫 Golden 버전을 어떻게 만드는가**? (처음엔 기존 Golden 자체가 없음)
- **클래스별 몇 장 이상**이어야 Golden에 포함할 수 있는가?
- 처음 생성 승인 권한·흐름이 명시되지 않음

**왜 중요한가**: Golden이 없으면 **첫 릴리스 자체가 불가능**. "플랫폼 첫 시작"이 막힘.

---

## 2. v3 참조 선조사 결과

**v3에 Golden Set 개념 자체가 없음**:
- v3는 스냅샷 TEST split을 그대로 평가에 사용
- `trainer/core.py:195-204`: 스냅샷마다 TEST 재생성 → **릴리스 간 비교 기준이 매번 바뀜**
- **v4 신규 설계**

**함의**: v3 코드 참조 없음. Phase 2 §3.2 `golden_set_version`과 §6.1 원칙만 기반.

---

## 3. 직교 3가지 접근

### 접근 X — 운영자 수동 큐레이션

**축**: "운영자가 **처음부터 하나씩 선택**하여 Golden 세트 큐레이션"

**뭘 하는가**:
1. 플랫폼 관리자가 UI에서 각 클래스별로 "평가용으로 쓸 사진"을 **수동 선택**
2. 최소 N장/클래스 충족되면 "Golden 후보 제출" → 운영자 승인 → `golden_set_version{version_no=1, state=approved}` 발행
3. 이후 버전부터는 X 또는 Z 방식으로 추가·교체

**구체 스키마**:
- `golden_set_candidate` 신규 테이블:
  ```
  { candidate_id, class_version_id, image_id, added_by, added_at, state: enum('pending','selected','rejected') }
  ```
- 승인 후 `golden_set_item`으로 복사되고 candidate는 `selected` 상태
- 신규 API: `POST /admin-api/golden-sets/candidates`, `PATCH /admin-api/golden-sets/candidates/{id}`, `POST /admin-api/golden-sets/versions`

**장점**:
- **품질 신뢰도 최상** — 운영자가 명시적 선택
- 첫 Golden의 **대표성 보장** (다양한 각도·조명 포함 등)
- 감사·투명성 좋음

**단점**:
- **시간 많이 걸림** — 클래스 20개 × 30장 = 600장 수동 선택
- 플랫폼 "첫 시작" 시간 지연
- 운영자 부담

---

### 접근 Y — 첫 스냅샷 TEST에서 분리 복사

**축**: "첫 번째 승인 스냅샷의 TEST split을 **별도 버전으로 복사**해 Golden으로"

**뭘 하는가**:
1. 플랫폼 초기 데이터로 첫 스냅샷 생성 (train/val/test 분할)
2. 첫 스냅샷이 승인되면 자동으로 **TEST split 이미지들을 `golden_set_item`으로 복사** (별도 버전 발행)
3. 이후부터는 스냅샷 TEST와 Golden은 **독립 운영** (쟁점-02 §4.9 집계 불변 유지)

**중요 제약** (쟁점-02에서 확정):
- "스냅샷 TEST는 Golden과 절대 혼합하지 않는다" — Phase 2 §4.9
- **복사 후 Golden은 불변**, 이후 스냅샷은 Golden과 분리 운영

**구체 스키마**:
- `golden_set_version.derived_from_snapshot_id: UUID|null` 신규 필드 (첫 버전만 null 아님)
- 자동 복사 로직: 첫 스냅샷 승인 → `golden_set_version{version_no=1, derived_from_snapshot_id=X}` + `golden_set_item` 전체 복사
- 신규 API: `POST /admin-api/golden-sets/bootstrap-from-snapshot` `{snapshot_id, reason}`

**장점**:
- **빠른 콜드 스타트** — 첫 스냅샷만 있으면 Golden 자동 생성
- 추가 수동 선택 없음
- 코드가 자동 복사

**단점**:
- 첫 Golden의 **대표성이 스냅샷 TEST 분할 품질에 의존**
- 쟁점-02 §4.9와의 미묘한 긴장 — "복사 후 분리"인지 "공유"인지 명확히 해야 함
- 스냅샷 분할 알고리즘(split_seed)이 Golden 품질에 영향

---

### 접근 Z — 자동 샘플링 + 운영자 승인

**축**: "서버가 **수집량 기반으로 후보 추천**, 운영자가 검토·승인"

**뭘 하는가**:
1. 클래스별 수집량이 최소 임계 넘으면 서버가 자동으로 샘플링 후보 추천:
   - 다양성 기준: 해상도·시간대·사진 소스 분산
   - 품질 기준: `image_quality.decision='accepted'`만
2. 운영자 UI에 "클래스 A를 위한 Golden 후보 N장" 표시
3. 운영자가 추천 이미지 중 **확인하고 OK** 또는 **일부 교체** (반자동)
4. 승인 → Golden 버전 발행

**구체 스키마**:
- `golden_set_candidate.recommendation_source: enum('operator_manual', 'auto_sampled')`
- 자동 샘플링 서비스 — `goldenset_recommender`
- 신규 API: `GET /admin-api/golden-sets/recommendations?class_version_id=X&target_count=N`
- config 키: `golden_set.auto_sampling.diversity_criteria`

**장점**:
- **수동(X)의 품질**과 **자동(Y)의 속도** 중간
- 운영자가 검증 유지
- 다양성·품질 자동 고려

**단점**:
- 샘플링 알고리즘 설계 복잡
- 알고리즘이 편향되면 Golden도 편향
- 구현 공수 큼

---

## 4. 비교 표 (검증됨 / 가정)

| 기준 | X: 수동 | Y: 스냅샷 복사 | Z: 자동 샘플링 |
|---|---|---|---|
| **첫 Golden 생성 속도** (검증됨) | ★ (수동 선택 시간) | ★★★ (자동 복사) | ★★ (추천 후 확인) |
| **Golden 품질·대표성** (가정) | ★★★ (운영자 명시) | ★★ (TEST 분할 품질 의존) | ★★ (알고리즘 품질 의존) |
| **운영자 부담** (가정) | ★ (많음) | ★★★ (거의 없음) | ★★ (확인 작업) |
| **쟁점-02 §4.9 집계 불변 호환** (검증됨) | ★★★ (독립 생성) | ★★ (복사 명확히 분리 필요) | ★★★ (독립 생성) |
| **구현 복잡도** (가정) | ★★ (UI + API) | ★★★ (복사 로직만) | ★ (샘플링 알고리즘) |
| **첫 사용 사례 적합** (가정) | ★★★ (신중한 시작) | ★★ (빠른 시작) | ★★ (중간) |
| **감사·투명성** (검증됨) | ★★★ (명시 선택) | ★★ (자동 복사 로그) | ★★ (알고리즘 로그) |
| **Phase 2 영향 범위** (가정) | candidate 테이블 + API | golden_set_version 1필드 | 샘플링 서비스 신규 |

---

## 5. 1차 추천 (최종 결정 전)

**추천: 접근 X (수동 큐레이션) 기본 + Y (스냅샷 복사)를 "빠른 시작" 보조 옵션**

**이유**:
1. **첫 Golden은 품질 최상이어야 함** — 이후 모든 릴리스 평가의 기준이 되므로 운영자 명시 선택 필요
2. **Y는 긴급·초기 시작에 선택 가능** — 플랫폼 PoC(개념 증명) 단계처럼 "일단 빨리 시작" 필요 시
3. **Z는 Phase 3로 미룸** — 샘플링 알고리즘 설계가 커지면 Phase 2 범위 초과. Phase 3·추후 운영 데이터 수집 후 설계

**혼합 흐름**:
- **기본 경로 (X)**: 운영자가 플랫폼 세팅 시 Golden 후보 수동 선택 → 승인 → 첫 Golden 버전 발행
- **빠른 시작 (Y)**: `POST /admin-api/golden-sets/bootstrap-from-snapshot` 호출 시 명시 승인과 함께 첫 스냅샷 TEST를 Golden으로 **복사**. 이후부터 분리 운영.
- **최소 표본 기준**: 클래스별 10장 (config로 조정 가능)

---

## 6. Phase 2 반영 상세 (예정)

### 6.1 §3.2 `golden_set_version` 추가 필드

```sql
derived_from_snapshot_id UUID NULL FK→dataset_snapshot
creation_mode ENUM('manual_curation', 'bootstrap_from_snapshot') NOT NULL
```

### 6.2 §3.2 신규 테이블 `golden_set_candidate`

```sql
candidate_id UUID PK,
golden_version_id UUID NULL FK→golden_set_version, -- 발행된 버전에 속하면 설정
class_version_id UUID NOT NULL FK→food_class_version,
image_id UUID NOT NULL FK→image_object,
assignment_id UUID NOT NULL FK→class_assignment,
state ENUM('pending','selected','rejected') NOT NULL,
added_by UUID NOT NULL,
added_at DATETIME NOT NULL,
reviewed_by UUID NULL,
reviewed_at DATETIME NULL,
rejection_reason TEXT NULL,
INDEX (golden_version_id, state),
INDEX (class_version_id, state)
```

### 6.3 §2.4 Snapshot — Golden 생성 API 추가

```
POST /admin-api/golden-sets/candidates
  { class_version_id, image_ids: UUID[] } → 후보 다수 추가
PATCH /admin-api/golden-sets/candidates/{id}
  { state: 'selected'|'rejected', reason } → 후보 승인/거부
POST /admin-api/golden-sets/versions
  { candidate_ids: UUID[], reason, idempotency_key }
  → 선택된 후보들로 version 발행
POST /admin-api/golden-sets/bootstrap-from-snapshot (빠른 시작용)
  { snapshot_id, reason, idempotency_key }
  → 스냅샷 TEST → 첫 Golden 버전 자동 복사 (운영자 승인 이벤트 필수)
```

### 6.4 §6.1 Golden Set 운영 보강

- **첫 생성 트리거**: 운영자가 명시 호출 (X 또는 Y)
- **최소 표본 기준**: config `golden_set.min_items_per_class` (기본 10)
- 클래스별 표본이 기준 미달이면 Golden 버전 발행 거부 `insufficient_support` 응답
- 승인 권한: `golden_set_curator` 역할 (쟁점-02의 `feedback_verifier`·`quality_owner`와 유사한 role)

### 6.5 §4.9 집계 불변과의 관계

- Y (스냅샷 복사) 시 Golden은 **발행 즉시 불변**이 되어 §4.9 원칙 유지
- 원본 스냅샷 TEST는 스냅샷의 생애주기를 따르고 Golden과 별도 관리

---

## 7. 가정 vs. 실측

| 항목 | 가정 | 실측 필요 |
|---|---|---|
| 최소 표본 기준 10장 | 통계 최소 수준 | Phase 3 운영 후 조정 |
| 수동 큐레이션 시간 | 클래스당 15~30분 | 실제 사용성 테스트 |
| Y "빠른 시작"이 PoC에 유용 | 가설 | 실제 PoC 시나리오 |

---

## 8. Codex에게 핵심 질문 3개

1. **Y 접근이 쟁점-02 §4.9 "스냅샷 TEST와 Golden 혼합 금지" 원칙과 실제 충돌인가**? 복사 시점에 완전 분리되면 위반 아님 — 이 해석이 맞는가?
2. **최소 표본 기준 10장/클래스**가 통계적으로 충분한가? Phase 1 P2의 "클래스별 학습 이미지 30장"과 **다른 의미**인가 (평가 vs. 학습)?
3. **`golden_set_curator` 신규 역할**이 쟁점-02에서 설계한 `feedback_verifier`·`quality_owner`와 **충돌·중복**인가, 아니면 별도 역할이어야 하는가?
