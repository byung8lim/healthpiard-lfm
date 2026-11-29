# Phase 2 아키텍처 재작성 — Cycle 1

> 작성자: Codex · 상태: 검토 대기 초안 · 기준일: 2026-11-29  
> 해결: P1~P8 · 기준: Phase 1 Cycle 1 재작성본 및 취합본 · 결정 상태: 아키텍처 제안

## 변경 로그

| 검토 번호 | 등급 | 처리 | 반영 섹션 | 비고 |
|---|---|---|---|---|
| 필수-1 | 필수 | [채택] | §2.6, §3.3, §4 | 평가를 독립 실행 단위로 기록하고 순차 트리거와 완전성 게이트를 추가 |
| 필수-2 | 필수 | [채택] | §3.3, §4.6 | 설정 버전 발행 시각과 실행별 바인딩 시각으로 p95 측정 근거 추가 |
| 필수-3 | 필수 | [채택] | §2.4, §2.3, §3.1, §4.6 | 스냅샷 라벨 할당 고정 규칙과 라벨 변경 영향 보고 추가 |
| 필수-4 | 필수 | [채택] | §2.7, §3.4, §4.6 | 삭제 증적 분리, 집계값 불변 및 삭제 건수 표시 원칙 추가 |
| 권장-1 | 권장 | [채택] | §1.1, §2.2 | 수집 비즈니스 규칙을 단일 Python 내부 서비스에 둠 |
| 권장-2 | 권장 | [채택] | §3.3, §4.6 | 자동 사전학습 반복 식별자와 반복 번호를 영속화 |
| 권장-3 | 권장 | [채택] | §2.6, §4.4, §4.7 | 기기 조합별 일치율과 차단 플래그를 게이트에 포함 |
| 참고-1 | 참고 | [채택] | §3.4 | 승인 증거에 객체 위치와 자료 종류를 함께 보존 |
| 참고-2 | 참고 | [채택] | §4.4 | 테스트 세션별 Golden 표본 묶음을 제한하고 샘플링 정책을 미확정으로 표시 |

위 처리는 Claude 검토 문서 §B~§C의 제안을 대상으로 한다. 구조와 임계값은 제안이며 프로젝트 코드에서 이미 구현된 사실로 서술하지 않는다.

## 0. 서문

Phase 2는 Phase 1의 기능목표를 실제로 실행할 수 있는 시스템 경계, 데이터 흐름, 저장 구조, 평가 인터페이스로 바꾸는 단계다. 이 문서는 각 요구를 어느 컴포넌트와 데이터에 맡길지, 어떤 승인과 상태 전이를 거치는지를 정의한다. 구현 상세를 대신하는 코드 설계 문서는 아니다.

Healthpiard_LFM v4는 **사전학습으로 데이터 품질을 확보하고 → 학습하고 → TFLite를 릴리스하고 → 스마트폰 현장 테스트를 수행하고 → 결과를 피드백하여 사전학습으로 자동 회귀하는 지속적 품질 개선 플랫폼**이다. 모든 컴포넌트는 이 루프의 자동 실행과 증거 보존에 기여한다. P1의 본질은 Lab→Field 성능 격차 자체다. 이 격차를 측정하는 네 축은 (1) 스냅샷 TEST와 분리해 버전 고정하는 불변 Golden Set, (2) feeder 현장 결과 수집 채널, (3) 모델 메타데이터에 고정되는 전처리 계약으로 Lab과 Field의 동일 입력 처리, (4) 실제 인증 기기의 런타임에서 수행하는 재현 평가다. 양자화 손실은 이번 설계의 원인 가정이 아니며 양자화 전환은 범위에서 제외한다.

이 문서는 컴포넌트 책임과 상호작용, 5단계 파이프라인과 현장 피드백 폐곡선, 논리 데이터 스키마, 평가 엔진, 요구 추적, Phase 1 이관 쟁점의 기술적 저장·승인 모델을 다룬다. 코드 패키지·함수 단위 구현, 실제 배포 프로토콜, 보안 운영 절차와 법률 문구는 다루지 않는다. 보안 경계와 접근 통제의 논리 모델은 명시하되 인프라 배치와 키 운영은 Phase 3 이후 결정한다.

문서의 수치는 Phase 1에서 정한 요구 기본값 또는 운영 시작 제안값으로 구분한다. 확인되지 않은 표본 충분성, 기기 지원 범위, 보존 기간 등은 임의로 확정하지 않고 `[Cycle 2 쟁점]` 또는 `[Phase 3에서 확정]`으로 표시한다. 프로젝트 로컬 파일 인용은 상대 경로와 줄 범위로 적으며, 공식 문서 링크는 확인일을 함께 적는다.

## 1. System Component Diagram & Responsibilities

```mermaid
flowchart LR
  subgraph Device[기기 경계: 사용자 단말]
    F[feeder · Flutter<br/>수집 모드 / 테스트 모드]
    TFL[TFLite 런타임<br/>인증 delegate 조합]
  end
  subgraph Server[서버 경계: 신뢰 서버 영역]
    ING[ingest-api · FastAPI]
    PW[processing-worker · Python]
    SS[snapshot-service]
    TR[trainer · Python 서브프로세스<br/>2-phase 학습]
    EE[evaluation-engine]
    RB[release-builder]
    AA[admin-api · Spring Boot]
    AW[admin-web · Vite + React 재구성]
    CR[config-registry]
    AL[approval-ledger]
    FF[field-feedback-store<br/>학습·스냅샷 평가와 분리]
    IR[isolation-repository]
    OBJ[(object-storage<br/>OBJECT_ROOT)]
    DB[(relational-db · MySQL)]
  end
  subgraph External[외부 경계]
    USDA[USDA 및 외부 자료원]
  end
  F -->|수집·현장 결과 HTTPS| ING
  F -->|릴리스 모델·메타 받기| ING
  F --> TFL
  USDA -->|가져오기 요청| ING
  ING --> PW
  PW --> OBJ
  PW --> DB
  PW --> IR
  SS --> DB
  SS --> OBJ
  TR -->|불변 manifest 참조| OBJ
  TR --> EE
  EE --> DB
  EE -->|기기 실행 작업·Golden 바이트 묶음| ING
  RB --> EE
  RB --> OBJ
  RB --> DB
  AW --> AA
  AA --> ING
  AA --> SS
  AA --> TR
  AA --> RB
  AA --> CR
  AA --> AL
  AA --> FF
  AA --> IR
  CR --> DB
  AL --> DB
  FF --> DB
  FF --> OBJ
  IR --> DB
  IR --> OBJ
```

### 1.1 컴포넌트별 책임

| 컴포넌트 | 책임과 상호작용 |
|---|---|
| **feeder (Flutter)** | 수집 모드는 단건 사진과 배치 자료를 업로드하고, 테스트 모드는 설치별 임의 토큰과 인증 기기 메타를 붙여 Golden 바이트 또는 실제 촬영 입력의 TFLite 결과를 제출한다. 모델 추론 입력 전처리는 릴리스에 묶인 `preprocess_contract`를 따른다. feeder는 `ingest-api`에서 서명된 업로드 세션·릴리스 메타를 받고 HTTPS로 결과를 제출한다. OS 전역 식별자는 수집하지 않는다. |
| **ingest-api (FastAPI)** | 단건·배치 업로드, 외부 USDA 가져오기 작업 요청, 현장 피드백 제출, 기기 재현 작업 응답을 수용한다. 본문 크기·콘텐츠 해시·계약 버전·클래스 버전·중복 요청 키를 검증하고 작업을 큐잉한다. 바이너리를 직접 장기 보관하지 않고 `object-storage`에 기록한 뒤 메타를 MySQL에 등록한다. 검증·중복 판정·큐잉의 비즈니스 규칙은 공통 Python 내부 `ingest-service`가 단일 구현하며 API는 인증·입력 변환·감사 문맥 전달을 맡는다. |
| **processing-worker (Python)** | 수집 이벤트를 가져와 해시 중복, 파일 무결성, 해상도·초점·밝기 등 입력 품질과 노이즈 후보를 계산한다. 자동 판정과 운영자 판정을 구분하고, 후보 이미지는 `isolation-repository`로 이동 또는 논리 격리한다. 클래스 라벨을 조용히 바꾸지 않으며 새 판정은 `class_assignment` 이력으로 남긴다. |
| **snapshot-service** | 승인된 클래스·이미지 할당의 특정 시점 목록으로 불변 manifest를 만든다. 입력 데이터 ID와 버전, split, seed, 전처리 계약 해시를 정렬·정규화하여 manifest 해시를 산출하고 DB와 객체 저장소에 함께 고정한다. 재학습 반복은 항상 새 `snapshot_id`를 만든다. |
| **trainer (Python 서브프로세스)** | snapshot ID와 동결 설정 버전을 입력으로 받아 Phase A 사전학습/품질 확보와 Phase B 통합 학습을 수행한다. 스냅샷 객체는 읽기 전용이며 격리 자료를 자동 복귀시키지 않는다. 로그·체크포인트·실행 상태를 기록하고 평가 엔진에 모델 후보를 넘긴다. |
| **evaluation-engine** | Golden Set으로 서버 모델 평가, 클래스별 지표 및 혼동 행렬을 계산하고, 수식 A로 Bleed 후보를 만든다. 전처리 계약 일치, Float32 Keras↔TFLite 동등성, 기기 인증 조합별 feeder 재현 결과를 연결한다. 승인·제외 결정을 내리지 않고 증거와 후보만 만든다. |
| **release-builder** | 승인된 모델을 Float32 TFLite로 변환하고 라벨맵·Golden 버전·전처리 계약 해시·평가 요약·파일 해시를 패키징한다. 클래스 커버리지, 계약 해시, 라벨맵 호환 및 평가 Gate를 검사한다. Gate 실패 시 릴리스 후보만 만들고 활성 배포 상태로 전환하지 않는다. |
| **admin-api (Spring Boot)** | 운영자 인증 경계 뒤에서 파이프라인 제어 API, Dynamic Config CRUD, 클래스 이력 요청, 격리 접근 요청, 리포트 열람 및 승인 이벤트를 제공한다. 명령을 내부 Python API로 전달하고 상태·원장 참조를 합성한다. Loading 요청은 `ingest-api`와 별도 규칙으로 처리하지 않고 동일 Python `ingest-service`를 호출한다. 모든 변경·승인에는 사용자와 멱등 요청 식별자를 남긴다. |
| **admin-web (Vite + React 재구성)** | Loading부터 Release까지의 작업 상태, 품질 지표, 혼동 행렬, 문제 이미지, 설정 버전, 승인 대기와 분기 리포트를 보여준다. `admin-api`만 호출한다. v3의 단일 진입점·DOM 후처리 구조는 명시 API와 컴포넌트 상태로 대체한다. |
| **config-registry** | Dynamic Config의 이름공간별 값과 버전을 단일 소스로 제공한다. 네임스페이스 전체를 원자적으로 검증·발행하며 변경 전 버전, 작성자, 사유, 낙관적 잠금 기준 버전을 보존한다. |
| **approval-ledger** | 릴리스, 클래스 이력, 격리 재사용, 예외 승인, Golden 버전 변경 등 승인이 필요한 모든 결정을 추가 전용 원장으로 보존한다. 도메인 테이블은 승인 이벤트 ID를 참조한다. 증거는 해시뿐 아니라 자료 종류와 객체 저장 위치를 포함한 `evidence_refs`로 연결한다. |
| **field-feedback-store** | 현장 이벤트·설치 토큰·릴리스/기기/계약 참조, self-label 및 블라인드 확인 상태를 학습 평가 자료와 분리 저장한다. 이미지 원본은 별도 객체 경로로 보관하고 이벤트에는 삭제/보존 상태와 삭제 증적 참조를 둔다. 재학습 입력은 검증 후 새 수집 후보로 복제한다. 삭제는 저장 바이너리 처리이며 이미 발행한 행렬·분기 집계 수치를 소급 변경하지 않는다. |
| **isolation-repository** | 격리 이미지와 메타데이터, 판정 사유, 출처, 재사용 권한·승인 이벤트를 저장한다. 기본 거부 접근이며, 승인된 작업 목적·사용자·기간·데이터 범위의 임시 권한을 기록한다. |
| **object-storage (OBJECT_ROOT)** | 이미지, Golden 바이트, snapshot manifest, 학습 산출물, TFLite 패키지, 리포트 파일을 해시 기반 경로에 보관한다. DB에는 경로 포인터·해시·상태를 둔다. 현장 원본은 학습 원본과 분리된 루트·권한을 쓴다. |
| **relational-db (MySQL)** | 클래스·이미지 메타, 버전, 작업 상태, 지표 행, 설정, 승인, 이벤트, 리포트 메타를 트랜잭션으로 저장한다. 대용량 이미지 바이너리는 저장하지 않는다. |

