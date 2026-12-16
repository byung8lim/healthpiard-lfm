# ERD 및 스키마 정의서

> 해결: P2, P3, P4, P6, P8

## 1. 논리 ERD

```mermaid
erDiagram
    CLASS {
        uuid id PK
        varchar name
        varchar status
        timestamp created_at
    }
    IMAGE {
        uuid id PK
        uuid class_id FK
        varchar file_path
        varchar isolation_status
        float noise_score
        timestamp created_at
    }
    SNAPSHOT {
        uuid id PK
        jsonb class_image_map
        timestamp created_at
    }
    TRAINING_JOB {
        uuid id PK
        uuid snapshot_id FK
        varchar status
        int attempt_count
        jsonb config_snapshot
        timestamp started_at
        timestamp completed_at
    }
    CONFUSION_MATRIX_ENTRY {
        uuid id PK
        uuid job_id FK
        uuid true_class_id FK
        uuid pred_class_id FK
        int count
    }
    BLEED_CLASS {
        uuid id PK
        uuid job_id FK
        uuid class_id FK
        float bleed_score
        bool is_excluded
    }
    ISOLATION_RECORD {
        uuid id PK
        uuid image_id FK
        varchar reason
        timestamp isolated_at
    }
    RELEASE {
        uuid id PK
        uuid job_id FK
        varchar version
        jsonb included_classes
        jsonb excluded_classes
        varchar status
        timestamp approved_at
    }
    SYSTEM_CONFIG {
        varchar key PK
        text value
        varchar type
        text description
        text default_value
        timestamp updated_at
    }

    CLASS ||--o{ IMAGE : "contains"
    IMAGE ||--o{ ISOLATION_RECORD : "isolated_in"
    SNAPSHOT ||--o{ TRAINING_JOB : "used_in"
    TRAINING_JOB ||--o{ CONFUSION_MATRIX_ENTRY : "generates"
    TRAINING_JOB ||--o{ BLEED_CLASS : "detects"
    TRAINING_JOB ||--o| RELEASE : "produces"
```

## 2. 물리 테이블 스키마 (PostgreSQL 15+)

### classes
```sql
CREATE TABLE classes (
    id          UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    name        VARCHAR(100) NOT NULL UNIQUE,
    status      VARCHAR(20)  NOT NULL DEFAULT 'active'
                CHECK (status IN ('active', 'inactive', 'isolated')),
    created_at  TIMESTAMP WITH TIME ZONE DEFAULT NOW()
);
```

### images
```sql
CREATE TABLE images (
    id               UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    class_id         UUID         NOT NULL REFERENCES classes(id),
    file_path        VARCHAR(500) NOT NULL,
    isolation_status VARCHAR(20)  NOT NULL DEFAULT 'active'
                     CHECK (isolation_status IN ('active', 'isolated', 'review')),
    noise_score      FLOAT,
    created_at       TIMESTAMP WITH TIME ZONE DEFAULT NOW()
);
```

### snapshots
```sql
CREATE TABLE snapshots (
    id              UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    class_image_map JSONB        NOT NULL,
    created_at      TIMESTAMP WITH TIME ZONE DEFAULT NOW()
);
```

### training_jobs
```sql
CREATE TABLE training_jobs (
    id              UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    snapshot_id     UUID         NOT NULL REFERENCES snapshots(id),
    status          VARCHAR(20)  NOT NULL DEFAULT 'pending'
                    CHECK (status IN ('pending', 'running', 'completed', 'failed', 'retry')),
    attempt_count   INT          NOT NULL DEFAULT 0,
    config_snapshot JSONB,
    started_at      TIMESTAMP WITH TIME ZONE,
    completed_at    TIMESTAMP WITH TIME ZONE,
    created_at      TIMESTAMP WITH TIME ZONE DEFAULT NOW()
);
```

### confusion_matrix_entries
```sql
CREATE TABLE confusion_matrix_entries (
    id            UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    job_id        UUID NOT NULL REFERENCES training_jobs(id),
    true_class_id UUID NOT NULL REFERENCES classes(id),
    pred_class_id UUID NOT NULL REFERENCES classes(id),
    count         INT  NOT NULL DEFAULT 0
);
```

### bleed_classes
```sql
CREATE TABLE bleed_classes (
    id          UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    job_id      UUID  NOT NULL REFERENCES training_jobs(id),
    class_id    UUID  NOT NULL REFERENCES classes(id),
    bleed_score FLOAT NOT NULL,
    is_excluded BOOLEAN NOT NULL DEFAULT FALSE
);
```

### releases
```sql
CREATE TABLE releases (
    id               UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    job_id           UUID         NOT NULL REFERENCES training_jobs(id),
    version          VARCHAR(50)  NOT NULL,
    included_classes JSONB        NOT NULL DEFAULT '[]',
    excluded_classes JSONB        NOT NULL DEFAULT '[]',
    status           VARCHAR(20)  NOT NULL DEFAULT 'draft'
                     CHECK (status IN ('draft', 'approved', 'deployed')),
    approved_at      TIMESTAMP WITH TIME ZONE
);
```

### system_config
```sql
CREATE TABLE system_config (
    key           VARCHAR(100) PRIMARY KEY,
    value         TEXT         NOT NULL,
    type          VARCHAR(20)  NOT NULL CHECK (type IN ('float', 'int', 'string', 'bool')),
    description   TEXT,
    default_value TEXT         NOT NULL,
    updated_at    TIMESTAMP WITH TIME ZONE DEFAULT NOW()
);

-- 초기 데이터
INSERT INTO system_config VALUES
  ('quality_threshold',          '0.80', 'float',  '클래스별 최소 정확도', '0.80', NOW()),
  ('min_release_classes',        '2',    'int',    '릴리스 최소 클래스 수', '2', NOW()),
  ('min_images_per_class',       '30',   'int',    '클래스별 최소 학습 이미지 수', '30', NOW()),
  ('bleed_score_threshold',      '0.20', 'float',  '블리-클래스 판정 임계값', '0.20', NOW()),
  ('quantization_max_drop',      '0.03', 'float',  'TFLite 최대 허용 정확도 하락', '0.03', NOW()),
  ('max_retrain_attempts',       '3',    'int',    '자동 재학습 최대 횟수', '3', NOW()),
  ('representative_dataset_size','100',  'int',    'PTQ 대표 데이터셋 샘플 수', '100', NOW());
```

## 3. 인덱스 정의

```sql
-- 작업 큐 폴링 성능
CREATE INDEX idx_training_jobs_status ON training_jobs(status)
  WHERE status IN ('pending', 'retry');

-- 클래스별 이미지 조회
CREATE INDEX idx_images_class_id ON images(class_id);
CREATE INDEX idx_images_isolation ON images(isolation_status)
  WHERE isolation_status = 'isolated';

-- Confusion Matrix 조회
CREATE INDEX idx_cm_job_id ON confusion_matrix_entries(job_id);

-- Bleed-Class 조회
CREATE INDEX idx_bleed_classes_job_id ON bleed_classes(job_id);
```
