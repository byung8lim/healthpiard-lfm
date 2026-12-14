# Codex 실행 지시서 — 어드민 UI 전면 재구현 (A-확장)

> 작성: Claude (오케스트레이터) · 2026-12-15
> 담당: Codex (구현), Claude (검토)
> 브랜치: `refactor/ui-rebuild`
> 근거 문서: `docs/design/ui/UI_STANDARD.md`, `docs/design/diagrams/wf_*.png`
> AGENTS.md v8.1 준수 필수

---

## 필수 선행 작업 (시작 전 반드시 읽기)

1. `docs/design/ui/UI_STANDARD.md` — 전역 레이아웃, 색상, 필터 규칙
2. `docs/design/diagrams/wf_02_dashboard.png` ~ `wf_37_role_list.png` — 각 화면 구현 전 해당 PNG 반드시 열람
3. `docs/design/ui/screens.csv` — 전체 37개 화면 ID, 경로, 요구사항 매핑
4. `server/admin-server/frontend/src/api/` — 기존 API 클라이언트 재사용

---

## 작업 범위

### STEP 1 — 전역 레이아웃 재구성

**삭제 대상**
- `src/components/common/Layout.tsx` 내 사이드바 관련 코드 전체
- 사이드바 메뉴 컴포넌트 전체

**신규 생성**

#### `src/components/layout/PipelineNav.tsx`
상단 고정 파이프라인 탭 내비게이션 컴포넌트.

```
[Healthpiard LFM Admin]  [현재화면명]  [사용자명 | 역할]
[ 수집 ] > [ 품질·격리 ] > [ 스냅샷 ] > [ 학습 ] > [ 평가 ] > [ 릴리스 ] > [ 전체현황 ]
```

- 각 탭은 `Link` 컴포넌트로 해당 그룹 첫 화면으로 이동
- 현재 경로 기준 활성 단계 녹색(`#2d7a4f`) 강조
- 단계-경로 매핑:
  - 수집: `/classes`, `/images`
  - 품질·격리: `/quality`, `/isolation`
  - 스냅샷: `/snapshots`
  - 학습: `/training`, `/cycles`
  - 평가: `/evaluations`, `/golden`
  - 릴리스: `/releases`
  - 전체현황: `/`
- 헤더 배경색: `#1a2332`
- 탭 클릭 시 해당 목록 화면으로 이동

#### `src/components/common/Pagination.tsx` — 전면 교체

```tsx
interface Props {
  page: number;
  pageSize: number;
  total: number;
  onPage: (p: number) => void;
  onPageSize: (s: number) => void;
}
```

- 페이지당 건수 선택: `10 / 20 / 30 / 50 / 100`, 기본 20
- 건수 변경 시 1페이지로 초기화
- 총 건수 및 범위 표시: `총 N건 중 X–Y`
- 버튼: `이전  1  2  3  다음` (와이어프레임 패턴)
- 단일 페이지라도 건수 선택기는 항상 표시

#### `src/components/common/StatusBadge.tsx` — 신규

상태 코드 → 한글 + 색상 변환 공통 컴포넌트.

```tsx
// 매핑 테이블 (코드: [한글, 색상])
const STATUS_MAP: Record<string, [string, string]> = {
  draft:     ['임시',    '#d69e2e'],
  active:    ['활성',    '#2d7a4f'],
  retired:   ['비활성',  '#718096'],
  pending:   ['대기중',  '#d69e2e'],
  running:   ['실행중',  '#3182ce'],
  done:      ['완료',    '#2d7a4f'],
  completed: ['완료',    '#2d7a4f'],
  failed:    ['실패',    '#e53e3e'],
  error:     ['오류',    '#e53e3e'],
  pass:      ['통과',    '#2d7a4f'],
  fail:      ['미달',    '#e53e3e'],
  bleed:     ['블리클래스','#e53e3e'],
  isolated:  ['격리됨',  '#e53e3e'],
  approved:  ['승인대기','#d69e2e'],
  released:  ['배포중',  '#3182ce'],
};
```