### 1.2 신뢰 경계와 호출 방향

1. **운영자 경계**: 운영자는 브라우저에서 `admin-web`을 사용한다. `admin-api`는 인증된 운영자 명령을 확인하고 권한과 승인 요구를 집행한다. 브라우저가 Python 내부 서비스, DB, OBJECT_ROOT에 직접 접근하지 않는다.
2. **서버 경계**: `ingest-api`, 워커, 평가·학습·릴리스 서비스는 내부 작업 ID와 서비스 신원을 사용한다. Python 서비스가 사용자 인증을 자체 구현하지 않고 운영 API가 부여한 작업 범위와 데이터 참조를 검증한다. DB·객체 저장소는 서버 서비스만 접근한다.
3. **디바이스 경계**: feeder는 외부 단말로 간주한다. 설치별 임의 토큰은 익명 설치 연결에만 사용하며, 토큰 자체를 개인 식별자로 취급하지 않는다. 릴리스 메타의 계약·클래스·기기 조합이 일치하지 않는 결과는 평가에 합치지 않고 격리한다.
4. **외부 자료원 경계**: USDA 응답은 외부 입력이다. 가져온 파일·메타를 동일한 처리 게이트에 넣고 자료원 출처와 사용 조건 식별자를 보존한다. 외부 요청이 내부 저장소에 직접 쓰지 않는다.

## 2. Step-by-Step Data Pipeline 명세

모든 API 경로는 운영 관점의 `/admin-api`와 기기·작업 관점의 `/api/v1`로 구분한다. 날짜는 UTC ISO-8601, 식별자는 UUID, 해시는 SHA-256 16진 문자열을 기본으로 한다. 이는 논리 계약 제안이며 직렬화·인증 세부는 `[Phase 3에서 확정]`이다. 재시도는 `Idempotency-Key`로 논리 요청을 식별한다. 작업 실행 ID와 사용자가 제출한 키는 분리한다. 외부 부작용이 있는 단계는 재시도 시 기존 작업을 조회하고 중복 산출을 만들지 않는다. 기본 재시도 상한은 네트워크·일시 장애에 3회(지수 간격), 검증 실패는 재시도하지 않고 원인 큐로 보내는 운영 제안이며 첫 계측 후 조정한다. 재시도 상한은 표준값이 아니다. [Phase 3에서 확정]

### 2.1 상태와 공통 원장

각 파이프라인 객체는 `status`, `state_version`, `created_at`, `updated_at`, `last_error_code`, `last_error_ref`를 갖는다. 단계 전이는 `pipeline_run_ledger`에 이전·다음 상태, 주체, 트리거, config 버전, 승인 이벤트, 시각을 추가 기록한다. 상태를 제자리에서 덮어써 원장을 지우지 않는다. 작업은 `queued → running → succeeded` 또는 `failed → retry_queued / quarantined / cancelled`로 간다. Release는 `candidate → evaluated → approval_pending → approved → active`와 `rejected / revoked`를 구분한다.

| 단계 | 대표 전이 | 트리거 | 승인 필요 |
|---|---|---|---|
| Loading | `new → received → processing_queued` | feeder 업로드 또는 어드민 배치 가져오기 | 통상 불필요. 외부 가져오기 실행은 운영자 권한 필요 |
| Processing | `queued → evaluating → accepted / isolation_pending / rejected` | 워커 작업 | 자동 품질 판정에는 불필요, 라벨 변경·격리 재사용 승인 필요 |
| Snapshot | `draft → validating → frozen` 또는 `blocked` | 운영자 snapshot 생성 | 고정·Golden 변경은 역할 지정 운영자 승인 |
| Train | `queued → running → evaluated / failed` | 승인된 snapshot·config 조합 | 시작은 운영자 또는 자동 루프 정책 허용, 새 snapshot 필수 |
| Release | `candidate → gate_passed → approval_pending → approved → active` | 평가 성공 후 빌더 | 활성화 승인 필수. 예외 승인도 별도 이벤트 필수 |
| Field Test | `issued → received → self_labeled → blind_verified / disputed` | feeder 설치의 테스트 제출 | 기기 사용은 인증 목록에 있어야 함. 라벨 확정에 블라인드 검토 필요 |
| Feedback Loop | `verified → retraining_candidate → loading` | 검증된 피드백을 정책이 재학습 후보로 편입 | 데이터 편입 규칙에 따라 운영자 확인; 자동 재학습은 별도 config 허용 |

### 2.2 Loading — 단건·배치·현장 자료 수용

**Inputs**: `UploadItem {client_item_id: string, sha256: string, media_type: string, byte_size: int64, class_id: UUID|null, class_version_id: UUID|null, source_type: enum(feeder, directory, usda, field_feedback), captured_at: datetime|null, preprocess_contract_hash: string|null, consent_ref: string|null}`. 배치는 `BatchManifest {batch_id: UUID, items: UploadItem[], source_ref: string, requested_by: UUID}`다. 현장 제출은 `FieldFeedbackEvent {release_id: UUID, golden_item_id: UUID|null, installation_token: string, device_certification_id: UUID, contract_hash: string, input_sha256: string, predicted_class_id: UUID, scores: float[], self_label_class_id: UUID|null, captured_at: datetime|null}`를 포함한다. `scores`는 해당 릴리스 라벨맵 순서와 일치해야 한다.

**Outputs**: `image_object` 또는 `field_feedback_event`, `ingest_job {job_id, accepted_count, duplicate_count, rejected_count, status}`. 이미지 바이너리는 수락 전에 임시 업로드 영역, 처리 후 영구 원본 영역으로 옮긴다. 현장 입력은 별도 feedback 루트로 간다.

**Storage**: `objects/incoming/{yyyy}/{mm}/{sha256}`, `objects/images/{sha256-prefix}/{sha256}`, `objects/field-feedback/{release_id}/{event_id}/input`; DB `ingest_job`, `image_object`, `field_feedback_event`. 경로는 논리 규약이며 OBJECT_ROOT 아래 실제 권한·암호화 방식은 Phase 3에서 구현한다.

**Admin APIs**:

| 메소드·경로 | 입력 → 응답 |
|---|---|
| `POST /admin-api/ingests/batches` | `{source_ref, class_id?, item_manifest[]}` → `{job_id, status, item_count}` |
| `GET /admin-api/ingests/{job_id}` | 작업 ID → `{status, accepted, duplicate, rejected, errors[]}` |
| `POST /api/v1/ingests/items` | 멱등 키 + 바이너리/메타 → `{image_id, processing_job_id, status}` |
| `POST /api/v1/field-feedback/events` | 이벤트 메타 + 선택적 Golden 예측 증거 → `{event_id, verification_status}` |

**전이·실패**: 등록 키는 `(source_type, client_item_id)` 및 콘텐츠 해시로 중복 방지한다. 동일 키·동일 해시는 기존 결과를 돌려주고 다른 해시는 `409 idempotency_conflict`로 보낸다. 손상 파일·지원하지 않는 MIME은 `rejected`와 오류 코드를 남긴다. 일시 저장 장애는 최대 3회 재시도 후 `ingest_failed` 작업 큐로 보낸다. 피드백의 릴리스·계약·기기 조합 불일치는 점수 자료에 합치지 않고 `field_feedback_quarantine` 상태로 격리한다.

### 2.3 Processing — 중복·품질·노이즈 판정

**Inputs**: `image_object_id: UUID`, 원본 해시·크기·MIME, 출처, 요청 클래스 버전, 계약 해시, 판정 정책 버전. 워커는 불변 바이너리 참조와 설정 버전을 입력받는다.

**Outputs**: `image_quality {quality_id, image_id, policy_version, duplicate_of, dimensions, blur_score, brightness_score, noise_score, decision, reason_codes[]}`; 허용 시 `class_assignment` 제안 또는 현재 할당 상태, 격리 후보에는 `isolation_image`와 사유가 생성된다. 자동 판정은 사람의 라벨 승인과 별도 필드다. 새 유효 할당이 발행되면 영향 분석 작업을 생성해 활성 릴리스 및 진행 중 평가를 조회하고 `label_change_impact_report`를 작성한다. 보고서는 재평가 필요 범위와 기존 결과 참조를 기록하며, 승인 없이 릴리스나 동결된 평가 자료를 변경하지 않는다. (검토 번호: 필수-3 반영)

**Storage**: `objects/quality-derived/{image_id}/{policy_version}/`; MySQL `image_quality`, `class_assignment`, `isolation_image`, `pipeline_run_ledger`. 동일 내용 해시 객체는 저장 공간을 공유할 수 있지만 각 수집 출처 레코드는 남긴다.

**Admin APIs**: `POST /admin-api/images/{image_id}/quality-recheck` `{policy_version?}` → `{job_id}`; `GET /admin-api/images/{image_id}/quality` → 판정·근거; `POST /admin-api/isolation/{isolation_id}/decisions` `{decision, reason}` → 새 판정·승인 요구. P7 조회는 `GET /admin-api/classes/{class_id}/interference/images?release_id=...&direction=incoming|outgoing` 형태로 평가 단계 결과에 연결한다.

**전이·실패**: 품질 정책과 이미지 ID를 포함한 작업 키로 중복 실행을 제거한다. 계산 장애는 최대 3회 후 `processing_failed`로 보내며 잘못된 바이너리는 `rejected`다. label disagreement와 잠재 오라벨은 자동 수정하지 않고 `isolation_pending`으로 보낸다. 이미지 복제나 스냅샷 편입이 이미 발생한 뒤에도 원래 해시 및 이력은 유지한다. 라벨 변경 영향 분석 실패는 원 라벨 변경을 무효화하지 않되 보고 상태를 `pending/failed`로 남기며, 영향 미확인 상태에서는 해당 라벨을 사용하는 새 릴리스 Gate를 통과시키지 않는다. |

### 2.4 Snapshot — 고정 입력 집합 생성

**Inputs**: `SnapshotRequest {class_ids: UUID[], class_version_ids: UUID[], split_seed: int32, split_policy: string, include_isolation_ids: UUID[], config_version_id: UUID, preprocess_contract_id: UUID, purpose: enum(train, golden_candidate)}`. 통상 학습 스냅샷에는 격리 자료가 자동으로 포함되지 않는다. Golden 후보 생성은 별도 권한·절차로 운영한다.

**Outputs**: `dataset_snapshot {snapshot_id, state=frozen, manifest_hash, item_count, class_map_hash, config_version_id, preprocess_contract_hash}` 및 `dataset_snapshot_item`의 이미지·라벨·split 매핑. Golden은 `golden_set_version`으로 별도 발행하며 snapshot TEST와 공유하거나 교체하지 않는다.

스냅샷 생성 시점 `snapshot.created_at`을 기준으로 각 이미지의 유효 `class_assignment`를 고른다. 유효성은 `valid_from <= snapshot.created_at AND (valid_to IS NULL OR snapshot.created_at < valid_to)`로 정의하고, 같은 이미지에 겹치는 유효 구간이 있거나 유효 할당이 없으면 생성은 `blocked`다. `dataset_snapshot_item`은 선택된 `assignment_id`와 라벨 버전을 외래키로 고정한다. 이후 라벨 변경은 과거 스냅샷이나 평가 행렬을 수정하지 않으며 새 스냅샷·새 평가로만 반영한다. (검토 번호: 필수-3 반영)

**Storage**: `objects/snapshots/{snapshot_id}/manifest.json`, `objects/snapshots/{snapshot_id}/manifest.sha256`; DB `dataset_snapshot`, `dataset_snapshot_item`, `pipeline_run_ledger`. 이미지 파일은 원본 해시 참조만 하며 manifest는 모든 입력 ID와 버전을 고정한다.

**Admin APIs**: `POST /admin-api/snapshots` `{class_ids, class_version_ids, split_seed, split_policy, config_version_id}` → `{snapshot_id, manifest_hash, item_count, state}`; `GET /admin-api/snapshots/{snapshot_id}` → 고정 manifest 요약; `POST /admin-api/golden-sets/versions` `{candidate_item_ids, reason}` → `{golden_version_id, approval_status}`.

