# Phase 2 Cycle 1 구현 완료 보고

담당: Codex | 날짜: 2026-12-13

## 구현 항목

파일 경로는 `server/lfm-server/` 기준이다.

| F-ID | 구현 파일 | 테스트 파일 | TC-ID | 상태 |
|---|---|---|---|---|
| F-INGEST-02 | `app/api/routes/images.py`, `app/pipeline/loading.py` | `tests/test_directory_import.py` | TC-INGEST-01/02 | ZIP·다중 파일 등록 구현, 로컬 저장소 테스트 통과 |
| F-TRAIN-01 | `app/api/routes/training.py`, `app/training/service.py` | `tests/test_training_request.py` | TC-TRAIN-01 | 요청 검증·큐 등록 구현, 실제 Worker 소비 미검증 |
| F-EVAL-01 | `app/evaluation/golden_runner.py`, `app/evaluation/golden_worker.py` | `tests/test_golden_quality.py`, `tests/test_golden_worker.py` | TC-EVAL-01/01b | 클래스별 지표·혼동행렬 저장 경로 구현 |
| F-EVAL-03 | `app/evaluation/bleed_detector.py`, `app/api/routes/release.py` | `tests/test_golden_worker.py` | TC-EVAL-03 | FP 기반 탐지·후보 저장·제외 승인 경로 구현, DB 실행 미검증 |
| F-EVAL-04 | `app/evaluation/tflite_validation.py`, `app/evaluation/golden_worker.py`, `db/migration/V006__tflite_evidence.sql` | `tests/test_golden_quality.py`, `tests/test_golden_worker.py` | TC-EVAL-04/04b | Float32 변환·동일 표본 비교·증빙 저장 경로 구현, 실제 변환 미검증 |
| F-REL-01 | `app/api/routes/release.py`, `app/release/service.py` | `tests/test_release_gate.py` | TC-REL-01/02 | 최신 설정 기반 Build Gate 구현, 실제 MySQL 미검증 |
| F-REL-02 | `app/api/routes/release.py`, `app/release/service.py` | `tests/test_release_gate.py` | TC-REL-02, 상세설계 §3.8 | 승인 클래스 제외 스냅샷·재학습 요청 구현, 실제 재학습 및 TFLite 출력 미검증 |
| F-CFG-01/02 | `app/api/routes/config.py`, `app/config/defaults.py`, `app/config/repository.py` | `tests/test_dynamic_config_api.py`, `tests/test_release_gate.py` | TC-CFG-01/02 | 조회·변경·이력 API와 차기 Build 재조회 구현 |

## 미검증 항목 및 차단 사유

- C1·C2는 클래스별 F1 및 F1 하락 경계 테스트로 확인했다. 설치된 TensorFlow 패키지에서 Keras/TFLite 런타임이 로드되지 않아 실제 모델과 Golden Set으로는 검증하지 못했다.
- C3·C4는 조회·판정 단위 경로를 검증했다. MySQL 연결, 재학습 Worker 및 평가용 모델이 없어 설정 발행부터 실제 재학습·변환된 모델 출력까지 이어지는 검증은 남아 있다.
- C8의 독립 검토 및 필수 결함 재확인이 완료되기 전까지 Gate 2는 미충족이다.
- `.git/index.lock` 생성 권한이 없어 F-ID 단위 커밋을 만들지 못했다.

## 테스트 실행 결과

- `server/lfm-server`에서 `python -m pytest -q` 실행. 전체 111개 / 통과 111개 / 실패 0개.
- `python -m db.scripts.validate_migration` 구조 검증 및 `git diff --check` 통과.
- `python -m app.evaluation.golden_worker --help` 실행 확인.

## 다음 사이클 제안

Gate 2 전 MySQL에 V001~V006을 적용하고 실제 학습 산출물과 순서가 고정된 JSON 라벨맵을 사용해 Golden Worker를 실행한다. 설정 변경 전후의 릴리스 판정과 제외 재학습 후 TFLite 출력 인덱스를 확인하고 독립 검토 결과를 반영한다.
