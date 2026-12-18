# ERD 및 스키마 정의서

> 해결: P2, P3, P4, P6, P8

- 문서 버전: v1.0
- 기준일: 2026-12-17
- 기준 문서: `docs/산출물/phase2/01_아키텍처_정의서.md` §9 (핵심 데이터 스키마)

---

## 1. 논리 ERD

```mermaid
erDiagram
    CLASSES {
        uuid id PK
        varchar name
        varchar status
        int class_version
        timestamp created_at
    }
    IMAGES {
        uuid id PK
        uuid class_id FK
        varchar file_path
        varchar content_hash
        varchar isolation_status
        float noise_score
        varchar source
        timestamp created_at
    }
    IMAGE_LABEL_HISTORY {
        uuid id PK
        uuid image_id FK
        varchar before_label
        varchar after_label
        varchar reason
        varchar actor
        timestamp changed_at
    }
    ISOLATION_RECORDS {
        uuid id PK
        uuid image_id FK
        varchar reason
        varchar isolated_path
        bool approved
        varchar approver
        bool is_regression
        timestamp isolated_at
    }
    DATASET_SNAPSHOTS {
        uuid id PK
        varchar manifest_hash
        jsonb class_image_map
        int train_count
        int val_count
        int golden_count
        varchar config_version
        timestamp created_at
    }
    GOLDEN_SET_VERSIONS {
        uuid id PK
        varchar version
        jsonb image_ids
        bool approved
        varchar approver
        timestamp created_at
    }
    TRAINING_RUNS {
        uuid id PK
        uuid snapshot_id FK
        varchar status
        int attempt_count
        varchar config_version
        jsonb config_snapshot
        varchar stop_reason
        timestamp started_at
        timestamp completed_at
    }
    MODEL_ARTIFACTS {
        uuid id PK
        uuid training_run_id FK
        varchar format
        varchar file_path
        varchar content_hash
        varchar environment
        timestamp created_at
    }
    EVALUATION_RUNS {
        uuid id PK
        uuid model_artifact_id FK
        uuid golden_set_version_id FK
        float overall_accuracy
        float ptq_drop
        bool gate_passed
        varchar preprocess_contract
        timestamp created_at
    }
    CONFUSION_ENTRIES {
        uuid id PK
        uuid evaluation_run_id FK
        uuid actual_class_id FK
        uuid predicted_class_id FK
        int count
    }
    BLEED_CANDIDATES {
        uuid id PK
        uuid evaluation_run_id FK
        uuid class_id FK
        float bleed_score
        int affected_count
        jsonb affected_classes
        bool approved
        varchar approver
        varchar decision
        timestamp decided_at
    }
    RELEASE_META {
        uuid id PK
        uuid evaluation_run_id FK
        varchar version
        jsonb included_classes
        jsonb excluded_classes
        varchar status
        varchar approver
        timestamp approved_at
        timestamp activated_at
    }
    CONFIG_VERSIONS {
        uuid id PK
        varchar key
        text value
        varchar type
        text description
        text default_value
        bool effective
        timestamp updated_at
    }
    PIPELINE_RUNS {
        uuid id PK
        uuid snapshot_id FK
        varchar stage
        varchar status
        int attempt_count
        varchar config_version
        varchar stop_reason
        timestamp started_at
        timestamp completed_at
    }

    CLASSES ||--o{ IMAGES : "contains"
    IMAGES ||--o{ IMAGE_LABEL_HISTORY : "has_history"
    IMAGES ||--o{ ISOLATION_RECORDS : "isolated_in"
    DATASET_SNAPSHOTS ||--o{ TRAINING_RUNS : "used_in"
    TRAINING_RUNS ||--o{ MODEL_ARTIFACTS : "produces"
    MODEL_ARTIFACTS ||--o{ EVALUATION_RUNS : "evaluated_by"
    GOLDEN_SET_VERSIONS ||--o{ EVALUATION_RUNS : "used_in"
    EVALUATION_RUNS ||--o{ CONFUSION_ENTRIES : "generates"
    EVALUATION_RUNS ||--o{ BLEED_CANDIDATES : "detects"
    EVALUATION_RUNS ||--o| RELEASE_META : "produces"
    DATASET_SNAPSHOTS ||--o{ PIPELINE_RUNS : "triggered_by"
```

---

## 2. 물리 테이블 스키마 (PostgreSQL 15+)

### classes