**전이·실패**: 요청 키+완전한 입력 집합 해시가 멱등 키다. 준비·참조 검증 중 실패하면 `blocked`와 부족 사유를 남기고, 이미 `frozen`인 manifest는 수정하지 않는다. 새 분할이나 격리 해제는 새 snapshot으로만 수행한다. Golden 버전 발행은 별도 승인이 없으면 대기 상태다. 최소 Golden 표본 수는 클래스마다 고정 요구가 없으므로 `[Cycle 2 쟁점]`으로 둔다. 표본 부족은 낮은 점수로 대체하지 않고 `insufficient_support`로 표시한다.

### 2.5 Train — 사전학습과 통합 학습

**Inputs**: `TrainingRequest {snapshot_id: UUID, config_version_id: UUID, phase_plan: enum(pretrain_then_integrate), parent_run_id: UUID|null, cycle_id: UUID|null, seed: int32, requested_by: UUID}`. 입력 snapshot은 frozen이어야 하며 config 버전도 작업 시작 시 고정한다.

**Outputs**: `training_run {run_id, cycle_id, iteration_no, snapshot_id, config_version_id, config_version_bound_at, phase_statuses, checkpoint_refs[], model_artifact_hash, started_at, finished_at, failure_code}`; 후보 모델의 `model_meta`에는 라벨맵 해시·전처리 계약 해시를 고정한다. 각 자동 반복은 새 `snapshot_id`를 사용하고 기존 snapshot은 불변이다. `auto_pretrain_cycle`은 목표 클래스, 품질 목표, 반복 상한, 시작·종료 시각, 종료 사유를 묶으며 독립 실행은 `cycle_id=null`, `iteration_no=1`로 기록한다. 설정 p95는 `config_version_bound_at - dynamic_config_version.published_at`으로 산출하며, 바인딩은 실제 버전 조회·작업 입력 고정 시점에 기록한다. (검토 번호: 필수-2, 권장-2 반영)

**Storage**: `objects/training-runs/{run_id}/logs/`, `checkpoints/`, `model/`; DB `training_run`, `auto_pretrain_cycle`, `config_version_propagation_sample`, `pipeline_run_ledger`. `config_version_propagation_sample`은 trainer 이외의 평가·수집 consumer에도 동일한 `published_at`-`bound_at` 표본을 기록한다. 격리 이미지는 명시 승인과 새 snapshot 편입 없이는 자동 복귀하지 않는다.

**Admin APIs**: `POST /admin-api/training-runs` `{snapshot_id, config_version_id, seed}` → `{run_id, status}`; `GET /admin-api/training-runs/{run_id}` → 두 phase 진행·산출 참조·평가 상태; `POST /admin-api/training-runs/{run_id}/cancel` → 취소 상태.

**전이·실패**: `(snapshot_id, config_version_id, phase_plan, seed)`를 실행 중복 키로 사용한다. 작업 중 서버 재시작은 체크포인트 정책에 따라 복구하거나 실패 처리한다. 재시도는 동일 실행을 중복 생성하지 않고 새 시도 번호를 기록한다. 반복 자동화는 `pretrain.max_iterations` 정책과 목표 품질 조건을 만족할 때 종료한다. 시도 상한은 config로 관리하고 초기 횟수는 `[Phase 3에서 확정]`이다. 실패 산출은 격리된 run 경로에 남기고 릴리스 후보로 노출하지 않는다.

### 2.6 Release — 평가·변환·승인·활성화

**Inputs**: `ReleaseBuildRequest {training_run_id, golden_set_version_id, device_matrix_version_id, preprocess_contract_id, config_version_id, label_map_hash}`. 모든 참조는 평가 실행 전 고정한다.

**Outputs**: Float32 TFLite 파일 및 `model_release`, `release_meta`에 모델 파일 해시, golden 버전, 클래스별 결과, 계약 해시, 라벨맵 해시, 기기 재현 결과, 예외 플래그, 승인 이벤트 ID 목록을 저장한다. 자동 릴리스 판단은 후보/차단 상태를 만들 뿐 운영자 승인 없이 active로 전환하지 않는다.

**Storage**: `objects/releases/{release_id}/model.tflite`, `labels.json`, `model_meta.json`, `evaluation.json`, `checksums.sha256`; DB `model_release`, `release_meta`, `release_approval`, `approval_event`, `pipeline_run_ledger`.

**Admin APIs**: `POST /admin-api/releases/build` `{training_run_id, golden_set_version_id}` → `{release_id, gate_status}`; `GET /admin-api/releases/{release_id}/evaluation` → Gate·지표·불일치; `POST /admin-api/releases/{release_id}/approvals` `{decision, reason, exception_class_ids[]}` → `{approval_event_id, status}`; `POST /admin-api/releases/{release_id}/activate` `{approval_event_id}` → `{active_release_id}`.

**전이·실패**: 릴리스 빌드 입력 해시가 멱등 키다. 변환·라벨맵·계약·Golden 검증에 실패하면 `blocked`와 상세 항목을 고정한다. 일시 변환 장애만 3회 재시도한다. 클래스 커버리지 불일치는 `release.goldenset.coverage_mismatch` 플래그로 저장하고 기본 차단한다. 예외 허용은 관련 클래스별 근거, 위험·만료 조건, 승인자, 별도 `approval_event`가 모두 있을 때만 통과할 수 있다(세부는 §6). 활성화는 이벤트 ID를 검증하는 원자 상태 전이다.

### 2.7 Field Test → Feedback — 폐곡선

**Inputs**: 배포된 `release_id`, 모델 내 `model_meta`, 인증 기기 조합, feeder 설치 토큰, Golden item ID 또는 사용자 촬영 입력의 해시, 기기 예측 점수, 사용자가 제시한 self-label. 사용자 입력 이미지 제출은 동의 참조와 보존 분류 메타를 별도로 포함하되 정책 문구는 법무 범위다.

**Outputs**: `field_feedback_event`의 원시 결과와 `field_feedback_verification`의 검증 결과. Self-label은 1차 가설이고, 운영자 또는 지정 검증자는 모델 예측·self-label을 가린 상태로 2차 라벨을 기록한다. 불일치는 disputed로 보낸다. 승인된 이벤트만 다음 사전학습 후보의 이미지·라벨 제안으로 복제된다.

**Storage**: `objects/field-feedback/{release_id}/{event_id}/`; DB `field_feedback_event`, `field_feedback_verification`, `device_certification_matrix`, `pipeline_run_ledger`. field 데이터는 `dataset_snapshot_item`의 학습 참조와 분리하고, 명시적 검증·편입 작업이 새 snapshot을 만든다.

**Admin APIs**: `GET /admin-api/field-feedback?release_id=...&status=...` → 필터·분모가 포함된 목록; `POST /admin-api/field-feedback/{event_id}/blind-verifications` `{verified_class_id, decision, reason}` → 검증 ID; `POST /admin-api/field-feedback/{event_id}/retraining-candidates` `{target_class_id, approval_event_id}` → 후보 ID; feeder 업로드는 `POST /api/v1/field-feedback/events`를 사용한다.

**전이·실패**: 이벤트 토큰+단말 요청 ID로 멱등 처리한다. 잘못된 릴리스·기기 메타는 평가에서 제외하고 격리한다. 동일 Golden 입력의 재현 결과는 계약·파일 해시와 함께 서버 기준 결과에 대조한다. 제출·라벨 누락은 미측정으로 기록하며 0점으로 치환하지 않는다. 피드백에서 만들어진 새 자료는 원본 이벤트를 삭제하지 않고 계보 링크를 둔다.

### 2.8 단일 설정 원장으로의 마이그레이션

v3의 `pipeline_policy` 데이터베이스 값, `export.py` 환경변수, 관리자 화면 하드코딩은 서로 다른 시점·소스에서 품질 기준을 공급한다. v4는 `config-registry`를 실행 시점 설정의 단일 소스로 둔다. 읽기 전용 서버 환경변수는 DB 접속·비밀값 같은 인프라 부트스트랩에 한정하며 모델 품질 임계값을 두지 않는다. 화면은 설정값을 보관하지 않고 API가 돌려준 버전만 편집한다. 이행은 (1) 현재 값·키·기본값 인벤토리, (2) 의미가 같은 키의 이름공간 매핑, (3) 비교 읽기(shadow read)로 차이 기록, (4) 운영자가 승인한 config 버전 발행, (5) 새 버전 고정 작업 실행, (6) 구 저장소 쓰기 차단 순서로 한다. 키 의미가 불일치하면 우선순위로 조용히 덮지 않고 충돌 항목으로 전환 차단한다. 근거: Phase 0 §5.3; `export.py:12-18`, V009 `:4-27`, `main.jsx:78,116,120`.

## 3. Data Schema

아래 표는 논리 필드와 FK 방향을 규정한다. 공통 필드는 `created_at`, `updated_at`을 실제 구현에서 필요한 테이블에 추가한다. UUID·JSON·UTC 시각의 SQL 구체형은 MySQL 버전/드라이버 검토 후 정한다. 이미지 바이너리는 저장소 객체이며 DB 필드는 경로·해시만 가진다. `Index/Key`는 기본키(PK), 외래키(FK), 유일성(UK), 검색 인덱스(Ix)를 표시한다. `P-ID`는 요구사항 연계다.

### 3.1 클래스·이미지·격리

| Entity.Field | Type | Nullable | Index/Key | 설명 | 연관 P-ID |
|---|---|---:|---|---|---|
| `food_class.class_id` | UUID | 아니오 | PK | 논리 클래스 식별자 | P2,P3,P4 |
| `food_class.current_version_id` | UUID | 예 | FK→food_class_version | 현재 승인 버전 | P2,P8 |
| `food_class.lifecycle_state` | enum | 아니오 | Ix | draft/active/merged/retired | P2,P4 |
| `food_class_version.version_id` | UUID | 아니오 | PK | 클래스 정의 이력 키 | P2,P8 |
| `food_class_version.class_id` | UUID | 아니오 | FK→food_class | 소유 클래스 | P2 |
| `food_class_version.version_no` | int | 아니오 | UK(class_id,version_no) | 단조 증가 버전 | P2 |
| `food_class_version.display_name` | string(160) | 아니오 |  | 표시명 | P2 |
| `food_class_version.change_type` | enum | 아니오 | Ix | create/rename/merge/retire/reopen | P2,P4 |
| `food_class_version.parent_class_ids` | JSON<UUID[]> | 예 |  | 병합 원본 클래스 | P2 |
| `food_class_version.approval_event_id` | UUID | 예 | FK→approval_event | 승인 근거; 초기 초안은 승인 대기 | P2 |
| `image_object.image_id` | UUID | 아니오 | PK | 이미지 논리 식별자 | P1,P5,P6 |
| `image_object.sha256` | char(64) | 아니오 | UK | 콘텐츠 중복 식별 | P5,P6 |
| `image_object.object_key` | string(512) | 아니오 | UK | OBJECT_ROOT 상대 키 | P1,P6 |
| `image_object.source_type` | enum | 아니오 | Ix | feeder/directory/usda/feedback-derived | P1,P5 |
| `image_object.mime_type` | string(100) | 아니오 |  | 실제 형식 | P5 |
| `image_object.byte_size` | int64 | 아니오 |  | 바이너리 크기 | P5 |
| `image_object.capture_metadata` | JSON | 예 |  | 선택적 촬영 메타; 최소 수집 | P1 |
| `image_quality.quality_id` | UUID | 아니오 | PK | 평가 결과 키 | P5,P6 |
| `image_quality.image_id` | UUID | 아니오 | FK→image_object | 입력 이미지 | P5 |
| `image_quality.policy_version` | string(80) | 아니오 | Ix | 판정 규칙 버전 | P5 |
| `image_quality.metrics` | JSON | 아니오 |  | 크기·초점·밝기 등 계산값 | P5 |
| `image_quality.decision` | enum | 아니오 | Ix | accepted/review/isolate/rejected | P5,P6 |
| `image_quality.reason_codes` | JSON<string[]> | 아니오 |  | 판정 근거 코드 | P5,P6 |
| `class_assignment.assignment_id` | UUID | 아니오 | PK | 이미지 라벨 이력 키 | P2,P3,P6 |
| `class_assignment.image_id` | UUID | 아니오 | FK→image_object | 대상 이미지 | P3 |
| `class_assignment.class_version_id` | UUID | 아니오 | FK→food_class_version | 할당한 클래스 버전 | P2,P3 |
| `class_assignment.valid_from` | datetime | 아니오 | Ix | 유효 시작 | P2 |
| `class_assignment.valid_to` | datetime | 예 |  | 폐기·대체 시점 | P2 |
| `class_assignment.label_source` | enum | 아니오 |  | operator/self_label/import/model_suggestion | P3,P6 |
| `class_assignment.approval_event_id` | UUID | 예 | FK→approval_event | 라벨 변경 승인 | P2,P6 |
| `isolation_image.isolation_id` | UUID | 아니오 | PK | 격리 레코드 | P6 |
| `isolation_image.image_id` | UUID | 아니오 | FK→image_object | 원본 객체 연결 | P6 |
| `isolation_image.reason_code` | string(80) | 아니오 | Ix | 노이즈·간섭·동의 미확인 등 | P5,P6 |
| `isolation_image.source_event_id` | UUID | 예 | FK→field_feedback_event | 현장 기원인 경우 | P1,P6 |
| `isolation_image.state` | enum | 아니오 | Ix | held/reviewed/approved/rejected/retired | P6 |
| `isolation_image.reuse_approval_id` | UUID | 예 | FK→approval_event | 재사용 승인 | P6 |
| `isolation_access_control.access_id` | UUID | 아니오 | PK | 접근 허가 기록 | P6 |
| `isolation_access_control.isolation_id` | UUID | 아니오 | FK→isolation_image | 허가 대상 | P6 |
| `isolation_access_control.principal_id` | UUID | 아니오 | Ix | 사용자 또는 서비스 주체 | P6 |
| `isolation_access_control.purpose` | enum | 아니오 |  | inspect/label/benchmark/retrain | P6 |
| `isolation_access_control.scope_hash` | char(64) | 아니오 |  | 허용 ID 집합 해시 | P6 |
| `isolation_access_control.expires_at` | datetime | 아니오 | Ix | 임시 허가 만료 | P6 |
| `isolation_access_control.approval_event_id` | UUID | 아니오 | FK→approval_event | 허가 증적 | P6 |

