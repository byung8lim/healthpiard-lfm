# Phase 3 Cycle 1 §9 증분 반영 보고

작성: Codex / 2026-11-29  
범위: Phase 2 Cycle 2 §9 쟁점-02, 쟁점-03, 쟁점-04 및 config 키 보강

## 1. 데이터베이스 마이그레이션

`server/lfm-server/db/migration/V002__cycle2_additions.sql`을 추가했다. V001은 수정하지 않았다.

- 신규 테이블 5개: `isolation_bulk_manifest`, `isolation_rule`, `isolation_rule_execution`, `field_feedback_access_audit`, `auto_pretrain_cycle`
- ALTER 2건: `isolation_access_control`에 scope 버전/항목 수/content manifest 해시 추가, `pipeline_run_ledger`에 `event_type`/`trigger_reason` 추가
- V001의 `pipeline_run_ledger.entity_type`은 `VARCHAR(60)`이므로 enum 수정은 불필요하다.
- cycle 상태 조합 CHECK 제약과 규칙·manifest·approval FK를 포함했다.

## 2. 신규 서비스 모듈

| 모듈 | 파일 | 대략적 크기 |
|---|---|---:|
| isolation 보강 (쟁점-03) | `app/isolation/scope_hash.py`, `bulk_approval.py`, `rule_engine.py` | 33, 53, 70줄 |
| 접근 감사 (쟁점-02) | `app/audit/__init__.py`, `models.py`, `repository.py`, `service.py` | 1, 21, 25, 39줄 |
| cycle 상태 (쟁점-04) | `app/cycle/__init__.py`, `models.py`, `state_machine.py`, `repository.py`, `service.py` | 1, 25, 34, 25, 54줄 |

`app/config/defaults.py`에 `CYCLE2_DEFAULT_KEYS` 8개를 참조용 상수로 추가했다. 운영 publish는 수행하지 않았다.

## 3. 설계 결정

- 범위 해시는 UUID 정규화, ASCII 오름차순 정렬 및 canonical JSON으로 계산한다. 콘텐츠 manifest 해시는 별도 함수로 분리했다.
- `auto_pretrain_cycle`의 유효 상태 조합은 DB CHECK로 제한했다.
- cycle 상태 변경은 `state_version` 조건부 UPDATE로 낙관적 잠금을 적용하고, ledger에 `state_transition` 및 trigger reason을 기록한다.
- 접근 감사 purge는 `occurred_at` 기준 보존 기간 경계 이전 행을 삭제하며 기본값은 3일이다.
- 규칙 엔진은 `query_spec.items`를 실행하는 스텁이다. training_run/image_quality 데이터 조회 연결은 Cycle 2 이후가 필요하다.

## 4. 테스트

5개 신규 테스트 파일에서 13개 테스트를 추가했다. 전체 `python -m pytest` 결과: **24 passed** (기존 11 + 신규 13).

## 5. 이관 TODO

- `isolation_bulk_manifest.triggered_by_training_run_id` FK는 Cycle 2에서 `training_run` 생성 후 추가한다.
- `field_feedback_access_audit.event_id` FK는 Cycle 2에서 `field_feedback_event` 생성 후 추가한다.
- bulk `manifest_ref` 승인 및 rule 실행의 외부 object storage 파일 작성은 이 서비스 모듈 범위 밖이며 실제 스토리지 연동이 필요하다.
- config 기본 키는 레지스트리 bootstrap/publish에 연결해야 실제 운영 설정으로 적용된다.
- CycleService의 pause/resume/abort 상태 전이는 구현했으며, 자동 phase 진행·timeout worker는 별도 후속 작업이다.

## 커밋

커밋은 시도했으나 실행 환경의 권한 정책에서 `.git/index.lock` 생성이 거부되어 수행하지 못했다 (`.git` 읽기 전용). 변경 사항은 작업 트리에 남아 있으며, 원격 push는 수행하지 않았다.