뱃지 배경은 해당 색상 15% 투명도 적용.

---

### STEP 2 — 대시보드 (`/`) — `wf_02_dashboard.png` 참조

와이어프레임 3개 섹션 그대로 구현:

**섹션 1 — 지금 해야 할 일**
- 액션 카드 4개 (블리-클래스 격리, 품질 판정 대기, 릴리스 승인 대기, 학습 진행 중)
- 각 카드: 제목, 설명, 건수(빨강/주황/파랑 강조), `처리하기 >` 버튼
- API: `GET /admin-api/dashboard/summary`의 `action_items` 배열 사용
- action_items 없으면 섹션 숨김

**섹션 2 — 파이프라인 현황 (KPI 타일 6개)**
- 총 클래스, 수집 이미지, 격리 이미지, 활성 릴리스, TFLite 하락, 블리-클래스
- 각 타일: 한글 라벨 + 숫자값 + 추가정보 (예: `+820 신규`, `목표 3%p 이내`)

**섹션 3 — 최근 작업 이력**
- 테이블: 시각(MM-DD HH:mm), 단계, 내용, 처리자, 결과(StatusBadge)
- 최대 10건

---

### STEP 3 — 클래스 목록 (`/classes`) — `wf_03_class_list.png` 참조

**필터**
- 검색어: `클래스명 검색...` (text input, debounce 300ms, API `q` 파라미터)
- 탭 버튼: `전체 | 정상 | 블리-클래스 | 미달` (API `filter` 파라미터)

**테이블 컬럼**
클래스명 | 이미지 수 | 품질통과율 | 정확도(%) | TFLite 정확도 | 상태 | 액션(상세 버튼)

- 상태: StatusBadge 사용
- 블리-클래스: 빨간 텍스트 뱃지, 통과: 초록 텍스트
- 액션: `[상세]` 버튼 → `/classes/:id`
- 우측 상단: `[새 클래스 등록]` 버튼

**페이징**: Pagination 컴포넌트 (pageSize 기본 20)

---

### STEP 4 — 클래스 상세 (`/classes/:id`) — `wf_04_class_detail.png` 참조

**좌측 패널 — 기본 정보**
- 클래스명(h2) + 상태 뱃지 (예: `블리-클래스`)
- KPI 가로 배치: 총 이미지 수, 품질 통과율, 정확도(%), TFLite 정확도
- 대표 이미지 샘플: 가로 3장 썸네일 (API에서 샘플 이미지 조회)

**우측 패널 — 혼동 현황**
- 테이블: 혼동 클래스명 | FP 건수 | 영향도(%)
- API: `GET /admin-api/classes/:id/confusion`

**하단 — 격리 이미지**
- 격리 이미지 수 카운트 (빨간 강조)
- API에서 isolation 카운트 조회

---

### STEP 5 — 이미지 목록 (`/images`) — `wf_07_img_list.png` 참조

**필터 (검색바 우측)**
- 클래스 셀렉트: API에서 클래스 목록 조회 → `display_name` 표시, `class_id` 전송
- 상태 셀렉트: 전체/활성/격리됨/대기중 (한글)
- 배치 셀렉트: 전체/할당됨/미할당 (한글)

**레이아웃: 그리드 카드 (4열)**
```
[이미지 썸네일]  [이미지 썸네일]  [이미지 썸네일]  [이미지 썸네일]
  클래스명  [통과]   클래스명  [통과]   클래스명  [통과]   클래스명  [통과]
```
- 카드 클릭 → `/images/:id`
- 썸네일: `GET /admin-api/images/:id/file` (Blob URL)
- 로딩 중: 회색 placeholder

**페이징**: 이전 | 1 | 2 | 3 | 다음 + pageSize 선택

---

### STEP 6 — 이미지 상세 (`/images/:id`) — `wf_08_img_detail.png` 참조

**2단 레이아웃**