격리 저장소 기본 거부 원칙은 허용된 명시 주체·목적·범위·만료의 조합으로 집행한다. 격리 자료를 조회한 접근 자체도 감사 이벤트로 남긴다. 재사용 권한은 이미지별 또는 특정 승인 snapshot 후보 집합의 해시 범위로 부여하며, 전역 공개 링크를 만들지 않는다. FK는 이미지에서 클래스 버전·품질·격리 레코드로 향하고, 클래스 변경 이력은 기존 assignment를 덮어쓰지 않는다.

### 3.2 Snapshot·Golden·계약·모델

| Entity.Field | Type | Nullable | Index/Key | 설명 | 연관 P-ID |
|---|---|---:|---|---|---|
| `dataset_snapshot.snapshot_id` | UUID | 아니오 | PK | 불변 학습 입력 집합 | P1,P5,P8 |
| `dataset_snapshot.manifest_hash` | char(64) | 아니오 | UK | 정규 manifest SHA-256 | P1,P5 |
| `dataset_snapshot.state` | enum | 아니오 | Ix | draft/validating/frozen/blocked | P8 |
| `dataset_snapshot.split_seed` | int32 | 아니오 |  | 분할 재현값 | P1 |
| `dataset_snapshot.config_version_id` | UUID | 아니오 | FK→dynamic_config_version | 적용 정책 버전 | P2,P8 |
| `dataset_snapshot.preprocess_contract_id` | UUID | 아니오 | FK→preprocess_contract | 고정 입력 계약 | P1 |
| `dataset_snapshot.class_map_hash` | char(64) | 아니오 |  | 라벨맵 고정값 | P1,P3 |
| `dataset_snapshot_item.item_id` | UUID | 아니오 | PK | snapshot 항목 키 | P1,P5 |
| `dataset_snapshot_item.snapshot_id` | UUID | 아니오 | FK→dataset_snapshot | 상위 snapshot | P8 |
| `dataset_snapshot_item.image_id` | UUID | 아니오 | FK→image_object | 원본 이미지 | P5 |
| `dataset_snapshot_item.assignment_id` | UUID | 아니오 | FK→class_assignment | 사용한 라벨 이력 | P3,P5 |
| `dataset_snapshot_item.split` | enum | 아니오 | Ix(snapshot_id,split) | train/validation/test | P1 |
| `dataset_snapshot_item.item_hash` | char(64) | 아니오 | UK(snapshot_id,item_hash) | 입력·라벨 항목 고정 | P1 |
| `golden_set_version.golden_version_id` | UUID | 아니오 | PK | 불변 Golden 버전 | P1 |
| `golden_set_version.version_no` | int | 아니오 | UK | 증가 버전 | P1 |
| `golden_set_version.manifest_hash` | char(64) | 아니오 | UK | Golden manifest 해시 | P1 |
| `golden_set_version.state` | enum | 아니오 | Ix | candidate/approved/retired | P1 |
| `golden_set_version.approval_event_id` | UUID | 예 | FK→approval_event | 발행 승인 | P1 |
| `golden_set_item.golden_item_id` | UUID | 아니오 | PK | 평가 항목 | P1 |
| `golden_set_item.golden_version_id` | UUID | 아니오 | FK→golden_set_version | 상위 버전 | P1 |
| `golden_set_item.image_id` | UUID | 아니오 | FK→image_object | 평가 이미지 | P1 |
| `golden_set_item.assignment_id` | UUID | 아니오 | FK→class_assignment | 검증 라벨 | P1 |
| `golden_set_item.byte_hash` | char(64) | 아니오 | UK(golden_version_id,byte_hash) | 바이트 동일성 | P1 |
| `preprocess_contract.contract_id` | UUID | 아니오 | PK | 전처리 정의 버전 | P1 |
| `preprocess_contract.contract_version` | string(64) | 아니오 | UK | 스키마 버전 | P1 |
| `preprocess_contract.spec_json` | JSON | 아니오 |  | 색상, EXIF, 크기, 보간, 정규화 정의 | P1 |
| `preprocess_contract.spec_hash` | char(64) | 아니오 | UK | 정규 계약 해시 | P1 |
| `preprocess_contract.state` | enum | 아니오 |  | draft/frozen/deprecated | P1 |
| `model_meta.model_meta_id` | UUID | 아니오 | PK | 모델 메타 키 | P1 |
| `model_meta.artifact_hash` | char(64) | 아니오 | Ix | 소속 모델 파일 해시 | P1 |
| `model_meta.preprocess_contract_id` | UUID | 아니오 | FK→preprocess_contract | 동결 계약 참조 | P1 |
| `model_meta.preprocess_contract_hash` | char(64) | 아니오 |  | 아티팩트와 동봉한 계약 해시 | P1 |
| `model_meta.class_map_hash` | char(64) | 아니오 |  | 라벨 인덱스 순서 해시 | P1,P3 |
| `model_meta.runtime_requirements` | JSON | 아니오 |  | TFLite 입력·출력·연산자 요구 | P1 |

Golden Set은 스냅샷 TEST와 논리·수명주기 모두 분리한다. 평가에 사용한 각 바이트 해시와 라벨 버전을 고정한다. `preprocess_contract.spec_json`은 리사이즈 방식·목표 크기·색상 순서·EXIF 방향 적용·픽셀 범위/정규화·알파 처리·경계 규칙을 명시한다. `model_meta`에는 계약 전문 또는 정규화된 전문을 아티팩트 패키지에 동봉하고 DB의 계약 ID·해시와 대조한다. 계약 해시 불일치는 릴리스 차단이다. 골든 표본 최소 수와 클래스 변경 시 새 버전 발행 권한은 §6에 따른다.

### 3.3 학습·평가·릴리스·기기

| Entity.Field | Type | Nullable | Index/Key | 설명 | 연관 P-ID |
|---|---|---:|---|---|---|
| `training_run.run_id` | UUID | 아니오 | PK | 학습 실행 | P5,P8 |
| `training_run.cycle_id` | UUID | 예 | FK→auto_pretrain_cycle | 자동 사전학습 묶음 | P5 |
| `training_run.iteration_no` | int | 아니오 | Ix(cycle_id,iteration_no) | 반복 내 순번; 독립 실행은 1 | P5 |
| `training_run.snapshot_id` | UUID | 아니오 | FK→dataset_snapshot | 불변 학습 입력 | P5 |
| `training_run.config_version_id` | UUID | 아니오 | FK→dynamic_config_version | 동결 설정 | P2,P5 |
| `training_run.config_version_bound_at` | datetime | 아니오 | Ix | 설정 입력 고정 시각 | P2 |
| `training_run.parent_run_id` | UUID | 예 | FK→training_run | 자동 반복 계보 | P5 |
| `training_run.phase_statuses` | JSON | 아니오 |  | 2단계 결과 | P5 |
| `training_run.model_artifact_hash` | char(64) | 예 | Ix | 후보 파일 해시 | P1 |
| `training_run.status` | enum | 아니오 | Ix | queued/running/evaluated/failed | P8 |
| `auto_pretrain_cycle.cycle_id` | UUID | 아니오 | PK | 반복 사전학습 상위 실행 | P5 |
| `auto_pretrain_cycle.target_classes` | JSON<UUID[]> | 아니오 |  | 품질 목표 대상 클래스 | P5 |
| `auto_pretrain_cycle.max_iterations` | int | 아니오 |  | 반복 상한; 정책 설정값 | P5 |
| `auto_pretrain_cycle.termination_reason` | string(80) | 예 |  | 종료 사유 | P5 |
| `evaluation_run.evaluation_id` | UUID | 아니오 | PK | 평가 실행 ID | P1,P3,P4,P8 |
| `evaluation_run.training_run_id` | UUID | 아니오 | FK→training_run | 평가 대상 학습 실행 | P1,P8 |
| `evaluation_run.evaluation_type` | enum | 아니오 | Ix | golden/device/preprocess_contract/bleed/tflite_consistency | P1,P4 |
| `evaluation_run.status` | enum | 아니오 | Ix | queued/running/awaiting_device/succeeded/failed/timed_out | P8 |
| `evaluation_run.triggered_by` | string(80) | 아니오 |  | 자동 트리거 또는 사용자 | P8 |
| `evaluation_run.config_version_id` | UUID | 아니오 | FK→dynamic_config_version | 평가 설정 고정 | P2 |
| `evaluation_run.result_ref_hashes` | JSON<string[]> | 예 |  | 결과물 해시 참조 | P1,P3 |
| `evaluation_run.started_at` | datetime | 예 |  | 평가 시작 시각 | P8 |
| `evaluation_run.finished_at` | datetime | 예 |  | 종료 시각 | P8 |
| `config_version_propagation_sample.sample_id` | UUID | 아니오 | PK | 설정 반영 지연 측정 표본 | P2 |
| `config_version_propagation_sample.version_id` | UUID | 아니오 | FK→dynamic_config_version | 발행 설정 버전 | P2 |
| `config_version_propagation_sample.consumer_type` | enum | 아니오 | Ix | trainer/evaluation/ingest | P2 |
| `config_version_propagation_sample.bound_at` | datetime | 아니오 |  | consumer 바인딩 시각 | P2 |
| `config_version_propagation_sample.propagation_seconds` | decimal(12,3) | 아니오 |  | published_at부터 바인딩까지 초 | P2 |
| `label_change_impact_report.report_id` | UUID | 아니오 | PK | 라벨 변경 영향 결과 | P3,P4 |
| `label_change_impact_report.assignment_id` | UUID | 아니오 | FK→class_assignment | 신규 라벨 이력 | P3 |
| `label_change_impact_report.scope_hash` | char(64) | 아니오 |  | 조사 범위 해시 | P3 |
| `label_change_impact_report.affected_refs` | JSON | 아니오 |  | 영향 릴리스·평가·Golden 참조 | P3,P4 |
| `confusion_matrix_entry.entry_id` | UUID | 아니오 | PK | 정답·예측 쌍 집계행 | P3,P4,P7 |
| `confusion_matrix_entry.evaluation_id` | UUID | 아니오 | Ix | 특정 평가 실행 | P1,P3 |
| `confusion_matrix_entry.scope_type` | enum | 아니오 | Ix | snapshot/release/device/field | P3,P7 |
| `confusion_matrix_entry.scope_id` | UUID | 아니오 | Ix | 평가 대상 ID | P3,P7 |
| `confusion_matrix_entry.true_class_version_id` | UUID | 아니오 | FK→food_class_version | 정답 행 | P3 |
| `confusion_matrix_entry.predicted_class_version_id` | UUID | 아니오 | FK→food_class_version | 예측 열 | P3,P4 |
| `confusion_matrix_entry.count` | int64 | 아니오 |  | 집계 건수 | P3 |
| `confusion_matrix_entry.sample_ref_hash` | char(64) | 예 |  | 선택 드릴다운 목록 참조·해시 | P7 |
| `bleed_candidate.candidate_id` | UUID | 아니오 | PK | 수식 결과 | P4 |
| `bleed_candidate.evaluation_id` | UUID | 아니오 | FK 논리→evaluation | 근거 평가 | P4 |
| `bleed_candidate.class_version_id` | UUID | 아니오 | FK→food_class_version | 후보 클래스 | P4 |
| `bleed_candidate.formula_version` | string(64) | 아니오 |  | 수식 A 및 코드 버전 | P4 |
| `bleed_candidate.score_f` | decimal(8,6) | 아니오 |  | FP 전파율 Fᵢ | P4 |
| `bleed_candidate.contributing_classes` | JSON | 아니오 |  | 쌍별 기여 비율·분모 | P4 |
| `bleed_candidate.operator_decision` | enum | 아니오 |  | pending/keep/exclude/retest | P4 |
| `bleed_candidate.approval_event_id` | UUID | 예 | FK→approval_event | 판정 승인 | P4 |
| `device_certification_matrix.certification_id` | UUID | 아니오 | PK | 지원 기기 조합 식별 | P1 |
| `device_certification_matrix.device_model` | string(160) | 아니오 | Ix | 제조사 모델명 | P1 |
| `device_certification_matrix.os_name` | string(40) | 아니오 | Ix | Android/iOS | P1 |
| `device_certification_matrix.os_version_range` | string(80) | 아니오 |  | 인증 OS 범위 | P1 |
| `device_certification_matrix.runtime_version` | string(80) | 아니오 |  | TFLite/LiteRT 버전 | P1 |
| `device_certification_matrix.delegate` | enum | 아니오 | Ix | CPU/XNNPACK/GPU/NNAPI/CoreML 등 후보 | P1 |
| `device_certification_matrix.matrix_version` | int | 아니오 | UK(matrix_version,combination_hash) | 인증 매트릭스 버전 | P1 |
| `device_certification_matrix.state` | enum | 아니오 |  | proposed/certified/deprecated | P1 |
| `model_release.release_id` | UUID | 아니오 | PK | 릴리스 후보·활성 모델 | P1,P2,P4,P8 |
| `model_release.training_run_id` | UUID | 아니오 | FK→training_run | 출처 학습 | P1 |
| `model_release.golden_version_id` | UUID | 아니오 | FK→golden_set_version | 평가 기준 | P1 |
| `model_release.artifact_hash` | char(64) | 아니오 | UK | 모델 아티팩트 | P1 |
| `model_release.status` | enum | 아니오 | Ix | candidate/blocked/approved/active/revoked | P1,P8 |
| `release_meta.release_id` | UUID | 아니오 | PK, FK→model_release | 상세 메타 소유자 | P1 |
| `release_meta.preprocess_contract_hash` | char(64) | 아니오 |  | 계약 고정값 | P1 |
| `release_meta.label_map_hash` | char(64) | 아니오 |  | 클래스 순서 고정값 | P1,P3 |
| `release_meta.device_matrix_version` | int | 아니오 |  | 재현 평가한 기기 범위 | P1 |
| `release_meta.gate_flags` | JSON | 아니오 |  | 실패·예외·미측정 표시 | P1,P2 |
| `release_approval.release_approval_id` | UUID | 아니오 | PK | 릴리스 판단 상세 | P1,P4 |
| `release_approval.release_id` | UUID | 아니오 | FK→model_release | 대상 릴리스 | P1 |
| `release_approval.approval_event_id` | UUID | 아니오 | FK→approval_event | 불변 승인 증적 | P1,P4 |
| `release_approval.decision` | enum | 아니오 |  | approve/reject/exception | P1 |
| `release_approval.exception_scope` | JSON | 예 |  | 불일치 클래스와 범위 | P1,P2 |