```sql
CREATE TABLE classes (
    id            UUID        PRIMARY KEY DEFAULT gen_random_uuid(),
    name          VARCHAR(100) NOT NULL UNIQUE,
    status        VARCHAR(20)  NOT NULL DEFAULT 'active'
                  CHECK (status IN ('active', 'inactive', 'isolated')),
    class_version INT          NOT NULL DEFAULT 1,
    created_at    TIMESTAMPTZ  NOT NULL DEFAULT NOW()
);
```

| 컬럼 | 타입 | 설명 |
|---|---|---|
| id | UUID | 클래스 고유 식별자 |
| name | VARCHAR(100) | 클래스명 (유일) |
| status | VARCHAR(20) | 클래스 상태: active / inactive / isolated |
| class_version | INT | 클래스 버전 (라벨 맵 변경 시 증가) |
| created_at | TIMESTAMPTZ | 등록 일시 |

---

### images

```sql
CREATE TABLE images (
    id               UUID         PRIMARY KEY DEFAULT gen_random_uuid(),
    class_id         UUID         NOT NULL REFERENCES classes(id),
    file_path        VARCHAR(500) NOT NULL,
    content_hash     VARCHAR(64)  NOT NULL,
    isolation_status VARCHAR(20)  NOT NULL DEFAULT 'active'
                     CHECK (isolation_status IN ('active', 'isolated', 'review')),
    noise_score      FLOAT,
    source           VARCHAR(50)  NOT NULL DEFAULT 'upload'
                     CHECK (source IN ('upload', 'feeder', 'batch')),
    created_at       TIMESTAMPTZ  NOT NULL DEFAULT NOW()
);
```

| 컬럼 | 타입 | 설명 |
|---|---|---|
| id | UUID | 이미지 고유 식별자 |
| class_id | UUID FK | 소속 클래스 |
| file_path | VARCHAR(500) | 파일 저장 경로 (원본 보존) |
| content_hash | VARCHAR(64) | SHA-256 해시 (중복 탐지) |
| isolation_status | VARCHAR(20) | 상태: active / isolated / review |
| noise_score | FLOAT | Cleanlab 기반 노이즈 점수 (NULL = 미측정) |
| source | VARCHAR(50) | 이미지 출처: upload / feeder / batch |
| created_at | TIMESTAMPTZ | 접수 일시 |

---

### image_label_history

```sql
CREATE TABLE image_label_history (
    id          UUID         PRIMARY KEY DEFAULT gen_random_uuid(),
    image_id    UUID         NOT NULL REFERENCES images(id),
    before_label VARCHAR(100),
    after_label  VARCHAR(100) NOT NULL,
    reason       VARCHAR(200),
    actor        VARCHAR(100) NOT NULL,
    changed_at   TIMESTAMPTZ  NOT NULL DEFAULT NOW()
);
```

| 컬럼 | 타입 | 설명 |
|---|---|---|
| id | UUID | 이력 고유 식별자 |
| image_id | UUID FK | 대상 이미지 |
| before_label | VARCHAR(100) | 변경 전 클래스명 (NULL = 최초 등록) |
| after_label | VARCHAR(100) | 변경 후 클래스명 |
| reason | VARCHAR(200) | 변경 사유 |
| actor | VARCHAR(100) | 변경 수행자 |
| changed_at | TIMESTAMPTZ | 변경 일시 |

---

### isolation_records

```sql
CREATE TABLE isolation_records (
    id            UUID         PRIMARY KEY DEFAULT gen_random_uuid(),
    image_id      UUID         NOT NULL REFERENCES images(id),
    reason        VARCHAR(200) NOT NULL,
    isolated_path VARCHAR(500),
    approved      BOOLEAN      NOT NULL DEFAULT FALSE,
    approver      VARCHAR(100),
    is_regression BOOLEAN      NOT NULL DEFAULT FALSE,
    isolated_at   TIMESTAMPTZ  NOT NULL DEFAULT NOW()
);
```

| 컬럼 | 타입 | 설명 |
|---|---|---|
| id | UUID | 격리 이력 식별자 |
| image_id | UUID FK | 격리 대상 이미지 (원본 연결 유지) |
| reason | VARCHAR(200) | 격리 사유 (noise / bleed / manual) |
| isolated_path | VARCHAR(500) | 격리 사본 경로 (/data/isolated/) |
| approved | BOOLEAN | 격리 승인 여부 |
| approver | VARCHAR(100) | 승인자 |
| is_regression | BOOLEAN | 회귀 테스트 재활용 여부 |
| isolated_at | TIMESTAMPTZ | 격리 일시 |

