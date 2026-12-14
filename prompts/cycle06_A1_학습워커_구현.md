# Cycle 6 — A1: ML 학습 워커 구현 지시서

> 발행: Claude (오케스트레이터) · 2026-12-15  
> 대상: Codex (구현 담당)  
> 브랜치: `refactor/cycle-06`  
> 근거: `docs/agents/phase3-리팩토링/cycle-06/00_A1선행조사.md`

---

## 작업 개요

v3 `train_worker.py` / `trainer/run.py` / `trainer/core.py` / `trainer/export.py` 를 기반으로  
v4 스키마(`training_run`, `pipeline_run_ledger`, `dataset_snapshot_item`)에 맞게 이식한다.

구현 목표 파일: `server/lfm-server/app/training/worker.py`

---

## §4.3 입력 스키마

```
training_run 테이블 (폴링 대상):
  run_id              CHAR(36)   -- 작업 식별자
  snapshot_id         CHAR(36)   -- 학습 데이터 스냅샷
  config_version_id   CHAR(36)   -- 하이퍼파라미터 설정 버전
  phase_plan          ENUM('full_pretrain_then_integrate','classifier_only_finetune')
  trigger_reason      ENUM('user_request','auto_pretrain_iteration','bleed_exclusion','class_merge')
```

## §4.3 출력 스키마

```
pipeline_run_ledger 삽입 (상태 전이마다):
  ledger_id      CHAR(36)
  run_id         CHAR(36)
  status         ENUM('running','succeeded','failed')
  detail         JSON NULL   -- 오류 메시지 또는 완료 메타
  created_at     DATETIME(6)

model_meta 삽입 (succeeded 시):
  model_meta_id            CHAR(36)
  artifact_hash            CHAR(64)   -- .keras 파일 sha256
  preprocess_contract_id   CHAR(36)
  preprocess_contract_hash CHAR(64)
  class_map_hash           CHAR(64)
  runtime_requirements     JSON
  created_at               DATETIME(6)
```

## §4.3 하드코딩 금지 값

| 금지 항목 | 로드 출처 |
|---|---|
| 학습 에폭 수 | `training_config` 테이블 (config_version_id 조회) |
| 학습률 | `training_config` 테이블 |
| top1_agreement 임계값 | `dynamic_config` 테이블 (기본 0.70) |
| accuracy 임계값 | `dynamic_config` 테이블 (기본 0.70) |
| top3 임계값 | `dynamic_config` 테이블 (기본 0.70) |
| 이미지 사이즈 | `preprocess_contract` 테이블 (spec_json) |
| 클래스 수 | 스냅샷 아이템 조회 결과로 계산 |

---

## 이식 대응 규칙

1. **폴링 쿼리**: `SELECT * FROM training_run WHERE status='queued' LIMIT 1`  
   (v3의 `status='RUNNING' AND fencing_token` 대신)

2. **상태 변경**: `training_run.status` 직접 UPDATE 금지.  
   `pipeline_run_ledger`에 삽입으로만 상태 전이. (`status`: `running` → `succeeded`/`failed`)

3. **이미지 로드 쿼리**:
   ```sql
   SELECT i.object_key, i.sha256, ca.class_version_id
   FROM dataset_snapshot_item dsi
   JOIN image_object i ON i.image_id = dsi.image_id
   JOIN class_assignment ca ON ca.assignment_id = dsi.assignment_id
   WHERE dsi.snapshot_id = :snapshot_id AND dsi.split = 'train'
   ```
   (v3의 `dsi.storage_key`, `dsi.food_class_id` 직접 사용 금지)

4. **TF 임포트**: `try/except ImportError`로 조건부 처리 (B3 Docker 추가 전 syntax 오류 방지)

5. **전처리**: `app/evaluation/preprocess_contract.py` 사용 (v3 `inference_contract` 모듈 금지)

---

## 참조 파일 (읽기 전용)

- `reference/healthpiard-lfm.v3/server/lfm-server/train_worker.py`
- `reference/healthpiard-lfm.v3/server/lfm-server/app/trainer/run.py`
- `reference/healthpiard-lfm.v3/server/lfm-server/app/trainer/core.py`
- `reference/healthpiard-lfm.v3/server/lfm-server/app/trainer/export.py`
- `server/lfm-server/app/training/service.py` (v4 현재 상태 — queued INSERT만 존재)
- `server/lfm-server/db/migration/V003__cycle2_domain.sql`
- `server/lfm-server/db/migration/V001__core_v4_schema.sql`

---

## 완료 조건 (AGENTS.md §5.0.3)

구현 완료 보고 시 아래를 **직접 실행**한 결과값으로 채울 것:

```
파일: server/lfm-server/app/training/worker.py
  줄 수: wc -l <파일경로> 실행값
  스텁 패턴 수: grep -c "TODO\|stub\|placeholder\|coming soon" <파일> 실행값 → 0이어야 함

테스트: tests/unit/training/test_worker.py
  케이스 수: 정상 완료 1건 + 실패 처리 1건 최소
  실행 명령: python -m pytest tests/unit/training/test_worker.py -v 실행 출력 첨부

추가 확인:
  - python -c "import app.training.worker" 오류 없음 확인
  - dynamic_config 임계값 로드 여부 grep으로 확인
```

---

## 완료 보고 형식

```markdown
### A1 완료 보고

| 항목 | 결과 |
|---|---|
| worker.py 줄 수 | ___줄 (wc -l 실행값) |
| 스텁 패턴 수 | 0 (grep 실행값) |
| 단위 테스트 통과 | X/X 케이스 |
| import 오류 | 없음 |
| 하드코딩 임계값 | 0건 (grep -n "0\.70\|0\.8" worker.py 결과) |

테스트 실행 로그:
<pytest 출력 붙여넣기>
```
