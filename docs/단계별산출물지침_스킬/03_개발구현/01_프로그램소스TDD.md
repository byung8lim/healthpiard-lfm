# 프로그램 소스 및 TDD 가이드

> 해결: P1, P2, P3, P4, P5, P6, P7, P8

## 1. lfm-server 디렉토리 구조

```
lfm-server/
├── app/
│   ├── main.py                  # FastAPI 앱 진입점
│   ├── core/
│   │   ├── config.py            # 환경변수 설정
│   │   └── database.py          # DB 연결 관리
│   ├── api/
│   │   ├── v1/
│   │   │   ├── classes.py       # 클래스 CRUD (P3)
│   │   │   ├── config.py        # Dynamic Config (P2)
│   │   │   ├── pipeline.py      # 학습 실행 (P8)
│   │   │   ├── evaluation.py    # 평가 결과 (P3)
│   │   │   ├── interference.py  # 간섭 행렬 (P7)
│   │   │   └── release.py       # 릴리스 판정 (P4)
│   ├── services/
│   │   ├── pipeline_service.py
│   │   ├── config_service.py
│   │   ├── evaluation_service.py
│   │   └── release_service.py
│   └── models/
│       └── db_models.py         # SQLAlchemy ORM 모델
├── tests/
│   ├── unit/
│   │   ├── test_pipeline_service.py
│   │   ├── test_config_service.py
│   │   └── test_release_service.py
│   └── integration/
│       ├── test_its_01.py       # E2E 파이프라인
│       └── test_its_04.py       # Dynamic Config
└── Dockerfile
```

## 2. training-worker 디렉토리 구조

```
training-worker/
├── worker/
│   ├── main.py                  # 작업 폴링 루프
│   ├── trainer.py               # ModelTrainer (P1, P3, P5)
│   ├── quantizer.py             # TFLiteQuantizer (P1)
│   ├── confident_learning.py    # ConfidentLearning (P5, P6)
│   ├── bleed_detector.py        # BleedClassDetector (P4)
│   └── evaluation_engine.py     # EvaluationEngine (P3, P7)
├── tests/
│   ├── test_quantizer.py        # TC-TW-01
│   ├── test_bleed_detector.py   # TC-TW-02
│   └── test_confident_learning.py  # TC-TW-03
└── Dockerfile
```

## 3. admin-web 디렉토리 구조

```
admin-web/
├── src/
│   ├── pages/
│   │   ├── Login.tsx            # SCR-01
│   │   ├── Dashboard.tsx        # SCR-02
│   │   ├── Classes/
│   │   │   ├── ClassList.tsx    # SCR-03
│   │   │   └── ClassDetail.tsx  # SCR-04
│   │   ├── Training/
│   │   │   ├── TrainingRun.tsx      # SCR-08
│   │   │   └── TrainingHistory.tsx  # SCR-09
│   │   ├── Evaluation/
│   │   │   ├── InterferenceMatrix.tsx  # SCR-12 (P7)
│   │   │   └── InterferenceImages.tsx  # SCR-13 (P7)
│   │   ├── Release/
│   │   │   ├── ReleaseCandidates.tsx   # SCR-15 (P4)
│   │   │   └── ReleaseApprove.tsx      # SCR-16
│   │   └── Config/
│   │       └── DynamicConfig.tsx       # SCR-18 (P2)
│   ├── components/
│   │   ├── HeatmapTable.tsx     # 간섭 행렬 Heatmap (P7)
│   │   └── InlineEditor.tsx     # Dynamic Config 인라인 편집 (P2)
│   └── api/
│       └── client.ts            # Axios 인스턴스
└── Dockerfile
```

## 4. 코딩 규칙

| 규칙 | 내용 |
|---|---|
| Python 타입 힌트 | 모든 함수 파라미터·반환값에 타입 힌트 필수 |
| Pydantic 검증 | API 요청/응답은 Pydantic 모델로 검증 |
| 에러 처리 | FastAPI HTTPException 사용, 에러 코드 표준화 |
| 테스트 커버리지 | 서비스 계층 커버리지 ≥ 80% |
| SQL Injection 방지 | SQLAlchemy ORM 또는 parameterized query만 사용 |
| 비밀값 관리 | .env 파일, 소스코드에 하드코딩 금지 |

## 5. TDD 사이클

```
RED: 실패하는 테스트 먼저 작성
  ↓
GREEN: 테스트 통과하는 최소 구현
  ↓
REFACTOR: 중복 제거, 코드 정리
  ↓
(반복)
```

- 각 TC-LS-*, TC-TW-* 에 대해 테스트 먼저 작성 후 구현
- 통합테스트(ITS-*)는 E2E 흐름 구현 완료 후 실행
