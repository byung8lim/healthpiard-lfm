# Phase 3 Cycle 4 변경 요약 (Codex)

> 브랜치: `refactor/cycle-04`  
> 범위: 품질 분류기·Golden isolated bootstrap·feeder 및 지원 기능  
> 확인일: 2026-11-29

## 1. 섹션별 완성 상태

| 섹션 | 상태 | 변경 |
|---|---|---|
| A. V004 migration | 완료 | `dataset_snapshot.development_exposure_status` 및 `training_run` impact report FK 추가. V001~V003 미수정. |
| B. Cycle 1 defaults | 완료 | class accuracy/image count와 release min class count 등록. |
| C. Golden isolated bootstrap | 구현 완료, DB 통합 검증 미실시 | PASS 이미지 holdout을 seeded snapshot으로 저장하고 frozen TEST split에서만 Golden version 발행. 노출 상태/승인자 확인, API 201 및 비-isolated 422. |
| D. Quality metrics | 완료 | blur Laplacian variance, brightness, noise 근사치와 정책 기반 accepted/review/isolate 판정. `image_quality` 적재 경로 추가. |
| E. feeder | 스캐폴드 완료 | UUID 설치 토큰, ETag/hourly applicability cache, 이미지 업로드, 두 탭 기본 UI. Flutter 빌드 미실시. |
| F. feedback loop | 기본 경로 구현 | 검증·승인 이벤트 조회 및 image object/class assignment 후보 생성 API 추가. |
| G. config keys | 완료 | pipeline quality 세 키 등록 및 bootstrap 반영. |
| H. 테스트 | 완료 | Python 테스트 90개 통과. migration validator를 V004까지 확장. |

## 2. 신규 파일 및 규모

- 신규 파일 17개: 변경 요약 포함. 구현 코드/테스트/migration/feeder 파일은 16개.
- feeder는 11개 파일, `lib/` 99줄, 문서·설정·테스트 포함 총 138줄.
- `pyproject.toml`에 numpy 의존성 추가.

## 3. 검증 결과

- `python -m pytest -q`: **90 passed**, Starlette/httpx deprecation warning 1건.
- `python db/scripts/validate_migration.py`: **V001~V004 structure OK**.
- Flutter widget/build test: Flutter SDK 부재로 실행하지 않음.
- MySQL 실제 migration 및 DB 통합 테스트: 미실시.

## 4. 쟁점 반영

- 쟁점-02: feeder는 OS 식별자 대신 로컬 UUID v4를 사용하도록 구성. feedback 재학습 후보 API 추가.
- 쟁점-05: `/applicability` ETag 및 1시간 캐시 소비 경로 추가.
- 쟁점-06: snapshot 노출 상태 필드와 isolated-only bootstrap 구현.

## 5. 후속 이관

- Cycle 5: Admin UI, OAuth/세션 인증 및 feeder의 인증 연동.
- 운영 연동 전 실제 ingest endpoint의 body schema와 feeder 업로드 규약을 맞춰야 함.
- `prepare_isolated_split`에서 이미지 PASS 판정은 `image_quality.decision='accepted'`로 연결되어 있음. 별도 PASS enum/품질 임계값 연동은 운영 정책과 대조 필요.
- Feedback loop의 storage `get/put` 경계, MIME/확장자 보존 및 저장 실패 보상 처리는 통합 검증 대상.
- C1/C2, C4~C7의 실제 모델/Goden/TFLite/Admin UI 검증은 이번 범위에서 완료되지 않음.

## 6. C1~C9 자체 평가

| 기준 | 상태 | 근거 |
|---|---|---|
| C1 | 미충족 | 실제 TFLite 모델 Golden 평가 없음. |
| C2 | 미충족 | FP32/TFLite 정밀도 비교 없음. |
| C3 | 부분 | config bootstrap은 가능하나 운영 변경 적용 통합 검증 없음. |
| C4 | 미충족 | bleed detector/release 제외 범위 아님. |
| C5 | 부분 | 격리 후보 및 feedback storage 기반 추가, 회귀셋 end-to-end 검증 없음. |
| C6 | 미충족 | Admin UI는 Cycle 5. |
| C7 | 부분 | 기능 경로/migration 구조 검사 통과, 전체 Phase 2 일치 감사 미실시. |
| C8 | 부분 | Python 테스트와 migration 검사 통과. Flutter/MySQL 통합 미실시. |
| C9 | 대기 | 사용자 최종 승인 대상. |

## 7. 커밋

요청에 따라 커밋 및 push는 수행하지 않았다.