---

### dataset_snapshots

```sql
CREATE TABLE dataset_snapshots (
    id              UUID    PRIMARY KEY DEFAULT gen_random_uuid(),
    manifest_hash   VARCHAR(64)  NOT NULL UNIQUE,
    class_image_map JSONB        NOT NULL,
    train_count     INT          NOT NULL DEFAULT 0,
    val_count       INT          NOT NULL DEFAULT 0,
    golden_count    INT          NOT NULL DEFAULT 0,
    config_version  VARCHAR(50),
    created_at      TIMESTAMPTZ  NOT NULL DEFAULT NOW()
);
```

| 컬럼 | 타입 | 설명 |
|---|---|---|
| id | UUID | 스냅샷 식별자 |
| manifest_hash | VARCHAR(64) | 불변 목록 SHA-256 해시 |
| class_image_map | JSONB | {class_id: [image_id, ...]} 불변 목록 |
| train_count | INT | 학습 이미지 수 |
| val_count | INT | 검증 이미지 수 |
| golden_count | INT | Golden Set 이미지 수 |
| config_version | VARCHAR(50) | 스냅샷 생성 시 적용 Config 버전 |
| created_at | TIMESTAMPTZ | 발행 일시 |

---

### golden_set_versions

```sql
CREATE TABLE golden_set_versions (
    id          UUID         PRIMARY KEY DEFAULT gen_random_uuid(),
    version     VARCHAR(50)  NOT NULL UNIQUE,
    image_ids   JSONB        NOT NULL,
    approved    BOOLEAN      NOT NULL DEFAULT FALSE,
    approver    VARCHAR(100),
    created_at  TIMESTAMPTZ  NOT NULL DEFAULT NOW()
);
```

| 컬럼 | 타입 | 설명 |
|---|---|---|
| id | UUID | Golden Set 버전 식별자 |
| version | VARCHAR(50) | 버전명 (예: v1, v2) |
| image_ids | JSONB | 포함 이미지 ID 목록 (불변) |
| approved | BOOLEAN | 승인 여부 |
| approver | VARCHAR(100) | 승인자 |
| created_at | TIMESTAMPTZ | 발행 일시 |

---

### training_runs

```sql
CREATE TABLE training_runs (
    id              UUID         PRIMARY KEY DEFAULT gen_random_uuid(),
    snapshot_id     UUID         NOT NULL REFERENCES dataset_snapshots(id),
    status          VARCHAR(20)  NOT NULL DEFAULT 'pending'
                    CHECK (status IN ('pending','running','completed','failed','cancelled')),
    attempt_count   INT          NOT NULL DEFAULT 0,
    config_version  VARCHAR(50),
    config_snapshot JSONB,
    stop_reason     VARCHAR(200),
    started_at      TIMESTAMPTZ,
    completed_at    TIMESTAMPTZ,
    created_at      TIMESTAMPTZ  NOT NULL DEFAULT NOW()
);
```

| 컬럼 | 타입 | 설명 |
|---|---|---|
| id | UUID | 학습 실행 식별자 |
| snapshot_id | UUID FK | 사용 스냅샷 |
| status | VARCHAR(20) | 상태: pending / running / completed / failed / cancelled |
| attempt_count | INT | 반복 정화 시도 횟수 |
| config_version | VARCHAR(50) | 적용 Config 버전 |
| config_snapshot | JSONB | 실행 시 Config 값 스냅샷 |
| stop_reason | VARCHAR(200) | 종료 사유 |
| started_at | TIMESTAMPTZ | 시작 일시 |
| completed_at | TIMESTAMPTZ | 완료 일시 |

---

### model_artifacts

```sql
CREATE TABLE model_artifacts (
    id              UUID         PRIMARY KEY DEFAULT gen_random_uuid(),
    training_run_id UUID         NOT NULL REFERENCES training_runs(id),
    format          VARCHAR(20)  NOT NULL CHECK (format IN ('keras','tflite')),
    file_path       VARCHAR(500) NOT NULL,
    content_hash    VARCHAR(64)  NOT NULL,
    environment     VARCHAR(100),
    created_at      TIMESTAMPTZ  NOT NULL DEFAULT NOW()
);
```