혼동 행렬은 평가 전체 건수를 쌍별 집계로 영속한다. `scope_type/scope_id/evaluation_id/true_class/predicted_class`가 논리 복합 유일키다. 개인정보·드릴다운 권한이 허용된 경우 개별 항목 참조를 별도 보호 영역에 둔다. 릴리스 단위·snapshot 단위 집계는 동일 원시 평가 결과에서 만들되 서로 다른 scope로 구분한다.

### 3.4 현장 피드백·설정·승인·원장·리포트

| Entity.Field | Type | Nullable | Index/Key | 설명 | 연관 P-ID |
|---|---|---:|---|---|---|
| `field_feedback_event.event_id` | UUID | 아니오 | PK | 단말 제출 이벤트 | P1,P6 |
| `field_feedback_event.release_id` | UUID | 아니오 | FK→model_release | 추론 모델 | P1 |
| `field_feedback_event.installation_token_hash` | char(64) | 아니오 | Ix | 설치별 임의 토큰 해시 | P1 |
| `field_feedback_event.device_certification_id` | UUID | 아니오 | FK→device_certification_matrix | 실행 조합 | P1 |
| `field_feedback_event.contract_hash` | char(64) | 아니오 | Ix | 단말 전처리 계약 | P1 |
| `field_feedback_event.golden_item_id` | UUID | 예 | FK→golden_set_item | 재현 입력인 경우 | P1 |
| `field_feedback_event.input_sha256` | char(64) | 아니오 | Ix | 입력 바이트 지문 | P1 |
| `field_feedback_event.predicted_class_version_id` | UUID | 아니오 | FK→food_class_version | 단말 예측 | P1,P3 |
| `field_feedback_event.score_vector` | JSON<float[]> | 아니오 |  | 라벨맵 순서 점수 | P1 |
| `field_feedback_event.self_label_version_id` | UUID | 예 | FK→food_class_version | 사용자 1차 라벨 | P1 |
| `field_feedback_event.object_key` | string(512) | 예 |  | 원본 이미지 저장 키; 삭제 후 NULL | P1,P6 |
| `field_feedback_event.retention_state` | enum | 아니오 | Ix | held/deletion_pending/deleted/retained | P1 |
| `field_feedback_event.tombstone_ref` | UUID | 예 | FK→field_feedback_tombstone | 바이너리 삭제 증적 | P1,P6 |
| `field_feedback_tombstone.tombstone_id` | UUID | 아니오 | PK | 삭제 증적 키 | P1,P6 |
| `field_feedback_tombstone.original_object_key_hash` | char(64) | 아니오 |  | 삭제 객체 키 해시 | P1,P6 |
| `field_feedback_tombstone.deleted_at` | datetime | 아니오 | Ix | 삭제 완료 시각 | P1 |
| `field_feedback_tombstone.deleted_by` | UUID | 아니오 |  | 삭제 주체 | P1 |
| `field_feedback_tombstone.legal_basis_ref` | string(256) | 예 |  | 삭제 근거 참조 | P1 |
| `field_feedback_tombstone.backup_purged_at` | datetime | 예 |  | 백업 삭제 확인 시각 | P1 |
| `field_feedback_verification.verification_id` | UUID | 아니오 | PK | 블라인드 검증 레코드 | P1 |
| `field_feedback_verification.event_id` | UUID | 아니오 | FK→field_feedback_event | 원본 이벤트 | P1 |
| `field_feedback_verification.verifier_id` | UUID | 아니오 | Ix | 검증 주체 | P1 |
| `field_feedback_verification.verified_class_version_id` | UUID | 예 | FK→food_class_version | 확인 라벨 | P1 |
| `field_feedback_verification.decision` | enum | 아니오 |  | agree/disagree/unreadable/disputed | P1 |
| `field_feedback_verification.blinded` | bool | 아니오 |  | 예측·self-label 숨김 확인 | P1 |
| `dynamic_config_entry.entry_id` | UUID | 아니오 | PK | 설정 키 현재/이력 항목 | P2,P8 |
| `dynamic_config_entry.namespace` | string(100) | 아니오 | Ix | 예: release, bleed, pretrain | P2 |
| `dynamic_config_entry.key` | string(160) | 아니오 | UK(namespace,key,version_id) | 이름공간 키 | P2 |
| `dynamic_config_entry.value_json` | JSON | 아니오 |  | 형식 검증 값 | P2 |
| `dynamic_config_entry.type` | enum | 아니오 |  | bool/int/float/string/object/array | P2 |
| `dynamic_config_entry.version_id` | UUID | 아니오 | FK→dynamic_config_version | 발행 버전 | P2 |
| `dynamic_config_version.version_id` | UUID | 아니오 | PK | 이름공간 버전 | P2 |
| `dynamic_config_version.namespace` | string(100) | 아니오 | UK(namespace,version_no) | 원자 발행 범위 | P2 |
| `dynamic_config_version.version_no` | int64 | 아니오 |  | 증가 순번 | P2 |
| `dynamic_config_version.base_version_id` | UUID | 예 | FK→dynamic_config_version | 수정 기준 버전 | P2 |
| `dynamic_config_version.state` | enum | 아니오 | Ix | draft/published/rolled_back | P2 |
| `dynamic_config_version.content_hash` | char(64) | 아니오 |  | 전체 namespace 해시 | P2 |
| `approval_event.approval_event_id` | UUID | 아니오 | PK | 공통 승인 이벤트 | P2,P4,P6,P8 |
| `approval_event.approval_type` | enum | 아니오 | Ix | release/class/golden/isolation/config/report/exception | P2,P4,P6 |
| `approval_event.subject_type` | string(80) | 아니오 | Ix | 승인 대상 유형 | P2,P4 |
| `approval_event.subject_id` | UUID | 아니오 | Ix | 대상 식별자 | P2,P4 |
| `approval_event.actor_id` | UUID | 아니오 | Ix | 승인자 | 공통 |
| `approval_event.decision` | enum | 아니오 |  | approve/reject/revoke | 공통 |
| `approval_event.reason` | text | 아니오 |  | 근거·사유 | 공통 |
| `approval_event.evidence_refs` | JSON<{hash, object_key, kind}[]> | 아니오 |  | 근거 해시·저장 키·자료 종류 | 공통 |
| `pipeline_run_ledger.ledger_id` | UUID | 아니오 | PK | 상태 전이 이력 | P8 |
| `pipeline_run_ledger.run_id` | UUID | 아니오 | Ix | 파이프라인 실행 | P8 |
| `pipeline_run_ledger.entity_type` | enum | 아니오 |  | 단계 객체 | P8 |
| `pipeline_run_ledger.entity_id` | UUID | 아니오 | Ix | 대상 객체 | P8 |
| `pipeline_run_ledger.from_state` | string(60) | 예 |  | 이전 상태 | P8 |
| `pipeline_run_ledger.to_state` | string(60) | 아니오 | Ix | 다음 상태 | P8 |
| `pipeline_run_ledger.actor_type` | enum | 아니오 |  | user/service/system | P8 |
| `pipeline_run_ledger.idempotency_key` | string(160) | 예 | UK(run_id,idempotency_key) | 중복 요청 방지 | P8 |
| `pipeline_run_ledger.approval_event_id` | UUID | 예 | FK→approval_event | 전이 승인 근거 | P8 |
| `quarterly_report.report_id` | UUID | 아니오 | PK | 분기 품질 보고서 | 공통 |
| `quarterly_report.period_start` | date | 아니오 | UK(period_start,period_end,scope_hash) | 보고 기간 시작 | 공통 |
| `quarterly_report.period_end` | date | 아니오 |  | 보고 기간 끝 | 공통 |
| `quarterly_report.scope_hash` | char(64) | 아니오 |  | 모집단·릴리스·기기 범위 | 공통 |
| `quarterly_report.schema_version` | string(40) | 아니오 |  | 보고 스키마 버전 | 공통 |
| `quarterly_report.metric_payload` | JSON | 아니오 |  | 필수 항목과 값/분모 | P1,P3,P4,P5 |
| `quarterly_report.missingness` | JSON | 아니오 |  | 미측정 항목과 사유 | 공통 |
| `quarterly_report.recipient_role` | string(80) | 아니오 |  | 수용 권한 역할 | 공통 |
| `quarterly_report.approval_event_id` | UUID | 예 | FK→approval_event | 검토·수용 이벤트 | 공통 |

