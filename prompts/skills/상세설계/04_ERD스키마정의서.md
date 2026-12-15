---
name: detail-erd-schema
description: 논리/물리 ERD 및 스키마 정의서 작성 — 주제영역별 논리 ERD (Mermaid), 물리 ERD, 테이블/컬럼 정의서
metadata:
  type: skill
  phase: 상세설계
  deliverable: ERD스키마정의서
  output_path: docs/산출물/상세설계/{주제영역}_ERD스키마정의서.md
---

# ERD 및 스키마 정의서 작성 스킬

## 목적
주제영역별 논리 ERD와 물리 ERD를 작성하고, 각 테이블의 컬럼, PK/FK/Index를 명세한다.
이 문서는 `db/migrations/` DDL 스크립트 작성의 기준이 된다.

## 작성 전 확인 사항
1. 아키텍처설계 데이터모델 정의서의 개념 ERD 확인
2. 현재 구현된 SQLAlchemy 모델 (`src/`) 참고
3. PostgreSQL 15+ 지원 타입 사용

---

## 산출물 구조

### 1. 논리 ERD (주제영역: SA-04 학습 실행 관리 예시)

```mermaid
erDiagram
  SNAPSHOT {
    uuid id PK
    string name
    timestamp created_at
    string status
  }
  TRAINING_RUN {
    uuid id PK
    uuid snapshot_id FK
    uuid config_version_id FK
    string status
    string phase_plan
    string trigger_reason
    string requested_by
    timestamp started_at
    timestamp finished_at
    string idempotency_key UK
  }
  TRAINING_ARTIFACT {
    uuid id PK
    uuid run_id FK
    string artifact_type
    string storage_path
    timestamp created_at
  }
  CONFIG_VERSION {
    uuid id PK
    int version_no UK
    jsonb settings
    timestamp created_at
    bool is_active
  }

  SNAPSHOT ||--o{ TRAINING_RUN : "trains on"
  CONFIG_VERSION ||--o{ TRAINING_RUN : "configured by"
  TRAINING_RUN ||--o{ TRAINING_ARTIFACT : "produces"
```

### 2. 물리 ERD (테이블명, 컬럼명 반영)

```mermaid
erDiagram
  snapshots {
    uuid id PK
    varchar_255 name NN
    timestamptz created_at NN
    varchar_50 status NN
  }
  training_runs {
    uuid id PK
    uuid snapshot_id FK
    uuid config_version_id FK
    varchar_50 status NN
    varchar_100 phase_plan NN
    varchar_50 trigger_reason NN
    varchar_255 requested_by NN
    timestamptz started_at
    timestamptz finished_at
    varchar_255 idempotency_key UK
    int seed NN_DEFAULT_42
    text error_message
  }
  training_artifacts {
    uuid id PK
    uuid run_id FK_NN
    varchar_50 artifact_type NN
    text storage_path NN
    timestamptz created_at NN
  }
  config_versions {
    uuid id PK
    int version_no UK_NN
    jsonb settings NN
    timestamptz created_at NN
    bool is_active NN_DEFAULT_false
  }
  snapshots ||--o{ training_runs : "snapshot_id"
  config_versions ||--o{ training_runs : "config_version_id"
  training_runs ||--o{ training_artifacts : "run_id"
```

### 3. 테이블 정의서

#### training_runs

| 항목 | 내용 |
|---|---|
| 테이블명 | training_runs |
| 설명 | 학습 작업 실행 이력 및 상태 |
| 행 추정량 | ~10,000건 (월 100건 × 100개월) |
| 주요 조회 패턴 | snapshot_id 기반 현재 실행 중 조회, status 기반 큐 폴링 |

| 컬럼명 | 타입 | NULL | Default | 설명 |
|---|---|---|---|---|
| id | UUID | NOT NULL | gen_random_uuid() | PK |
| snapshot_id | UUID | NOT NULL | - | FK → snapshots.id |
| config_version_id | UUID | NOT NULL | - | FK → config_versions.id |
| status | VARCHAR(50) | NOT NULL | 'queued' | queued/running/succeeded/failed/cancelled |
| phase_plan | VARCHAR(100) | NOT NULL | - | full_pretrain_then_integrate / classifier_only_finetune |
| trigger_reason | VARCHAR(50) | NOT NULL | - | user_request |
| requested_by | VARCHAR(255) | NOT NULL | - | 요청자 principal_id |
| started_at | TIMESTAMPTZ | NULL | - | 학습 시작 시각 |
| finished_at | TIMESTAMPTZ | NULL | - | 학습 완료 시각 |
| idempotency_key | VARCHAR(255) | NULL | - | 중복 요청 방지 키 (UNIQUE) |
| seed | INTEGER | NOT NULL | 42 | 재현성 시드 |
| error_message | TEXT | NULL | - | 실패 시 오류 메시지 |
| created_at | TIMESTAMPTZ | NOT NULL | NOW() | 생성 시각 |

**인덱스:**
- PK: `training_runs_pkey` (id)
- UNIQUE: `training_runs_idempotency_key_key` (idempotency_key)
- INDEX: `idx_training_runs_snapshot_status` (snapshot_id, status)
- INDEX: `idx_training_runs_status` (status) — 큐 폴링용

**FK:**
- `training_runs_snapshot_id_fkey` → `snapshots(id)` ON DELETE RESTRICT
- `training_runs_config_version_id_fkey` → `config_versions(id)` ON DELETE RESTRICT

---

*(각 주제영역별 테이블마다 동일 형식 반복)*

### 4. 주제영역 간 참조 관계 요약

| 참조 테이블 | 피참조 테이블 | 컬럼 | 카디널리티 |
|---|---|---|---|
| training_runs | snapshots | snapshot_id | N:1 |
| training_runs | config_versions | config_version_id | N:1 |
| evaluation_results | training_runs | run_id | N:1 |
| class_metrics | evaluation_results | evaluation_id | N:1 |
| release_decisions | training_runs | run_id | 1:1 |
| isolation_records | training_images | image_id | 1:1 |

---

## 완료 판단 기준

- [ ] 논리 ERD ↔ 물리 ERD 1:1 매핑 가능
- [ ] 테이블 10개 이상 명세
- [ ] 모든 FK 참조 테이블 명시
- [ ] 아키텍처설계 개념 ERD 엔티티와 100% 일치
- [ ] 주요 조회 패턴에 대응하는 Index 존재

## 출력 경로
`docs/산출물/상세설계/{주제영역}_ERD스키마정의서.md`
