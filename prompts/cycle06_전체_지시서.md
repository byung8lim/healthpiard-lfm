# Phase 3 Cycle 6 — 전체 구현 지시서 (Codex 대상)

> 발행: Claude (오케스트레이터) · 2026-12-15  
> 브랜치: `refactor/cycle-06`  
> AGENTS.md §4.3·§5.0 준수 필수

---

## 구현 범위 (우선순위 순)

| ID | 작업 | 목표 파일 |
|---|---|---|
| **A1** | ML 학습 워커 | `server/lfm-server/app/training/worker.py` |
| **A2** | GoldenManifestReader | `server/lfm-server/app/golden/manifest_reader.py` |
| **A3** | InferenceAdapter | `server/lfm-server/app/evaluation/inference_adapter.py` |
| **B1** | tensorflow-cpu requirements + Docker | `server/lfm-server/requirements.txt`, `docker/docker-compose.yml` |

A1 상세 지시: `prompts/cycle06_A1_학습워커_구현.md` 참조.

---

## A2 — GoldenManifestReader

### 입력 스키마
```
golden_set_item 테이블:
  item_id          CHAR(36)
  golden_set_id    CHAR(36)
  image_id         CHAR(36)
  expected_class   CHAR(36)   -- class_version_id
  created_at       DATETIME(6)

image_object 테이블:
  image_id         CHAR(36)
  object_key       VARCHAR(512)
  sha256           CHAR(64)
```

### 출력
```python
class GoldenManifestReader:
    def load(self, golden_set_id: str) -> list[GoldenItem]:
        """golden_set_id → List[GoldenItem(object_key, sha256, expected_class)]"""
```

### 하드코딩 금지
- 이미지 경로 prefix (storage adapter에서 로드)
- 최소 아이템 수 (dynamic_config에서 로드)

### 참조
- `server/lfm-server/app/golden/service.py` (현재 뼈대)
- `server/lfm-server/app/storage/adapter.py`

---

## A3 — InferenceAdapter

### 목적
Keras 모델과 TFLite 모델을 동일 인터페이스로 추론할 수 있게 추상화.

### 인터페이스
```python
class InferenceAdapter:
    def __init__(self, model_path: str, model_type: Literal['keras', 'tflite']): ...
    def predict(self, image_bytes: bytes) -> dict[str, float]:
        """class_version_id → confidence score 딕셔너리 반환"""
    def run_golden_evaluation(
        self,
        golden_items: list[GoldenItem],
        preprocess_contract
    ) -> EvaluationResult: ...
```

### 하드코딩 금지
- confidence threshold (dynamic_config에서 로드)
- 이미지 전처리 파라미터 (preprocess_contract에서 로드)

### 참조
- `reference/healthpiard-lfm.v3/server/lfm-server/app/inference_contract.py`
- `server/lfm-server/app/evaluation/preprocess_contract.py`
- `server/lfm-server/app/evaluation/tflite_validation.py` (기존 뼈대)

---

## B1 — tensorflow-cpu + Docker

1. `server/lfm-server/requirements.txt`에 추가:
   ```
   tensorflow-cpu>=2.18.0,<3.0
   ```
2. `docker/docker-compose.yml`에 `training-worker` 서비스 추가:
   ```yaml
   training-worker:
     build: ../server/lfm-server
     environment:
       DATABASE_URL: mysql+pymysql://root:${MYSQL_ROOT_PASSWORD:-local-root-password}@mysql:3306/lfm
     depends_on:
       mysql: { condition: service_healthy }
     command: ["python", "-m", "app.training.worker"]
   ```
3. `server/lfm-server/Dockerfile`에 TF 설치 확인 (기존 pip install -r requirements.txt 흐름 활용)

---

## 완료 보고 형식 (AGENTS.md §5.0.3 필수)

아래 표를 **직접 명령 실행 결과**로 채워서 보고:

```markdown
## Cycle 6 완료 보고

| 파일 | wc -l 실측 줄 수 | grep 스텁 수 | import 오류 |
|---|---|---|---|
| app/training/worker.py | ___ | 0 | 없음 |
| app/golden/manifest_reader.py | ___ | 0 | 없음 |
| app/evaluation/inference_adapter.py | ___ | 0 | 없음 |

테스트 결과:
| 테스트 파일 | 케이스 수 | 통과 |
|---|---|---|
| tests/unit/training/test_worker.py | ___ | ___/___  |
| tests/unit/golden/test_manifest_reader.py | ___ | ___/___ |
| tests/unit/evaluation/test_inference_adapter.py | ___ | ___/___ |

pytest 출력 (전체 첨부):
<여기에 붙여넣기>

하드코딩 검증:
grep -rn "0\.70\|epochs\s*=\s*[0-9]\|lr\s*=\s*0\." server/lfm-server/app/training/worker.py 결과: (없어야 함)
```

---

## 절대 금지 사항

1. `reference/` 디렉토리 수정 금지
2. 위 완료 보고 표 없이 "완료했습니다" 선언 금지
3. 추정 줄 수 기재 금지 — `wc -l` 실행값만 허용
4. 스텁(`TODO`, `pass`, `raise NotImplementedError`) 남기고 완료 선언 금지