| 컬럼 | 타입 | 설명 |
|---|---|---|
| id | UUID | 아티팩트 식별자 |
| training_run_id | UUID FK | 생성 학습 실행 |
| format | VARCHAR(20) | 모델 포맷: keras / tflite |
| file_path | VARCHAR(500) | 아티팩트 파일 경로 |
| content_hash | VARCHAR(64) | SHA-256 해시 (무결성 검증용) |
| environment | VARCHAR(100) | 학습 환경 (TF 버전, GPU 등) |
| created_at | TIMESTAMPTZ | 생성 일시 |

---

### evaluation_runs

```sql
CREATE TABLE evaluation_runs (
    id                    UUID         PRIMARY KEY DEFAULT gen_random_uuid(),
    model_artifact_id     UUID         NOT NULL REFERENCES model_artifacts(id),
    golden_set_version_id UUID         NOT NULL REFERENCES golden_set_versions(id),
    overall_accuracy      FLOAT,
    ptq_drop              FLOAT,
    gate_passed           BOOLEAN      NOT NULL DEFAULT FALSE,
    preprocess_contract   VARCHAR(100),
    created_at            TIMESTAMPTZ  NOT NULL DEFAULT NOW()
);
```

| 컬럼 | 타입 | 설명 |
|---|---|---|
| id | UUID | 평가 실행 식별자 |
| model_artifact_id | UUID FK | 평가 대상 모델 아티팩트 |
| golden_set_version_id | UUID FK | 사용 Golden Set 버전 |
| overall_accuracy | FLOAT | 전체 정확도 |
| ptq_drop | FLOAT | FP32 대비 TFLite 정확도 하락폭 |
| gate_passed | BOOLEAN | 품질 Gate 통과 여부 |
| preprocess_contract | VARCHAR(100) | 전처리 계약 버전 (학습·추론 일치 확인용) |
| created_at | TIMESTAMPTZ | 평가 실행 일시 |

---

### confusion_entries

```sql
CREATE TABLE confusion_entries (
    id                 UUID  PRIMARY KEY DEFAULT gen_random_uuid(),
    evaluation_run_id  UUID  NOT NULL REFERENCES evaluation_runs(id),
    actual_class_id    UUID  NOT NULL REFERENCES classes(id),
    predicted_class_id UUID  NOT NULL REFERENCES classes(id),
    count              INT   NOT NULL DEFAULT 0
);
```

| 컬럼 | 타입 | 설명 |
|---|---|---|
| id | UUID | Confusion 항목 식별자 |
| evaluation_run_id | UUID FK | 소속 평가 실행 |
| actual_class_id | UUID FK | 실제 클래스 |
| predicted_class_id | UUID FK | 예측 클래스 |
| count | INT | 해당 조합 발생 횟수 |

---

### bleed_candidates

```sql
CREATE TABLE bleed_candidates (
    id                 UUID         PRIMARY KEY DEFAULT gen_random_uuid(),
    evaluation_run_id  UUID         NOT NULL REFERENCES evaluation_runs(id),
    class_id           UUID         NOT NULL REFERENCES classes(id),
    bleed_score        FLOAT        NOT NULL,
    affected_count     INT          NOT NULL DEFAULT 0,
    affected_classes   JSONB        NOT NULL DEFAULT '[]',
    approved           BOOLEAN      NOT NULL DEFAULT FALSE,
    approver           VARCHAR(100),
    decision           VARCHAR(20)  CHECK (decision IN ('exclude','keep','defer')),
    decided_at         TIMESTAMPTZ
);
```

| 컬럼 | 타입 | 설명 |
|---|---|---|
| id | UUID | Bleed 후보 식별자 |
| evaluation_run_id | UUID FK | 소속 평가 실행 |
| class_id | UUID FK | Bleed 판정 클래스 |
| bleed_score | FLOAT | FP 비율 기반 Bleed 점수 |
| affected_count | INT | 영향받는 타 클래스 수 |
| affected_classes | JSONB | 영향받는 클래스 ID 목록 |
| approved | BOOLEAN | 운영자 승인 여부 |
| approver | VARCHAR(100) | 승인자 |
| decision | VARCHAR(20) | 결정: exclude / keep / defer |
| decided_at | TIMESTAMPTZ | 결정 일시 |

---

### release_meta

