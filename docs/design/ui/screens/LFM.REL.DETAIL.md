# 화면 명세: LFM.REL.DETAIL — 릴리스 상세
> 버전: 1.1 | 작성일: 2026-12-13 | 수정일: 2026-12-13 | 준거: UI_DESIGN_GUIDE.md v4.0
> 개정: v1.1 — UI-09 결함 보완 (승인·활성화 이벤트 추가, 요소 명세·오류 상태 추가)

## 기본 정보

| 항목 | 내용 |
|---|---|
| 화면 ID | LFM.REL.DETAIL |
| 화면명 | 릴리스 상세 |
| 메뉴 경로 | 릴리스 관리 > 릴리스 목록 > 상세 |
| 목적 | 릴리스 모델의 품질 Gate 통과 여부, Bleed 제외 클래스, 적용 가능 범위를 조회하고 TFLite 파일을 다운로드한다 |
| 진입 조건 | 로그인 |
| 사용자 역할 | 모든 운영자 |
| 관련 요구사항 | F-REL-01, F-REL-04, P1, P2 |
| 관련 API | GET /api/v1/releases/{id}/applicability (구현), POST /admin-api/releases/{id}/approvals (구현), POST /admin-api/releases/{id}/activate (구현) |
| 접근 권한 | 조회: `release.list` / 승인: `release.approve` / 활성화: `release.activate` |

## 화면 와이어프레임

```
┌────────────────────────────────────────────────────────────────┐
│ [LFM 어드민]  릴리스 상세: REL-012 (v2.1)           [관리자명 ▼] │
├──────────┬─────────────────────────────────────────────────────┤
│ ...      │  ◀ 목록              [TFLite 다운로드]               │
│ 릴리스 ◀ │  ─────────────────────────────────────────────────  │
│          │  배포일: 2026-12-13   평가: EVL-032   스냅샷: SS-031 │
│          │                                                      │
│          │  [품질 Gate 결과]                                    │
│          │  C1 클래스별 정확도 ≥80%  : ✅ 22/24 통과            │
│          │  C2 TFLite 하락 ≤3%       : ✅ 1.5%p                │
│          │  Bleed-Class 제외          : ⚠ 2개 제외(포도,복숭아)│
│          │                                                      │
│          │  [포함 클래스 (22개)]                                │
│          │  사과, 바나나, 오렌지, ...                            │
│          │                                                      │
│          │  [제외 클래스]                                        │
│          │  포도 (Bleed, FP율 31%)   복숭아 (Bleed, FP율 22%)  │
│          │                                                      │
│          │  [적용 가능 범위]                                     │
│          │  GET /releases/{id}/applicability → [상세 보기]      │
└──────────┴─────────────────────────────────────────────────────┘
```

## 요소 명세

| 요소 ID | 유형 | 레이블 | 필수 | 권한 | 상태 |
|---|---|---|---|---|---|
| REL-GATE | 정보 패널 | Gate 결과 (C1·C2·Bleed) | Y | release.list | 항상 |
| REL-DL | 버튼 | TFLite 다운로드 | N | release.list | active/approved 상태일 때 |
| REL-APPROVE | 버튼 | 승인 | N | release.approve | candidate 상태일 때만 |
| REL-ACTIVATE | 버튼 | 활성화 | N | release.activate | approved 상태일 때만 |
| REL-SCOPE | 버튼 | 적용 가능 범위 조회 | N | release.list | 항상 |

## 이벤트 명세

| 이벤트 ID | 트리거 | API | 성공 |
|---|---|---|---|
| EV-01 | 화면 진입 | GET /api/v1/releases/{id}/applicability | 릴리스 정보 렌더링 |
| EV-02 | [TFLite 다운로드] | GET /api/v1/releases/{id}/download (미구현) | .tflite 파일 다운로드 |
| EV-03 | [적용 가능 범위] | GET /api/v1/releases/{id}/applicability | 적용 가능 범위 모달 |
| EV-04 | [승인] | POST /admin-api/releases/{id}/approvals | model_release.status = approved, 버튼 비활성 |
| EV-05 | [활성화] | POST /admin-api/releases/{id}/activate | model_release.status = active, 이전 active → deprecated (원자적) |

## 오류 상태 처리

| 상태 | 발생 조건 | UI 동작 |
|---|---|---|
| 조회 실패 | 500 | 오류 토스트 + 재시도 |
| 다운로드 실패 | 500 | 오류 토스트 |
| 승인 실패 | 500 | 오류 메시지, 상태 유지 |
| 활성화 실패 | 500 | 오류 메시지, 상태 유지 |
| 권한 없음 | 403 | 버튼 비활성화 |

## 수용 기준

| TC-ID | 시나리오 | 예상 결과 |
|---|---|---|
| TC-REL-DET-01 | 화면 진입 | Gate 결과·포함·제외 클래스 렌더링 |
| TC-REL-DET-02 | [TFLite 다운로드] | .tflite 파일 다운로드 |
| TC-REL-DET-03 | Bleed 제외 없는 릴리스 | "제외 클래스 없음" 표시 |
