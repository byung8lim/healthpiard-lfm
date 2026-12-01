# 쟁점-P4-01 보조 분석 — 설계 일관성 검증

> 작성자: Claude · 2026-12-02 · 성격: 쟁점-P4-01 토의 중 Codex가 보고한 "치명적 발견 2건"의 성격을 판정하기 위한 보조 분석

## 1. 배경

Phase 4 설계 사이클 쟁점-P4-01(검증 범위) 토의 중 Codex가 Phase 3 코드베이스를 검사하여 두 가지를 발견했다.

- 발견 1: **TFLite 변환 코드가 Phase 3에 아예 없음** (`pyproject.toml`에 TensorFlow·TFLite 의존성 없음, 변환기 코드 부재)
- 발견 2: **Golden 세트 이미지의 실제 파일 바이트를 평가 작업에 공급하는 실행 경로가 없음** (`golden/service.py`는 ID·해시만 저장)

사용자가 추가 질문: "이 두 발견이 아키텍처 설계의 일관성이 깨지는 문제인지 검토하라."

## 2. 검증 방법

Phase 1 기능 목표 문서와 Phase 2 아키텍처 문서를 직접 열람하여 두 요소(TFLite 변환, Golden 이미지 바이트 로딩)의 **설계 자리**가 명시되어 있는지 확인하였다.

## 3. 확인된 Phase 2 설계 조항

### 3.1 TFLite 변환은 Phase 2에 명시 설계됨

| 위치 | 발췌 |
|---|---|
| §2.6 Release | "release-builder는 **승인된 모델을 Float32 TFLite로 변환**하고 라벨맵·Golden 버전·전처리 계약 해시·평가 요약·파일 해시를 패키징한다." |
| §2.6 Outputs | "**Float32 TFLite 파일** 및 `model_release`, `release_meta`에 … 저장" |
| §2.6 Storage | "`objects/releases/{release_id}/model.tflite`" |
| §4.7 TFLite 변환 검증 | "기존 Keras→TFLite Float32 변환을 유지한다. 변환 전후 동일 Golden bytes·동일 계약 전처리 결과를 넣어 Keras와 TFLite 서버 런타임 예측을 비교하고, 점수 오차·Top-1 agreement·클래스별 결과를 기록한다." |
| §5 RTM P1 매핑 | Evaluation Engine 모듈에 "**Float32 Keras↔TFLite 검증**" 포함 |

### 3.2 Golden 이미지 바이트 로딩도 Phase 2에 명시 설계됨

| 위치 | 발췌 |
|---|---|
| §4.1 Golden Set 평가 러너 | "모듈 경계는 **`GoldenManifestReader`가 바이트·라벨을 읽고**, `PreprocessContractRunner`가 계약을 실행하며, **`InferenceAdapter`가 서버 Keras/TFLite 추론 인터페이스를 통일**하고, `MetricAggregator`가 지표를 만들고, `EvaluationPersister`가 원장 및 행렬을 저장하는 형태로 둔다." |

### 3.3 Phase 3 Cycle 분할에도 자리가 할당됨 (Phase 2 취합본 04)

| Cycle | 담당 범위 (취합본 표 발췌) |
|---|---|
| Cycle 2 | Evaluation Engine 7 서브모듈 (Golden 러너, 혼동 행렬 영속, Bleed 수식 A, 계약 적합성, 디바이스 재현, 분기 리포트 생성기) → GoldenManifestReader·InferenceAdapter가 이 안에 들어감 |
| Cycle 4 | Release Builder + feeder 테스트 모드 + field_feedback 폐곡선 → 실제 Keras→TFLite 변환 코드가 이 안에 들어감 |

## 4. 판정

### 4.1 정의

- **설계 일관성 결함**: Phase 1 기능 목표 또는 Phase 2 아키텍처 문서에 명시된 요구·엔티티·모듈 경계·데이터 흐름이 서로 어긋나거나, 실제 코드의 구조가 아키텍처 전제와 모순될 때 (AGENTS.md §5.1).
- **실행 누락**: 설계된 자리의 코드가 단순 미작성·부분 구현인 경우.

### 4.2 결론

Phase 2 §2.6, §4.1, §4.7, §5 RTM은 **TFLite 변환**과 **Golden 바이트 로딩** 두 조각의 자리·책임·입출력·연관 모듈을 **서로 어긋남 없이 일관되게** 명시하였다. 따라서 **설계 일관성 결함이 아니다**.

반면 Phase 3 실행 결과(Cycle 1~5)는 설계된 자리의 코드를 **단순 미작성**으로 남겨두었다. 따라서 **"실행 누락"으로 판정**한다.

### 4.3 사용자 승인 결과

- **일자**: 2026-12-02
- **판정**: ☑ **(가) 실행 누락으로 판정**
- **결과**: AGENTS.md §5.1 긴급 절차는 발동하지 않는다. Phase 3 보완 사이클(Cycle 6)을 열어 미완분을 메우고, Phase 4 설계 사이클은 Cycle 6 완료 이후 재개한다.

## 5. 후속 영향

1. **쟁점-P4-01 토의 보류** — Cycle 6 산출이 반영된 뒤 선택지 A~E를 다시 평가한다.
2. **Phase 3 보완 사이클 Cycle 6 신설**:
   - 미구현 세 조각: GoldenManifestReader (바이트·라벨 읽기), InferenceAdapter (서버 Keras/TFLite 추론 통일), Keras→TFLite Float32 변환 (release-builder)
   - 참고 기준선: `reference/healthpiard-lfm.v3/server/lfm-server/app/trainer/export.py:22-38,43-72` (Phase 2 §4.7에 명시된 v3 변환 기준선)
   - 담당 역할·사이클 담당은 홀수/짝수 규칙으로는 결정 어려움: Cycle 6은 "보완 전용"이므로 별도 할당이 필요 ([쟁점-C6-01] 담당 지정)
3. **`docs/agents/log.md` 기록**: Cycle 6 신설 사유·발견 경위·미완분 목록을 기록한다.
4. **진행현황.md 갱신**: 쟁점-P4-01 보류, Cycle 6 다음 할 일 추가.