```sql
CREATE TABLE release_meta (
    id                UUID         PRIMARY KEY DEFAULT gen_random_uuid(),
    evaluation_run_id UUID         NOT NULL REFERENCES evaluation_runs(id),
    version           VARCHAR(50)  NOT NULL UNIQUE,
    included_classes  JSONB        NOT NULL DEFAULT '[]',
    excluded_classes  JSONB        NOT NULL DEFAULT '[]',
    status            VARCHAR(20)  NOT NULL DEFAULT 'draft'
                      CHECK (status IN ('draft','approved','activated','rolled_back')),
    approver          VARCHAR(100),
    approved_at       TIMESTAMPTZ,
    activated_at      TIMESTAMPTZ,
    created_at        TIMESTAMPTZ  NOT NULL DEFAULT NOW()
);
```

| 컬럼 | 타입 | 설명 |
|---|---|---|
| id | UUID | 릴리스 메타 식별자 |
| evaluation_run_id | UUID FK | 기반 평가 실행 |
| version | VARCHAR(50) | 릴리스 버전명 (유일) |
| included_classes | JSONB | 포함 클래스 ID 목록 |
| excluded_classes | JSONB | 제외 클래스 ID 목록 (Bleed 등) |
| status | VARCHAR(20) | 상태: draft / approved / activated / rolled_back |
| approver | VARCHAR(100) | 승인자 |
| approved_at | TIMESTAMPTZ | 승인 일시 |
| activated_at | TIMESTAMPTZ | 활성화 일시 |

---

### config_versions

```sql
CREATE TABLE config_versions (
    id            UUID         PRIMARY KEY DEFAULT gen_random_uuid(),
    key           VARCHAR(100) NOT NULL,
    value         TEXT         NOT NULL,
    type          VARCHAR(20)  NOT NULL CHECK (type IN ('float','int','string','bool')),
    description   TEXT,
    default_value TEXT         NOT NULL,
    effective     BOOLEAN      NOT NULL DEFAULT TRUE,
    updated_at    TIMESTAMPTZ  NOT NULL DEFAULT NOW()
);

-- 초기 Config 데이터
INSERT INTO config_versions (key, value, type, description, default_value) VALUES
  ('accuracy_threshold',       '0.80', 'float', '클래스별 최소 정확도 (P1, P2)',       '0.80'),
  ('ptq_drop_threshold',       '0.03', 'float', 'TFLite 최대 허용 정확도 하락폭 (P1)', '0.03'),
  ('min_release_classes',      '2',    'int',   '릴리스 최소 클래스 수 (P2)',           '2'),
  ('min_images_per_class',     '30',   'int',   '클래스별 최소 학습 이미지 수 (P2)',    '30'),
  ('bleed_threshold',          '0.03', 'float', 'Bleed-Class 판정 임계값 (P4)',         '0.03'),
  ('bleed_min_affected_classes','2',   'int',   'Bleed 최소 영향 클래스 수 (P4)',       '2'),
  ('max_purify_iterations',    '5',    'int',   '최대 반복 정화 횟수 (P5)',             '5');
```

| 컬럼 | 타입 | 설명 |
|---|---|---|
| id | UUID | Config 이력 식별자 |
| key | VARCHAR(100) | Config 키 |
| value | TEXT | 현재 값 |
| type | VARCHAR(20) | 값 타입: float / int / string / bool |
| description | TEXT | 설명 |
| default_value | TEXT | 기본값 |
| effective | BOOLEAN | 현재 유효 버전 여부 |
| updated_at | TIMESTAMPTZ | 변경 일시 |

---

### pipeline_runs

```sql
CREATE TABLE pipeline_runs (
    id              UUID         PRIMARY KEY DEFAULT gen_random_uuid(),
    snapshot_id     UUID         NOT NULL REFERENCES dataset_snapshots(id),
    stage           VARCHAR(30)  NOT NULL DEFAULT 'queued'
                    CHECK (stage IN ('queued','loading','processing','snapshot','train','evaluate','completed','failed')),
    status          VARCHAR(20)  NOT NULL DEFAULT 'running'
                    CHECK (status IN ('running','completed','failed','cancelled')),
    attempt_count   INT          NOT NULL DEFAULT 0,
    config_version  VARCHAR(50),
    stop_reason     VARCHAR(200),
    started_at      TIMESTAMPTZ,
    completed_at    TIMESTAMPTZ,
    created_at      TIMESTAMPTZ  NOT NULL DEFAULT NOW()
);
```