좌측 패널 (`이미지 원본`):
- 원본 이미지 크게 표시 (API: `GET /admin-api/images/:id/file`)
- 오류 시 "이미지 없음" 표시

우측 패널 (`이미지 정보` + `모델 예측 결과`):
- **현재 라벨**: `display_name` 굵게 표시
- 등록일: `YYYY-MM-DD HH:mm`
- 배치 ID, 파일명

모델 예측 결과 테이블:
- 컬럼: 클래스 | 확률(%)
- Top-3 예측값 (API: `GET /admin-api/images/:id/predictions`)
- 없으면 "예측 결과 없음"

하단 액션 버튼 3개:
- `격리` (빨강), `승인` (초록), `목록` (회색) → `/images`

---

### STEP 7 — 학습 목록 (`/training`) — `wf_18_train_list.png` 참조

**테이블 컬럼**
학습 ID | 스냅샷 | 시작일시 | 완료일시 | 에포크 | 정확도 | TFLite 정확도 | 상태 | 액션

- 학습 ID: `TRN-YYYYMMDD-NNN` 형식으로 표시 (run_id 첫 8자 아님)
- 에포크: `현재/전체` 형식 (예: `18/30`)
- 정확도·TFLite: 없으면 `—`
- 상태: StatusBadge
- 우측 상단: `[새 학습 실행]` 버튼 → `/training/new`

---

### STEP 8 — 나머지 화면 (P1 우선순위)

각 화면 구현 전 반드시 해당 wf_*.png 파일을 열어 확인한 후 구현.

| 화면 | 와이어프레임 | 핵심 |
|---|---|---|
| 품질 판정 목록 `/quality` | `wf_09_qual_list.png` | 판정 대기 이미지 목록, 그리드 카드 |
| 격리 목록 `/isolation` | `wf_10_isol_list.png` | 필터+테이블+복원/삭제 액션 |
| 격리 상세 `/isolation/:id` | `wf_11_isol_detail.png` | 이미지+사유+복원 버튼 |
| 스냅샷 목록 `/snapshots` | `wf_15_snap_list.png` | 테이블+생성 버튼 |
| 스냅샷 상세 `/snapshots/:id` | `wf_17_snap_detail.png` | TRAIN/VAL/TEST 분포 |
| 평가 결과 목록 `/evaluations` | `wf_21_eval_result.png` | 테이블+상세 이동 |
| 혼동행렬 `/evaluations/:id/matrix` | `wf_22_eval_matrix.png` | 클래스×클래스 히트맵 |
| Bleed 분석 `/evaluations/:id/bleed` | `wf_23_eval_bleed.png` | 탐지 근거+제외 처리 |
| 릴리스 목록 `/releases` | `wf_27_rel_list.png` | 테이블+빌드 버튼 |
| 설정 `/config` | `wf_35_cfg_ops.png` | 품질 임계값 설정 폼 |
| 골든셋 목록 `/golden` | `wf_13_golden_list.png` | 버전 목록 |

---

## 공통 구현 규칙 (AGENTS.md A1~A10 준수)

1. `page_size` 하드코딩 금지 — 반드시 state로 관리 (기본값 20)
2. 필터 셀렉트 옵션은 한글 명칭만 — 코드/ID 절대 표시 금지
3. 각 화면 구현 완료 시 해당 wf_*.png와 시각적으로 대응하는지 확인
4. API 경로: `/admin-api/` 사용 (기존 api/ 클라이언트 재사용)
5. 미완성·스텁 화면을 "구현 완료"로 보고하지 않음
6. 완료 후 `docs/design/ui/screens.csv`의 구현상태 컬럼을 `구현`으로 업데이트

---

## 완료 보고 양식

```
## 완료 보고

구현 완료: N/37 화면
미구현: [화면ID 목록]
스텁 포함: [있으면 목록]

| 화면ID | 경로 | wf PNG 대조 | 비고 |
|---|---|---|---|
| LFM.DASH.01 | / | wf_02 ✅ | |
| ... | | | |
```