동적 설정은 이름공간 안의 모든 키를 한 버전에 묶는다. 변경 요청은 기준 버전(`base_version_id`)을 제시하며 현재 버전과 다르면 충돌로 거부하고 두 편집안을 병합하지 않는다. 롤백은 과거 값을 새 버전으로 재발행하는 방식이며 버전 번호를 되돌리지 않는다. MySQL의 트랜잭션과 고유 제약으로 발행을 원자화한다. [MySQL 8.4 Reference Manual, Transactions](https://dev.mysql.com/doc/refman/8.4/en/commit.html) - 확인일: 2026-11-29. 동시 잠금 세부와 격리 수준은 구현 DB 버전을 확인해 `[Phase 3에서 확정]`한다.

분기 품질 보고 스키마는 최소 다섯 항목을 버전 고정한다: (1) Golden 및 Lab–Field 격차 지표와 분모, (2) 디바이스·OS·delegate별 재현 결과 및 미측정 사유, (3) 클래스별 정밀도·재현율·F1 및 혼동/Bleed 후보, (4) 현장 피드백·self-label과 블라인드 검증의 합의/불일치 수, (5) 사전학습 반복 변화와 격리·재사용·후속 조치 상태. 수용자는 `quality_owner` 역할로 제한하고 읽기·수용·반려 권한을 분리한다. 보고 생성 시점의 데이터 버전과 쿼리 범위 해시를 고정한다. 분기 수용 기한은 Phase 1의 운영 목표를 따르며, 값이 없으면 0 대신 `미측정`과 사유를 쓴다.

### 3.5 관계 요약 및 키 방향

- `food_class` 1→N `food_class_version`; `class_assignment`는 `image_object`와 특정 `food_class_version`을 FK로 참조한다. 변경은 새 버전과 assignment를 만든다.
- `dataset_snapshot` 1→N `dataset_snapshot_item`; 항목은 이미지와 할당 이력을 참조한다. `training_run`은 snapshot과 config 버전에 FK를 둔다.
- `golden_set_version` 1→N `golden_set_item`; Golden 항목은 이미지와 검증 assignment를 참조한다. 릴리스는 평가한 Golden 버전을 FK로 고정한다.
- `preprocess_contract`는 snapshot, model metadata, release metadata에서 참조한다. 아티팩트는 별도 파일 해시와 계약 해시를 동봉한다.
- `training_run` 1→N 평가 실행 및 confusion 집계, bleed 후보; `model_release`는 training run에서 파생된다. 승인 이벤트는 도메인 승인 레코드가 공통 FK로 참조한다.
- field event는 릴리스·인증 조합·선택 Golden 항목을 참조한다. 검증은 이벤트를 FK로 참조하고, 검증 완료 자료만 별도 편입 작업을 거친다.
- `dynamic_config_version` 1→N 설정 항목; snapshot/run은 실행 당시 버전 FK를 고정한다. 원장 레코드는 상태 객체·승인 이벤트를 연결한다.

## 4. Evaluation Engine

평가 엔진은 학습이나 운영자의 승인 권한과 분리된 증거 생산 서브시스템이다. 입력 객체·버전 해시를 먼저 고정하고, 계산 결과가 누락되거나 표본이 부족하면 낮은 점수 또는 0으로 채우지 않고 `미측정`을 산출한다. 운영 API는 결과를 Release Gate와 보고로 연결한다.

### 4.1 Golden Set 평가 러너

**입력 인터페이스**: `evaluate_golden(artifact_ref, golden_version_id, preprocess_contract_hash, label_map_hash, runtime_profile)`; 출력은 `evaluation_id`, 집계 지표, 클래스별 표본수·정밀도·재현율·F1·신뢰구간, confusion 행렬 참조, 누락/제외 목록, 실행 환경 해시다. Golden 이미지 바이트와 정답은 버전 발행 시점에서 고정되어야 한다.

모듈 경계는 `GoldenManifestReader`가 바이트·라벨을 읽고, `PreprocessContractRunner`가 계약을 실행하며, `InferenceAdapter`가 서버 Keras/TFLite 추론 인터페이스를 통일하고, `MetricAggregator`가 지표를 만들고, `EvaluationPersister`가 원장 및 행렬을 저장하는 형태로 둔다. 표준 라이브러리 알고리즘의 지표 계산은 scikit-learn 정의와 일치시킨다. 정밀도·재현율의 0분모 정책과 신뢰구간 방법은 Phase 1에서 확정하지 않았으므로 `[Cycle 2 쟁점]`; 결과에는 표본 분모와 계산 방법을 항상 기록한다. 공식 행렬 축 정의: [scikit-learn Confusion Matrix](https://scikit-learn.org/stable/modules/model_evaluation.html#confusion-matrix) - 확인일: 2026-11-29.

Top-1은 최고 점수 클래스가 정답인 비율, Top-3는 상위 세 점수 집합에 정답이 포함된 비율로 계산한다. 클래스별 지표와 전체 지표를 동시에 보고하며, Macro/weighted 평균만으로 낮은 표본 클래스의 실패를 숨기지 않는다. Golden 최소 표본 수가 확정되기 전까지 클래스별 신뢰구간은 분모와 함께 표시하고 “통과” 판정에 필요한 최소 표본 규칙은 `[Cycle 2 쟁점]`이다.

### 4.2 Confusion Matrix 영속화 및 조회

평가의 모든 정답·예측 쌍은 `(evaluation_id, true_class_version_id, predicted_class_version_id)`별 건수로 `confusion_matrix_entry`에 기록한다. 누락 추론은 별도 `no_prediction` 범주 또는 누락 메트릭으로 보존하며 정상 클래스 예측으로 위조하지 않는다. 집계 뷰는 평가 ID에서 snapshot·release·device scope로 조회한다. 릴리스 비교는 Golden 버전과 클래스맵 해시가 같은 실행만 비교한다.

문제 이미지 목록은 요약 행렬과 다른 접근 통제 경로다. 평가 과정이 만든 이미지 ID·예측·정답·점수 참조는 제한된 상세 인덱스에 저장하고, 관리자 API는 클래스 쌍·릴리스·방향을 필터로 받는다. 현장 이미지의 개인 정보 관련 필드는 권한과 보존 상태 확인 후에만 반환한다. 행렬은 학습 TEST, Golden, 기기 재현, field feedback을 `scope_type`으로 분리한다. 현장 표본을 Golden 점수에 자동 합산하지 않는다.

### 4.3 Bleed-Class 자동 탐지

Phase 1의 수식 A를 그대로 구현한다. 행은 실제 클래스, 열은 예측 클래스이며 `Cᵢⱼ`가 실제 i를 예측 j로 분류한 수다. 후보 클래스 i의 FP 전파율은 `Fᵢ = Σₖ≠ᵢ Cₖᵢ / Σₖ≠ᵢΣⱼ Cₖⱼ`다. 클래스 k에서 i로 들어오는 쌍 비율은 `Cₖᵢ / supportₖ`다. `Fᵢ ≥ τF`이고 서로 다른 기여 클래스가 2개 이상 각각 `Cₖᵢ/supportₖ ≥ τpair`이면 후보로 저장한다. `τF=0.20`, `τpair=0.10`은 Phase 1 운영 시작 제안값이며 표준값이 아니다. 두 임계값은 해당 릴리스 실행 시 `config-registry` 버전으로 주입하고 평가 결과에 버전과 실제 수를 저장한다. 표본 지원 미달이면 판정 보류다. [Phase 1 재작성본 §5; AGENTS.md §8]

출력은 `bleed_candidate`에 점수 Fᵢ, 유입 클래스별 분자·분모, 임계 버전, Golden 평가 ID, 표본 부족 플래그와 운영자 판정 상태를 기록한다. 자동 제외는 하지 않는다. 후보를 release에서 제외하려면 명시적 운영자 결정과 `approval_event`가 필요하며 라벨맵·클래스 커버리지 재검사를 다시 실행한다. 수식 B는 반사실 재학습 비용과 별도 검증이 필요하므로 기본 릴리스 판정식이 아니다. Phase 1에 따른 데이터 기반 병렬 검토 트리거는 분기 블라인드 검증에서 A 후보 중 비-Bleed가 60% 이상이고 분모가 10개 이상인 경우다. 이 값도 검토 시작 기준이지 자동 정책 변경은 아니다. 수식 민감도 분석과 최종 임계값은 Cycle 2 또는 Phase 3 전 검증에서 확정한다.

### 4.4 기기 런타임 재현 평가

`device_certification_matrix`는 기기 모델·OS 범위·앱 버전·TFLite 런타임·delegate 조합을 하나의 인증 조합으로 버전화한다. 행렬은 지원 목록만 제공하고 모든 기기를 자동 지원으로 간주하지 않는다. 초기 인증 대상 모델과 delegate 목록은 `[Cycle 2 쟁점]`이다. 입력 축·출력 형상·데이터 형식·실행 상태를 기록하고, 미지원·위임 불가 delegate는 CPU로 조용히 대체하지 않고 실제 실행 delegate를 결과로 남긴다.

feeder 테스트 모드는 릴리스가 제공하는 Golden item의 동일 바이트를 모델 계약으로 전처리해 추론하고 `{golden_item_id, release_id, contract_hash, device_certification_id, predicted_class, score_vector, latency_ms, runtime_version, actual_delegate}`를 보낸다. 서버 기준 결과와 Golden 정답·예측을 비교한다. 디바이스별 일치율, Top-1 및 클래스별 오차를 산출하고, 전처리 해시가 다르면 정확도 통계에 합치지 않고 계약 불일치로 기록한다. 단말이 원본 이미지를 전송하지 않아도 Golden 재현은 가능하도록 Golden 바이트를 서명·수명 제한 다운로드로 제공한다. 실제 현장 촬영은 동의·보존 메타가 붙은 선택 제출이다.

### 4.5 전처리 계약 적합성 검사기 및 릴리스 차단

계약 검사는 3층으로 실행한다. (1) 빌드에서 서버 전처리 구현과 계약 명세 필드의 일치 검사, (2) 경계 벡터(회전 EXIF, RGB/BGR, 알파, 크기 경계, 픽셀 최소·최대)를 계약 기준 출력과 비교, (3) feeder 기기 재현으로 실제 앱 경로와 서버 Golden 입력 경로 비교. 허용오차는 연산 정밀도·delegate 차이를 구분해 계약 버전별 명시값으로 저장하며, 임의 공통값은 두지 않는다(`[Cycle 2 쟁점]`). 비결정적 delegate의 수치 오차와 라벨 불일치 허용은 별도 측정으로 정한다.

불일치 시 `preprocess_mismatch` gate flag, 양측 계약 해시·경계 벡터 ID·차이값을 기록하고 릴리스 활성화를 차단한다. 예외 승인은 코드 경계 계약 실패를 우회하지 못한다. 임시 예외가 가능한 것은 특정 인증 기기 조합의 수치 차이처럼 Golden 점수·라벨맵을 훼손하지 않는 항목에 한하며, 정해진 데이터 근거·범위·만료·대체 지원범위와 승인 이벤트를 갖춰야 한다. 아티팩트 내부 `model_meta.preprocess_contract_hash`, 외부 release meta, feeder 보고 해시가 모두 일치해야 한다.

### 4.6 분기 품질 보고서 생성기

생성기는 `field_feedback_store`의 검증 이벤트, `confusion_matrix_entry`의 Golden·release·device 집계, `pipeline_run_ledger`의 실행·반복 이력, `bleed_candidate`, config 버전을 읽어 `quarterly_report`의 정형 JSON을 만든다. 필수 5종은 §3.4에 명시했다. 모든 지표는 기간, 모집단, 데이터/모델/config 버전, 분모와 제외 기준을 포함한다. 값이 없으면 `null`과 `missing_reason`을 내며 0으로 대체하지 않는다. 보고서 생성 시 데이터 집합 범위 해시를 고정한다.

수용자는 어드민의 `quality_owner` 역할 보유자다. 작성·검토·수용은 별도 상태이며 수용 또는 반려는 `approval_event`로 남긴다. Phase 1에서 정한 7일 이내 검토 목표를 적용하되, 기한 초과는 자동 수용이 아니라 `overdue` 상태다. 권한 세부는 §6에서 분리한다.

### 4.7 TFLite 변환 검증 — Float32

기존 Keras→TFLite Float32 변환을 유지한다. 변환 전후 동일 Golden bytes·동일 계약 전처리 결과를 넣어 Keras와 TFLite 서버 런타임 예측을 비교하고, 점수 오차·Top-1 agreement·클래스별 결과를 기록한다. 그리고 인증 기기의 실제 런타임 결과를 보강 축으로 실행한다. 변환 검증은 P1 Lab→Field 계측의 한 부분이지 격차의 원인을 양자화로 가정하는 검사가 아니다. 이번 범위에서 INT8/PTQ 전환을 설계하지 않는다. 기존 v3 변환 형식과 평가는 `reference/healthpiard-lfm.v3/server/lfm-server/app/trainer/export.py:22-38,43-72`를 기준선으로 한다. LiteRT 문서는 런타임·변환 개념 참조: [LiteRT Documentation](https://ai.google.dev/edge/litert) - 확인일: 2026-11-29.

### 4.8 평가 오케스트레이션·측정 보강 (검토 번호: 필수-1, 필수-2, 필수-3, 권장-2, 권장-3 반영)

평가 작업은 `evaluation_run`으로 관리한다. 필드는 `{evaluation_id, training_run_id, release_id|null, evaluation_type, triggered_by, status, started_at, finished_at, result_ref_hashes[], config_version_id, error_code}`이며 `evaluation_type`은 `golden`, `device`, `preprocess_contract`, `bleed`, `tflite_consistency` 중 하나다. 입력 참조와 설정 버전은 생성 시 고정한다. 같은 학습 실행·평가 유형·Golden 버전·설정 버전의 중복 요청은 기존 평가를 반환한다.

트리거 순서는 다음과 같다. (1) `training_run.succeeded`에서 Golden, TFLite 일관성, 전처리 계약 평가를 생성한다. 이 세 작업은 독립 입력을 사용하므로 병렬 실행할 수 있다. (2) Golden 평가 성공 후 해당 행렬을 입력으로 Bleed 평가를 생성한다. (3) 기기 재현 평가는 feeder 작업 발행 후 비동기 응답을 기다리며 `queued/running/awaiting_device/succeeded/failed/timed_out` 상태를 갖는다. (4) 릴리스 빌드는 모든 필수 평가의 성공 또는 명시된 비대상 사유가 기록된 뒤에만 gate 판정을 요청할 수 있다. 누락·실패·미완료 평가는 통과로 간주하지 않는다. 재시도는 같은 평가의 시도 이력으로 남기고 입력 참조를 바꾸려면 새 평가 ID를 발급한다.

`release_meta.gate_flags.evaluation_completeness_failed`는 필수 평가가 없거나 실패했을 때 참이다. `device_agreement_below_threshold`는 인증 조합별 일치율 중 하나라도 Phase 1 초기 목표 95% 미만이면 참이며, 각 조합의 수치·분모·매트릭스 버전은 `device_results`에 저장한다. 이 초기 목표는 출처 `docs/agents/phase1-기능목표/cycle-01/03_재작성_codex.md` P1 지표이며 실측 조정은 `[Cycle 2 쟁점]`이다. 평가 완전성 실패와 전처리 계약 해시는 예외 승인으로 우회할 수 없다. (검토 번호: 필수-1, 권장-3 반영)

설정 반영 p95는 각 소비자가 설정 버전을 실제 작업 입력으로 고정한 시각과 해당 버전 발행 시각의 차이를 표본으로 수집한다. `training_run.config_version_bound_at`은 trainer 바인딩 시각이며 공통 표본은 `config_version_propagation_sample {sample_id, version_id, consumer_type, consumer_run_id, bound_at, published_at, propagation_seconds}`로 기록한다. 분기 보고는 표본 수, p50/p95, 기간, consumer 유형 및 미측정 사유를 함께 기록한다. p95 목표 ≤60초의 출처는 Phase 1 취합본 §4.2이며 플랫폼 실측치는 아직 없다. (검토 번호: 필수-2 반영)

자동 반복 계보는 `auto_pretrain_cycle {cycle_id, target_classes, quality_target, max_iterations, started_at, finished_at, termination_reason}`로 묶는다. `training_run`에는 nullable `cycle_id`와 `iteration_no`를 둔다. cycle 안에서는 1부터 증가하고 독립 실행은 cycle 없음, 반복 1이다. `isolation_set_hash`와 Golden 측정값을 반복마다 남겨 반복 안정화 지표를 직접 조회할 수 있게 한다. (검토 번호: 권장-2 반영)

### 4.9 라벨 변경 영향 및 집계 동결 (검토 번호: 필수-3, 필수-4 반영)

스냅샷 시각 `t`에서 유효 assignment는 `valid_from <= t AND (valid_to IS NULL OR t < valid_to)`인 레코드다. 각 이미지당 정확히 하나여야 하며 없거나 겹치면 스냅샷 생성은 `blocked`다. `dataset_snapshot_item.assignment_id`는 선택된 이력을 고정하므로 이후 라벨 변경이 과거 평가를 소급 수정하지 않는다. 이는 §3.1의 `class_assignment` 및 §3.2의 FK 정의와 함께 적용한다.

새 assignment 발행 시 영향 분석기가 활성 `model_release` 및 미종료 `evaluation_run`을 찾아 `label_change_impact_report`를 생성한다. 보고서에는 변경 전후 assignment 참조, 영향받는 이미지·Golden 항목 수, 릴리스·평가 ID, 재평가 권고, 범위 해시와 생성 시각을 기록한다. 보고 생성만으로 live 릴리스나 기존 행렬을 변경하지 않는다. 분기 보고서에는 해당 기간 라벨 변경 영향 보고 건수와 미처리 건을 싣는다. 영향 분석 책임 컴포넌트는 processing-worker와 evaluation-engine이며, §2.3 처리 흐름에서 호출한다.

현장 이미지 삭제 때는 `field_feedback_event.object_key=NULL`, `retention_state=deleted`, `tombstone_ref` 연결을 사용한다. `field_feedback_tombstone`은 `{tombstone_id, original_object_key_hash, deleted_at, deleted_by, legal_basis_ref, consent_withdrawal_ref, backup_purged_at}`를 보존한다. 원래 객체 키나 바이너리를 tombstone에 복사하지 않는다. 정책상 필요한 식별 증거 범위 및 백업 제거 기한은 `[Phase 3에서 확정]`이다. 삭제 이후에도 이미 발행한 `confusion_matrix_entry`와 `quarterly_report.metric_payload`는 당시 수치 및 모집단 범위 해시로 동결하고 재계산하지 않는다. 보고서에는 그 모집단 중 삭제 처리된 표본 수를 별도 주석으로 표시한다. 집계 불변 원칙은 당시 수치의 재현성과 바이너리 삭제 처리를 분리한다. (검토 번호: 필수-4 반영)

승인 이벤트의 증거 표현은 기존 `evidence_hashes`를 `evidence_refs: JSON<{hash, object_key, kind}[]>`로 확장한다. `kind` 예시는 `confusion_matrix_snapshot`, `evaluation_result_json`, `release_artifact`, `field_feedback_batch`다. 객체 키 접근은 별도 권한 확인을 거치며, 접근 경로가 없는 경우에도 해시는 증거 식별자로 남는다. (검토 번호: 참고-1 반영)

### 4.10 Feeder Golden 표본 제공 제한 (검토 번호: 참고-2 반영)

테스트 세션은 Golden 전체가 아니라 인증 기기 조합에 대해 샘플링된 subset을 받는다. 서버는 세션 ID, 추출된 Golden 항목 ID, 추출 정책 버전, 응답 완료 여부를 기록하고, 동일 세션에서 중복 배포하지 않는다. 세션 간 표본이 일부 겹칠 수 있으며 무작위 추출 알고리즘, subset 비율, 세션당 최대 건수는 보안·측정 가능성을 함께 검토해 `[Cycle 2 쟁점]`으로 둔다. 표본 제한은 실제 기기 런타임 재현을 유지하면서 단일 세션의 전체 Golden 노출을 줄이는 운영 제안이다. 효과를 검증하기 전까지 보안 보장 수치로 표현하지 않는다.

## 5. Requirement Traceability Matrix

| P-ID | 아키텍처 컴포넌트 (§1) | 스키마 엔티티 (§3) | Evaluation Engine 모듈 (§4) |
|---|---|---|---|
| **P1** Lab→Field 격차 | feeder, ingest-api, evaluation-engine, release-builder, field-feedback-store, object-storage | `golden_set_version/item`, `preprocess_contract`, `model_meta`, `device_certification_matrix`, `field_feedback_event/verification`, `model_release/release_meta` | Golden Set 러너, 혼동 행렬, 기기 런타임 재현, 계약 적합성 검사기, Float32 Keras↔TFLite 검증 |
| **P2** 런타임 품질 기준 | config-registry, admin-api, admin-web, approval-ledger | `dynamic_config_entry/version`, `food_class_version`, `model_release`, `approval_event` | config 버전 주입, 클래스별 Golden 지표 Gate, 분모/미측정 처리 |
| **P3** 클래스 간섭 | evaluation-engine, processing-worker, admin-api/admin-web | `confusion_matrix_entry`, `class_assignment`, `food_class_version`, `training_run` | 행렬 영속·클래스별 정밀도/재현율/F1·문제 이미지 조회 |
| **P4** Bleed 후보·제외 | evaluation-engine, release-builder, admin-api, approval-ledger | `bleed_candidate`, `confusion_matrix_entry`, `release_approval`, `approval_event` | 수식 A 후보 산출, 표본 부족 표시, 운영자 승인 뒤에만 라벨맵 제외 |
| **P5** 배치 사전학습·정화 루프 | ingest-api, processing-worker, snapshot-service, trainer, config-registry | `image_object`, `image_quality`, `dataset_snapshot/item`, `training_run`, `pipeline_run_ledger` | 품질 gate, 반복 궤적 지표, Golden 평가로 자동 회귀 종료 판단 |
| **P6** 격리·재사용 관리 | processing-worker, isolation-repository, object-storage, admin-api | `isolation_image`, `isolation_access_control`, `approval_event`, `class_assignment` | 격리 데이터의 별도 검증·재사용 후보 범위 검사 |
| **P7** 간섭 시각화·문제 이미지 | evaluation-engine, admin-api, admin-web, field-feedback-store | `confusion_matrix_entry`, `bleed_candidate`, `field_feedback_event/verification` | 집계 행렬, 클래스 방향 필터, 제한된 샘플 드릴다운 |
| **P8** 표준 파이프라인·운영 UI | 모든 단계 컴포넌트, admin-api/admin-web, config-registry | 모든 단계 상태 엔티티, `pipeline_run_ledger`, `approval_event`, `quarterly_report` | 단계별 상태·평가 Gate·보고 생성 및 감사 가능한 전이 |

## 6. 이관 쟁점 해결

### 6.1 Golden Set 최소 표본 수와 클래스 변경 승인

- **쟁점 요약**: Golden Set이 불변이어도 클래스별 표본이 너무 적으면 정밀도·재현율과 Bleed 결정을 신뢰하기 어렵다. 클래스 추가·삭제·병합은 Golden 라벨맵과 기존 릴리스 비교를 바꾼다.
- **본 아키텍처의 해결 방식**: `golden_set_version/item`을 snapshot TEST와 완전히 분리한다. 발행된 버전은 수정하지 않고 새 버전만 추가한다. 클래스 변경은 `food_class_version`에 새 이력으로 만들고 `approval_event`를 연결한다. 새 클래스가 기존 Golden에 없으면 기존 Golden 버전은 그대로 유효하되 해당 클래스 포함 평가의 `coverage_mismatch/insufficient_support`를 표시한다. 새 Golden 버전 발행은 데이터 커버리지 요약·바이트 해시·라벨 검증 내역을 첨부한 `golden_set` 승인 권한자가 수행한다. 클래스 신설·병합·은퇴와 Golden 라벨 확장도 권한 분리하여 승인 원장에 남긴다.
- **남은 세부**: 클래스별 최소 표본수, 불균형 클래스의 표본 배분, 신뢰구간 기준, 클래스 변경 승인 역할의 실제 사용자 그룹 매핑은 `[Cycle 2 쟁점]`. 충분한 표본이 없는 클래스는 수치 통과로 간주하지 않고 미측정/표본 부족으로 표시한다.

### 6.2 디바이스 인증 매트릭스와 delegate 목록

- **쟁점 요약**: 기기 모델·OS·런타임·가속 delegate 조합이 달라 서버 결과를 실제 현장 결과로 대신할 수 없다.
- **본 아키텍처의 해결 방식**: 조합을 `device_certification_matrix` 버전으로 관리하고, 인증 조합만 P1 기기 평가의 모집단에 넣는다. feeder는 실제 실행 delegate와 버전을 보고한다. 인증되지 않은 조합 결과는 별도 관측은 가능하나 인증 통과율 분모에 섞지 않는다. release meta는 사용한 매트릭스 버전을 고정한다.
- **남은 세부**: 초기 기기·OS 범위, 최소 지원 OS, CPU/XNNPACK/GPU/NNAPI 및 iOS delegate 지원 여부, 인증 주기와 기기 실물 확보 절차는 `[Cycle 2 쟁점]`; 실제 delegate 명칭은 대상 LiteRT/Flutter 플러그인 지원표로 확정한다.

### 6.3 현장 이미지 보존·동의·삭제 정책을 수용할 저장 모델

- **쟁점 요약**: 법률 문구·보존 기간은 설계 범위 밖이나, 저장 구조가 향후 동의 철회·삭제·보존 구분을 막아서는 안 된다.
- **본 아키텍처의 해결 방식**: 현장 원본은 학습 데이터와 분리된 `objects/field-feedback/` 루트와 DB 메타로 저장한다. `field_feedback_event.retention_state`, `consent_ref`, 출처·목적·보존 분류, 객체 키를 두고 보존, 삭제 대기, 삭제 완료 상태를 원장에 남긴다. 이미지 삭제 시 이벤트·평가 통계의 익명화/유지 여부를 분리할 수 있게 바이너리와 집계 결과를 분리 저장한다. 객체 버전·해시와 삭제 tombstone을 기록해 백업·캐시 포함 삭제 작업을 추적한다. 실제 법적 제거 요청이 오면 관련 격리 복제·snapshot 참조도 검색 가능해야 한다.
- **남은 세부**: 동의 문구·법적 근거·보존 기간·삭제 기한·익명 통계의 보존 가능성은 법무가 정하며 Out of Scope다. 객체 저장소의 물리 삭제·백업 만료·전파 순서는 `[Phase 3에서 확정]`하되 정책이 정해지기 전부터 상태 필드를 제거하지 않는다.

### 6.4 격리 데이터 재사용 접근 통제

- **쟁점 요약**: 격리 이미지는 오라벨·민감한 현장 자료일 수 있어 일반 학습 입력처럼 열람·복사하면 안 된다.
- **본 아키텍처의 해결 방식**: `isolation-repository` 기본 거부. 접근 요청은 특정 `purpose`, 이미지 또는 범위 해시, 사용자/서비스 주체, 만료 시각, 승인 이벤트를 가진다. 조회·다운로드와 재사용은 별도 권한이며 모든 접근은 감사 기록을 남긴다. `snapshot-service`는 승인 ID가 없는 격리 이미지 편입을 거부한다. 재사용 시 원본 isolation ID와 새 snapshot item을 계보로 연결하고 자동 복귀는 금지한다.
- **남은 세부**: 역할 이름과 실제 권한 매핑, 접근 승인자 분리, presigned 링크 수명, 대량 추출 제한과 운영 감사 알림은 `[Phase 3에서 확정]`한다.

### 6.5 Dynamic Config 저장소 격리와 동시 수정 충돌

- **쟁점 요약**: 품질 기준이 v3처럼 DB·환경 변수·UI에 분산되면 실행마다 정책 출처가 불명확해진다. 두 운영자가 동시에 수정하면 덮어쓰기 위험도 있다.
- **본 아키텍처의 해결 방식**: `config-registry`를 단일 런타임 원장으로 두고 이름공간 단위 전체 설정을 단일 MySQL 트랜잭션으로 발행한다. 각 변경은 기준 버전을 비교하는 낙관적 잠금을 사용한다. 기준 버전이 최신과 다르면 전체 namespace 발행을 거부하고 사용자가 재기반화하게 한다. 롤백도 새 버전 발행이며 학습·평가·릴리스는 실행 당시 config ID를 고정한다. 권한 namespace 분리는 `release`, `bleed`, `pretrain`, `ingest`, `report`로 제안하며 실제 사용자 격리는 DB 행 권한이 아니라 admin-api 역할 검사와 감사로 시행한다.
- **남은 세부**: MySQL 격리 수준·잠금 충돌 오류 형식·캐시 무효화/반영 시간, 키별 타입·범위·기본값 전체 카탈로그는 Phase 1 스키마를 기준으로 `[Phase 3에서 확정]`한다. 품질 기준 ENV와 화면 하드코딩 제거 순서는 §2.8을 따른다.

### 6.6 Release Gate 예외 승인 조건

- **쟁점 요약**: 커버리지나 일부 클래스 지표 불일치를 허용할 예외 경로가 없으면 긴급 배포가 막힐 수 있지만, 무제한 예외는 Gate를 무력화한다.
- **본 아키텍처의 해결 방식**: 기본은 불일치 차단이다. 예외는 클래스 ID별 허용 범위, 관측 근거·분모, 사용자 영향 설명, 완화·회귀 계획, 만료 시각, 대체 지원 범위, 승인 주체를 `release_approval.exception_scope`와 `approval_event`에 영속화한다. 단일 승인자의 예외 자가 승인과 계약 해시 불일치·손상 아티팩트·Golden 바이트 오염 우회는 금지한다. 예외 릴리스는 `active` 일반 릴리스와 구별 표시하고 다음 분기 보고서에 자동 포함한다.
- **남은 세부**: 승인 임계 역할 수, 수용 가능한 클래스별 지표 하한·제외 개수, 비상 예외 만료 기간과 철회 권한은 운영 위험 수용이 필요한 `[Cycle 2 쟁점]`. 이 초안은 임계값을 임의로 설정하지 않는다.

### 6.7 분기 품질 리포트 스키마·수용자 권한

- **쟁점 요약**: 다양한 데이터 소스의 보고 수치가 모집단·버전·분모 없이 합쳐지거나, 권한 없는 사용자가 보고를 확정할 수 있다.
- **본 아키텍처의 해결 방식**: `quarterly_report`는 버전 스키마, 기간, 범위 해시, 다섯 필수 항목, 분모, 데이터 버전, 미측정 사유, 후속 조치, 수용 역할을 고정한다. 작성·검토·수용 상태를 분리하고 모든 수용·반려는 공통 `approval_event`로 기록한다. `quality_owner`만 최종 수용 가능하며 일반 운영자는 조회·초안 요청만 할 수 있다. 기한 초과는 알림·초과 상태이지 자동 승인으로 해석하지 않는다.
- **남은 세부**: 실제 `quality_owner` 그룹, 수용자 대리 지정·부재 처리, 보고 배포 대상·내보내기 권한, 보고 스키마의 필드 타입과 API 페이지네이션은 `[Phase 3에서 확정]`한다.

## 7. Out of Scope (Phase 2에서)

- 코드 패키지 레이아웃, 모듈 디렉토리, 빌드 시스템, 의존성 고정과 CI 설계는 Phase 3 리팩토링 범위다.
- Kubernetes/Docker 토폴로지, 클라우드 사업자 구성, 운영 배포·롤백 프로토콜, 용량 산정·비용 추정은 DevOps 설계 영역이다.
- 법무·동의 정책의 문구, 관할별 적법 근거와 보존 기간 결정은 범위 밖이다. 본 설계는 정책을 수용할 분리 저장·상태·삭제 추적 구조만 규정한다.
- 양자화 전환 및 INT8/PTQ 최적화는 Phase 1에서 제외되었다. 이 설계는 Float32 TFLite 변환의 정확성과 현장 격차 측정에 집중한다.
- 실제 디바이스 지원 목록·delegate 인증 값, Golden 최소 표본 수와 통계 판정 경계는 이 초안의 임의 결정 대상이 아니다. Cycle 2 쟁점으로 남긴다.
- API 인증 프로토콜 세부, 비밀값 보관·키 순환, 네트워크 방화벽·침해 대응 및 감사 로그 보존 같은 보안 운영은 구현·운영 단계에서 정한다. 다만 접근 경계·권한 주체·승인 이력은 이 아키텍처의 필수 구조다.

## 8. 출처 (Citations)

### 8.1 프로젝트 문서

1. `AGENTS.md:4.2, 7, 8` — Phase 2 필수 항목, 제안 피드백 분류, 기술 결정 인용 규칙.
2. `docs/agents/phase0/현황분석.md:1-5장` — 지속적 품질 개선 플랫폼, P1 Lab→Field 정의, v3 경계·격차, 코드 현황 및 설계 입력.
3. `docs/agents/phase1-기능목표/cycle-01/03_재작성_codex.md:0-7장` — 측정 지표와 파이프라인, config 네임스페이스 원자 발행, 수식 A와 초기 운영 제안값, 반복 snapshot 불변성, 현장 self-label·블라인드 검증, 분기 보고 요건.
4. `docs/agents/phase1-기능목표/cycle-01/04_취합_claude.md:4.1-4.2장` — Phase 2로 넘어온 일곱 아키텍처 쟁점과 Cycle 2 남은 측정 쟁점.

### 8.2 v3 코드 기준선

1. `reference/healthpiard-lfm.v3/server/lfm-server/app/main.py:283-306` — 단건 ingest 경로. 배치·현장 피드백 계약을 신규 분리하는 근거.
2. `reference/healthpiard-lfm.v3/server/lfm-server/app/auto_orchestrator.py:61-88,220-345,348-439` — ingest gate, lifecycle·반복 재큐잉, 노이즈 후보 흐름의 기준선.
3. `reference/healthpiard-lfm.v3/server/lfm-server/app/platform.py:41-105` — snapshot 생성, split, manifest 해시 기록. Golden 분리·클래스버전 참조를 추가한다.
4. `reference/healthpiard-lfm.v3/server/lfm-server/app/trainer/core.py:150-204` — 2-phase 학습·TEST 분할. snapshot TEST가 고정 Golden으로 쓰이지 않는 근거.
5. `reference/healthpiard-lfm.v3/server/lfm-server/app/trainer/export.py:9-18,22-38,43-72` — 환경변수 품질 기준, Float32 변환 및 서버 참조 평가. config-registry·기기 재현 경로로 보완한다.
6. `reference/healthpiard-lfm.v3/server/lfm-server/app/release_builder.py:11-75` — 기존 패키지 발행 기준선. 라벨맵·계약 해시·승인 증적을 확장한다.
7. `reference/healthpiard-lfm.v3/server/lfm-server/db/migration/V009__auto_pipeline_and_human_paths.sql:4-27,48-52` — pipeline_policy와 이미지 품질/노이즈 표식. 단일 config와 격리 이력으로 확장한다.
8. `reference/healthpiard-lfm.v3/feeder/lib/main.dart:37-50` — 로컬 수집·업로드 경로. 테스트 모드·피드백 제출은 신규 경로다.
9. `reference/healthpiard-lfm.v3/server/admin-server/frontend/src/main.jsx:78,102-127` 및 `reference/healthpiard-lfm.v3/server/admin-server/frontend/src/*enhancement*.js` — UI 하드코딩·단일 화면 및 DOM 패치 누적. admin-web 재구성의 기준선.

### 8.3 공식 기술 문서

1. [FastAPI — Request Files](https://fastapi.tiangolo.com/tutorial/request-files/) - 확인일: 2026-11-29 — 파일 수용 API 구현 경계 참고.
2. [Spring Boot Reference Documentation](https://docs.spring.io/spring-boot/reference/) - 확인일: 2026-11-29 — 운영 API 서비스 프레임워크 참고.
3. [scikit-learn — Confusion Matrix](https://scikit-learn.org/stable/modules/model_evaluation.html#confusion-matrix) - 확인일: 2026-11-29 — 행렬 축 및 분류 지표 정의.
4. [LiteRT Documentation](https://ai.google.dev/edge/litert) - 확인일: 2026-11-29 — TFLite/LiteRT 온디바이스 추론 문맥. 이번 문서는 양자화 전환을 결정하지 않는다.
5. [MySQL 8.4 — COMMIT and ROLLBACK](https://dev.mysql.com/doc/refman/8.4/en/commit.html) - 확인일: 2026-11-29 — 원자 설정 발행과 롤백 트랜잭션 근거.

### 초안의 명시적 미확정 사항

- Golden 클래스별 최소 표본과 신뢰구간, 클래스 수명주기 승인 주체: `[Cycle 2 쟁점]`.
- 지원 기기·OS·delegate 목록 및 평가 주기: `[Cycle 2 쟁점]`.
- 전처리 수치 허용오차, 경계 벡터의 최종 출력, 지표 0분모 정책: `[Cycle 2 쟁점]`.
- Release 예외의 수치 하한·다중 승인 인원·만료값: `[Cycle 2 쟁점]`.
- 보고서 사용자 그룹, DB 잠금/격리 세부, API 오류 코드와 리트라이 설정값: `[Phase 3에서 확정]`.
- 현장 원본의 법적 보존·삭제 기간과 동의 문구: 법무가 정하며 저장 경로·상태 필드는 위 정책을 수용하도록 설계한다.
