# 어드민 UI 공통 표준 v1.0
> 작성: Claude (오케스트레이터) · 2026-12-15
> 근거: docs/design/diagrams/wf_*.png 와이어프레임 전수 대조

---

## 1. 전역 레이아웃

- **사이드바 없음.** 전체 화면 너비 사용.
- **상단 헤더**: `Healthpiard LFM Admin` 로고(좌) · 현재 화면명(중앙) · `사용자명 | 역할`(우)
- **파이프라인 탭 내비게이션**: 헤더 바로 아래 고정

```
수집  >  품질·격리  >  스냅샷  >  학습  >  평가  >  릴리스  >  전체현황
```

| 단계 | 소속 화면 경로 |
|---|---|
| 수집 | `/classes*`, `/images*` |
| 품질·격리 | `/quality*`, `/isolation*` |
| 스냅샷 | `/snapshots*` |
| 학습 | `/training*`, `/cycles*` |
| 평가 | `/evaluations*`, `/golden*` |
| 릴리스 | `/releases*` |
| 전체현황 | `/` (대시보드) |

현재 경로에 해당하는 단계: 녹색 배경 강조. 나머지: 흰 배경.  
단계별 상태 뱃지(완료/준비/실행중/블리클래스/승인대기)는 대시보드 API 데이터 기반으로 표시.

---

## 2. 목록 화면 공통 규칙

### 2.1 필터 영역
- 검색어 입력(text): placeholder `{엔티티명} 검색...`, debounce 300ms
- 셀렉트박스 필터: 결과를 결정짓는 모든 조건을 셀렉트박스로 제공
  - **표시는 반드시 한글 명칭** (코드/ID 절대 금지)
  - 예) `draft` → `임시`, `active` → `활성`, `retired` → `비활성`
  - 예) `running` → `실행중`, `done` → `완료`, `failed` → `실패`, `pending` → `대기중`
- 클래스 필터: API에서 클래스 목록 조회 → `display_name` 표시, `class_id` 전송
- 클래스 목록처럼 고정 옵션이 명확한 경우 탭 버튼 방식 허용

### 2.2 페이지당 건수 선택 (필수)
- 위치: 목록 테이블 우측 상단 또는 페이지네이션 좌측
- 선택지: **10 / 20 / 30 / 50 / 100**
- 기본값: **20**
- 변경 시 1페이지로 초기화 후 재조회

### 2.3 페이지네이션
- 형식: `이전  1  2  3  다음` (와이어프레임 패턴)
- 총 건수 및 현재 범위 표시: `총 N건 중 X–Y`

### 2.4 테이블 컬럼 기준
- ID/UUID 계열 컬럼: 표시 금지 또는 최대 8자리+`…` 약식
- 날짜: `MM-DD HH:mm` 형식 (연도 생략)
- 상태 뱃지: 한글 명칭 + 색상 (통과·완료=초록, 실패·블리클래스=빨강, 대기·임시=노랑, 나머지=회색)

---

## 3. 이미지 목록 — 그리드 카드 레이아웃

이미지 목록(`/images`)은 테이블이 아닌 **4열 그리드 카드** 사용.  
각 카드: 이미지 썸네일(상단) + 클래스명(하단 좌) + 상태 뱃지(하단 우).  
카드 클릭 → 이미지 상세로 이동.

---

## 4. 상세 화면 공통 규칙

- 엔티티의 가장 중요한 속성을 **한글 라벨**로 명시적 표시 (raw JSON/key 나열 금지)
- 이미지 관련 화면: 이미지 미리보기 필수 (좌측 패널)
- 클래스명은 `display_name` 사용 (class_id/version_id 표시 금지)
- 액션 버튼: 위험 액션(격리/삭제)=빨강, 승인/확정=초록, 중립=어두운 배경

---

## 5. 색상 및 스타일

| 항목 | 값 |
|---|---|
| 헤더 배경 | `#1a2332` (짙은 네이비) |
| 파이프라인 탭 활성 | `#2d7a4f` (녹색) |
| 테이블 헤더 | `#1a2332` (네이비) + 흰 글자 |
| 상태: 통과/완료 | 텍스트 `#2d7a4f` |
| 상태: 블리클래스/실패 | 텍스트 `#e53e3e` |
| 상태: 대기/임시 | 텍스트 `#d69e2e` |
| 상태: 진행중 | 텍스트 `#3182ce` |
| 뱃지 배경 | 상태색 10% 투명도 |

---

## 6. 적용 대상 화면 목록 (37개)

| 화면ID | 경로 | 우선순위 |
|---|---|---|
| LFM.DASH.01 | / | P0 |
| LFM.CLASS.LIST | /classes | P0 |
| LFM.CLASS.DETAIL | /classes/:id | P0 |
| LFM.CLASS.CREATE | /classes/new | P1 |
| LFM.IMG.LIST | /images | P0 |
| LFM.IMG.DETAIL | /images/:id | P0 |
| LFM.IMG.IMPORT | /images/import | P1 |
| LFM.QUAL.LIST | /quality | P1 |
| LFM.ISOL.LIST | /isolation | P1 |
| LFM.ISOL.DETAIL | /isolation/:id | P1 |
| LFM.ISOL.BULK | /isolation/bulk | P2 |
| LFM.SNAP.LIST | /snapshots | P1 |
| LFM.SNAP.CREATE | /snapshots/new | P2 |
| LFM.SNAP.DETAIL | /snapshots/:id | P1 |
| LFM.TRAIN.LIST | /training | P0 |
| LFM.TRAIN.EXEC | /training/new | P1 |
| LFM.TRAIN.DETAIL | /training/:id | P1 |
| LFM.CYCLE.LIST | /cycles | P1 |
| LFM.CYCLE.DETAIL | /cycles/:id | P2 |
| LFM.GOLDEN.LIST | /golden | P1 |
| LFM.GOLDEN.CREATE | /golden/new | P2 |
| LFM.EVAL.RESULT | /evaluations | P0 |
| LFM.EVAL.MATRIX | /evaluations/:id/matrix | P1 |
| LFM.EVAL.BLEED | /evaluations/:id/bleed | P1 |
| LFM.REL.LIST | /releases | P1 |
| LFM.REL.BUILD | /releases/build | P1 |
| LFM.REL.DETAIL | /releases/:id | P1 |
| LFM.FEED.LIST | /feedback | P2 |
| LFM.FEED.VERIFY | /feedback/:id/verify | P2 |
| LFM.FEED.IMPACT | /feedback/impact | P2 |
| LFM.CFG.OPS | /config | P1 |
| LFM.CFG.HISTORY | /config/history | P2 |
| LFM.OPS.LIST | /operators | P2 |
| LFM.OPS.CREATE | /operators/new | P2 |
| LFM.OPS.DETAIL | /operators/:id | P2 |
| LFM.ROLE.LIST | /roles | P2 |
| LFM.AUTH.LOGIN | /login | P0 |