| 컬럼 | 타입 | 설명 |
|---|---|---|
| id | UUID | 파이프라인 실행 식별자 |
| snapshot_id | UUID FK | 사용 스냅샷 |
| stage | VARCHAR(30) | 현재 단계: queued→loading→processing→snapshot→train→evaluate→completed |
| status | VARCHAR(20) | 전체 상태: running / completed / failed / cancelled |
| attempt_count | INT | 반복 시도 횟수 |
| config_version | VARCHAR(50) | 적용 Config 버전 |
| stop_reason | VARCHAR(200) | 종료 사유 |
| started_at | TIMESTAMPTZ | 시작 일시 |
| completed_at | TIMESTAMPTZ | 완료 일시 |

---

## 3. 인덱스 정의

```sql
-- 작업 큐 폴링 성능
CREATE INDEX idx_pipeline_runs_stage ON pipeline_runs(stage)
  WHERE stage IN ('queued','loading','processing');

CREATE INDEX idx_training_runs_status ON training_runs(status)
  WHERE status IN ('pending','running');

-- 클래스별 이미지 조회
CREATE INDEX idx_images_class_id ON images(class_id);
CREATE INDEX idx_images_isolation_status ON images(isolation_status)
  WHERE isolation_status = 'isolated';
CREATE INDEX idx_images_content_hash ON images(content_hash);

-- Confusion Matrix 조회
CREATE INDEX idx_confusion_eval_run ON confusion_entries(evaluation_run_id);
CREATE INDEX idx_confusion_actual ON confusion_entries(actual_class_id);
CREATE INDEX idx_confusion_predicted ON confusion_entries(predicted_class_id);

-- Bleed-Class 조회
CREATE INDEX idx_bleed_eval_run ON bleed_candidates(evaluation_run_id);
CREATE INDEX idx_bleed_class_id ON bleed_candidates(class_id);

-- Config 조회
CREATE INDEX idx_config_key_effective ON config_versions(key, effective)
  WHERE effective = TRUE;

-- 격리 이미지 조회
CREATE INDEX idx_isolation_image_id ON isolation_records(image_id);
CREATE INDEX idx_isolation_regression ON isolation_records(is_regression)
  WHERE is_regression = TRUE;
```

인덱스 목록:

| 테이블 | 인덱스명 | 컬럼 | 목적 |
|---|---|---|---|
| pipeline_runs | idx_pipeline_runs_stage | stage (부분) | 워커 폴링 성능 |
| training_runs | idx_training_runs_status | status (부분) | 워커 폴링 성능 |
| images | idx_images_class_id | class_id | 클래스별 이미지 목록 조회 |
| images | idx_images_isolation_status | isolation_status (부분) | 격리 이미지 목록 조회 |
| images | idx_images_content_hash | content_hash | 중복 이미지 탐지 |
| confusion_entries | idx_confusion_eval_run | evaluation_run_id | Confusion Matrix 조회 |
| confusion_entries | idx_confusion_actual | actual_class_id | 클래스별 간섭 조회 |
| bleed_candidates | idx_bleed_eval_run | evaluation_run_id | Bleed 후보 조회 |
| config_versions | idx_config_key_effective | (key, effective) 부분 | Dynamic Config 조회 성능 |
| isolation_records | idx_isolation_image_id | image_id | 격리 이력 조회 |
| isolation_records | idx_isolation_regression | is_regression (부분) | 회귀 목록 조회 |

---

## 4. 외래키 관계

| 테이블 | 컬럼 | 참조 테이블 | 참조 컬럼 | 삭제 정책 |
|---|---|---|---|---|
| images | class_id | classes | id | RESTRICT |
| image_label_history | image_id | images | id | CASCADE |
| isolation_records | image_id | images | id | RESTRICT |
| training_runs | snapshot_id | dataset_snapshots | id | RESTRICT |
| model_artifacts | training_run_id | training_runs | id | RESTRICT |
| evaluation_runs | model_artifact_id | model_artifacts | id | RESTRICT |
| evaluation_runs | golden_set_version_id | golden_set_versions | id | RESTRICT |
| confusion_entries | evaluation_run_id | evaluation_runs | id | CASCADE |
| confusion_entries | actual_class_id | classes | id | RESTRICT |
| confusion_entries | predicted_class_id | classes | id | RESTRICT |
| bleed_candidates | evaluation_run_id | evaluation_runs | id | CASCADE |
| bleed_candidates | class_id | classes | id | RESTRICT |
| release_meta | evaluation_run_id | evaluation_runs | id | RESTRICT |
| pipeline_runs | snapshot_id | dataset_snapshots | id | RESTRICT |
