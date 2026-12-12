# 어드민 화면 IA (Information Architecture)
> 버전: 1.0 | 작성일: 2026-12-13 | 준거: UI_DESIGN_GUIDE.md v1.0

## 메뉴 트리

```
[로그인]
  LFM.AUTH.LOGIN — 로그인

[대시보드]
  LFM.DASH.01 — 운영 요약 대시보드

[데이터 관리]
  ├── [음식 클래스]
  │     LFM.CLASS.LIST      — 클래스 목록
  │     LFM.CLASS.CREATE    — 클래스 등록
  │     LFM.CLASS.DETAIL    — 클래스 상세·수정
  ├── [이미지 수집]
  │     LFM.IMG.IMPORT      — 디렉터리 일괄 Import
  │     LFM.IMG.LIST        — 이미지 목록·검색
  │     LFM.IMG.DETAIL      — 이미지 상세
  └── [품질·격리]
        LFM.QUAL.LIST       — 품질 판정 목록
        LFM.ISOL.LIST       — 격리 이미지 목록
        LFM.ISOL.DETAIL     — 격리 상세·복원
        LFM.ISOL.BULK       — 격리 일괄 승인

[학습 파이프라인]
  ├── [데이터셋 스냅샷]
  │     LFM.SNAP.LIST       — 스냅샷 목록
  │     LFM.SNAP.CREATE     — 스냅샷 생성
  │     LFM.SNAP.DETAIL     — 스냅샷 상세
  ├── [학습 작업]
  │     LFM.TRAIN.LIST      — 학습 목록
  │     LFM.TRAIN.EXEC      — 학습 실행
  │     LFM.TRAIN.DETAIL    — 학습 상세·진행
  └── [자동 반복 학습]
        LFM.CYCLE.LIST      — 사이클 목록
        LFM.CYCLE.DETAIL    — 사이클 상세·제어

[모델 검증]
  ├── LFM.EVAL.RESULT       — 평가 결과 목록
  ├── LFM.EVAL.MATRIX       — 혼동행렬 시각화
  ├── LFM.EVAL.BLEED        — Bleed-Class 목록·처리
  └── LFM.GOLDEN.LIST       — 골든셋 버전 목록
       LFM.GOLDEN.CREATE    — 골든셋 생성·후보 관리

[릴리스 관리]
  LFM.REL.LIST              — 릴리스 목록
  LFM.REL.BUILD             — 릴리스 빌드
  LFM.REL.DETAIL            — 릴리스 상세·승인

[현장 피드백]
  LFM.FEED.LIST             — 피드백 목록
  LFM.FEED.VERIFY           — 맹검 검증
  LFM.FEED.IMPACT           — 영향 분석 보고서

[운영 설정]
  LFM.CFG.OPS               — 품질 기준 설정
  LFM.CFG.HISTORY           — 설정 변경 이력

[운영자 관리]
  LFM.OPS.LIST              — 운영자 목록
  LFM.OPS.CREATE            — 운영자 등록
  LFM.OPS.DETAIL            — 운영자 상세·수정
  LFM.ROLE.LIST             — 역할 목록·관리
```

## 역할별 메뉴 접근 권한

| 메뉴 영역 | 모델 운영자 | 데이터 큐레이터 | 현장 검증자 | 시스템 관리자 |
|---|---|---|---|---|
| 대시보드 | ✓ | ✓ | ✓ | ✓ |
| 음식 클래스 | 조회 | 등록·수정 | 조회 | ✓ |
| 이미지 수집 | 조회 | ✓ | — | ✓ |
| 품질·격리 | 조회 | ✓ | — | ✓ |
| 스냅샷 | ✓ | 조회 | — | ✓ |
| 학습 작업 | ✓ | — | — | ✓ |
| 모델 검증 | ✓ | 조회 | — | ✓ |
| 릴리스 관리 | ✓ | — | — | ✓ |
| 현장 피드백 | 조회 | — | ✓ | ✓ |
| 운영 설정 | — | — | — | ✓ |
| 운영자 관리 | — | — | — | ✓ |
