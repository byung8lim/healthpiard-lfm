# Codex 작업 지시 — Phase 1 아키텍처정의서 작성 (Cycle 1 Author)

> 역할: **Author (작성자)**
> 준거 문서: `AGENTS.md`, `ARCHITECTURE_DESIGN_GUIDE.md`, `DIAGRAM_STYLE_GUIDE.md`
> 사이클: Phase 1 / Cycle 1 (홀수 → Codex 작성)
> 완료 조건: 아래 §6 완료 체크리스트 전항 충족

---

## 0. 작업 전 필수 독해

다음 파일을 반드시 먼저 읽고 모든 기준을 숙지한다. **이 파일들을 읽지 않고 작업하면 FAIL.**

```
AGENTS.md                       ← 절대 원칙 A1~A10, 의무 워크플로 §4
ARCHITECTURE_DESIGN_GUIDE.md    ← 12장 기준, 필수 도식 D-01~D-09, FAIL 조건
DIAGRAM_STYLE_GUIDE.md          ← Zone 기반 구성도, 네트워크 구성도, SW 컴포넌트 뷰 규칙
```

---

## 1. 소스 코드 독해 목록

아키텍처정의서는 아래 소스 파일을 직접 읽고 실제 구현 기반으로 작성한다.
**소스를 읽지 않고 추측으로 작성하지 않는다.**

### 1.1 모듈 목록 (전부 읽을 것)

```
server/lfm-server/app/main.py
server/lfm-server/app/api/routes/            ← 모든 라우터 파일
server/lfm-server/app/api/middleware/        ← 모든 미들웨어 파일
server/lfm-server/app/pipeline/orchestrator.py
server/lfm-server/app/pipeline/loading.py
server/lfm-server/app/pipeline/processing.py
server/lfm-server/app/training/service.py
server/lfm-server/app/training/models.py
server/lfm-server/app/evaluation/bleed_detector.py
server/lfm-server/app/evaluation/confusion_matrix.py
server/lfm-server/app/evaluation/tflite_validation.py
server/lfm-server/app/evaluation/golden_runner.py
server/lfm-server/app/evaluation/preprocess_contract.py
server/lfm-server/app/release/service.py
server/lfm-server/app/release/models.py
server/lfm-server/app/config/service.py
server/lfm-server/app/config/models.py
server/lfm-server/app/config/defaults.py
server/lfm-server/app/isolation/service.py
server/lfm-server/app/isolation/models.py
server/lfm-server/app/cycle/state_machine.py
server/lfm-server/app/golden/service.py
server/lfm-server/app/golden/models.py        (있으면)
server/lfm-server/app/impact/service.py
server/lfm-server/app/approval/service.py
server/lfm-server/app/audit/service.py
server/lfm-server/app/auth/capability_resolver.py
server/lfm-server/app/auth/role_service.py
server/lfm-server/app/snapshot/service.py
server/lfm-server/app/snapshot/models.py
server/lfm-server/app/ledger/models.py
server/lfm-server/app/storage/adapter.py
server/lfm-server/app/db/session.py
```

---

## 2. 산출물 목록

아래 파일을 모두 작성·생성한다.

| 번호 | 파일 경로 | 비고 |
|---|---|---|
| ① | `docs/design/architecture/아키텍처정의서.md` | 12장 완성, 최소 600줄 |
| ② | `docs/design/diagrams/system_architecture.drawio` | D-01: Zone 기반 시스템 구성도 |
| ③ | `docs/design/diagrams/network_architecture.drawio` | D-08: 네트워크 구성도 |
| ④ | `docs/design/diagrams/sw_component_view.drawio` | D-09: SW 컴포넌트 뷰 |
| ⑤ | `docs/design/diagrams/as_is_to_be.drawio` | D-02: AS-IS/TO-BE |
| ⑥ | `docs/design/diagrams/pipeline_flow.drawio` | D-03: 파이프라인 흐름 |
| ⑦ | `docs/design/diagrams/erd.drawio` | D-04: 논리 ERD |
| ⑧ | `docs/design/diagrams/training_sequence.drawio` | D-05: 학습 시퀀스 |
| ⑨ | `docs/design/diagrams/bleed_detection.drawio` | D-06: Bleed-Class 흐름 |
| ⑩ | `docs/design/diagrams/release_pipeline.drawio` | D-07: 릴리스 파이프라인 |

---

## 3. 아키텍처정의서.md 작성 기준

### 3.1 12장 구성 (각 장 반드시 실제 내용으로 채울 것)

**1장 — 개요**
- 목적, 범위 (포함/제외)
- 이해관계자 (어드민, Flutter 앱 사용자, 개발자)
- P1~P8 매핑 표 (문제 ID, 문제명, 해결 컴포넌트, 측정 기준)
- 품질 목표 수치 (TFLite 정확도 ≥ 80%, 하락 ≤ 3%p 등)
- 제약 사항 (CPU 학습, MySQL 8.4, FastAPI 등)

**2장 — 현행 및 개선**
- AS-IS: v3 대비 주요 문제 (P1~P8에 대응하는 실측 근거)
- TO-BE: v4 개선 방향 요약
- D-02 AS-IS/TO-BE 구성도 삽입 (PNG 경로 참조)

**3장 — 업무 아키텍처**
- 사용자 역할별 주요 기능 목록 (어드민, Flutter 앱 사용자)
- 전체 업무 흐름 (이미지 수집→학습→평가→릴리스→현장 피드백)
- 기능 → P-ID 매핑 표

**4장 — 시스템 아키텍처** ← **이 장이 가장 중요. 도식 3개 필수.**
- D-01 시스템 구성도 PNG 삽입 (클라이언트/서버/데이터 Zone 기반)
- D-08 네트워크 구성도 PNG 삽입 (외부망/DMZ/내부망/DB망 Zone)
- D-09 SW 컴포넌트 뷰 PNG 삽입 (5계층 + Cross-Cutting)
- 각 도식 아래 ①②③ 번호 콜아웃 설명 (최소 3개씩)
- 외부 연계 시스템 목록 (Flutter 앱, Object Storage)
- 신뢰 경계 설명

**5장 — 애플리케이션**
- 도메인별 모듈 목록 표 (CMP-ID, 명칭, 소스 경로, 책임)
  - 소스 경로는 실제 파일 경로 (`server/lfm-server/app/pipeline/orchestrator.py` 등)
- 모듈 간 의존성 설명
- FastAPI 라우터 전체 목록 (실제 라우터 파일 기반)
- D-05 학습 시퀀스 다이어그램 삽입

**6장 — 인프라**
- 개발/스테이징/운영 환경 구성 (있는 경우)
- 주요 포트 (FastAPI, MySQL, Object Storage)
- 볼륨/파일 경로 구성
- 프로세스 시작 순서

**7장 — 데이터**
- 데이터 흐름 (이미지 수집 → DB 저장 → 스냅샷 → 학습 → 릴리스)
- D-04 논리 ERD 삽입
- 핵심 엔티티 목록 (테이블명, 역할, 주요 컬럼, P-ID)
- 저장소 구분 (MySQL vs Object Storage 역할)
- 데이터 생명주기 (생성 → 사용 → 격리 → 삭제)

**8장 — 인터페이스**
- 내부 인터페이스 목록 (IF-ID, 출발지, 목적지, 프로토콜, 동기/비동기)
- 외부 인터페이스 목록 (Flutter 앱 → 서버, 서버 → Object Storage)
- 실제 라우터 경로 기반으로 IF-ID 부여

**9장 — 보안**
- 인증/인가 방식 (`auth/capability_resolver.py`, `auth/role_service.py` 기반)
- 역할별 권한 매트릭스 표 (역할, Capability, 접근 가능 API)
- 비밀정보 관리 방침 (토큰, DB 패스워드)
- 감사 로그 대상 (`audit/service.py` 기반)

**10장 — 품질 및 장애**
- 성능 목표 (응답시간, TFLite 정확도)
- 주요 병목 지점 및 대응
- 장애 시나리오별 복구 방안 (DB 장애, 학습 실패, 릴리스 Gate 실패)

**11장 — 개발 및 운영**
- 로컬 개발 환경 구성 방법
- D-03 파이프라인 흐름도 삽입
- 설정 관리 (Dynamic Config, 환경변수)
- DB 마이그레이션 절차
- 롤백 절차

**12장 — 설계 결정 및 추적**
- 주요 기술 결정 ADR (FastAPI 선택 근거, MySQL 선택 근거, TFLite PTQ 접근법 등)
- 각 ADR에 대안 비교 표 포함
- P1~P8 → 컴포넌트 → 소스 파일 추적표 (전수)

### 3.2 작성 금지 사항

- 제목만 있고 내용 없는 장 → 즉시 FAIL
- "추후 작성", "TBD", "TODO" → 즉시 FAIL
- 소스 파일 없이 추측으로 작성한 모듈 경로 → 즉시 FAIL
- 소스와 다른 API 경로 기재 → 즉시 FAIL
- Mermaid 코드블록을 도식 대신 사용 → 즉시 FAIL (draw.io XML만 허용)

---

## 4. draw.io XML 작성 기준

**모든 도식은 실제 draw.io XML 형식으로 작성한다.** ASCII, 텍스트, Mermaid로 대체 불가.

### 4.1 D-01 시스템 구성도 — Zone 기반 필수 구조

```xml
<?xml version="1.0" encoding="UTF-8"?>
<mxGraphModel dx="1800" dy="900" grid="1" gridSize="10"
              pageWidth="1654" pageHeight="1169">
  <root>
    <mxCell id="0"/><mxCell id="1" parent="0"/>

    <!-- Zone 1: 클라이언트 영역 — 배경색 #f5f5f5 -->
    <!-- Zone 2: LFM Server 영역 — 배경색 #fff2cc -->
    <!-- Zone 3: 데이터 계층 — 배경색 #d5e8d4 -->

    <!-- 각 Zone:
         - swimlane 스타일 또는 배경색 직사각형으로 경계 명시
         - Zone 레이블 좌상단 굵게
         - 내부에 컴포넌트 박스 (서비스명 + 소스 경로)
         - 주요 연결선에 프로토콜 레이블
         - 번호 콜아웃 ①②③ 추가 -->

    <!-- 필수 포함 컴포넌트:
         클라이언트: Flutter 앱, React Admin
         서버: Pipeline Orchestrator, Training Engine, Evaluation Engine,
               Release Manager, Config Service, Isolation Service,
               Cycle State Machine, Golden Set Service, Field Feedback Service,
               Impact Analysis, Approval Service, Audit Service
         데이터: MySQL 8.4, Object Storage, pipeline_run_ledger,
                dynamic_config_version, golden_set_version -->
  </root>
</mxGraphModel>
```

> 위는 구조 가이드. 실제 XML에는 mxCell 요소를 완전히 채워야 한다.
> 기존 `docs/design/diagrams/system_architecture.drawio` 파일을 참고하되,
> Zone 구분, 번호 콜아웃, 화살표 레이블을 `DIAGRAM_STYLE_GUIDE.md §2`에 맞게 개선한다.

### 4.2 D-08 네트워크 구성도 — 필수 Zone

```
Zone 구성 (최소 4개):
  외부망 (External)  — 배경색 #E8E8E8  — Flutter 앱, 외부 사용자
  DMZ               — 배경색 #FFE6CC  — Reverse Proxy (있는 경우)
  내부망 (Internal)  — 배경색 #DAE8FC  — FastAPI 서버 (:8000)
  DB망 (Data)       — 배경색 #D5E8D4  — MySQL (:3306), Object Storage

포트 번호 필수 표기:
  FastAPI: :8000 (또는 실제 포트)
  MySQL: :3306
  Object Storage: :9000 (MinIO 기본값 또는 실제 값)

화살표 레이블 예시:
  Flutter → 내부망: HTTPS:443
  React Admin → 내부망: HTTPS:443
  내부망 → DB망: MySQL:3306
  내부망 → DB망: S3 API:9000
```

### 4.3 D-09 SW 컴포넌트 뷰 — 5계층 필수

```
Layer 1 (클라이언트):   Flutter 앱 (LiteRT 추론), React Admin (TypeScript)
Layer 2 (API GW/MW):   FastAPI + Auth MW + CORS MW + RateLimit MW
Layer 3 (서비스):       도메인별 그룹박스
  [파이프라인]: Pipeline Orchestrator, Loading, Processing
  [학습]: Training Service [P5]
  [평가]: Confusion Matrix [P3], Bleed Detector [P4], TFLite Validator [P1], Golden Runner [P1]
  [릴리스]: Release Service [P8]
  [설정]: Config Service [P2]
  [격리]: Isolation Service [P6]
  [사이클]: Cycle State Machine [P5]
  [현장]: Field Feedback, Impact Analysis
  [승인/감사]: Approval Service, Audit Service
Layer 4 (데이터 접근):  SQLAlchemy ORM, Object Storage Adapter
Layer 5 (인프라):       MySQL 8.4 (32 tables), Object Storage (S3 호환)

Cross-Cutting Concern (우측 세로 밴드):
  인증/인가 (JWT + Capability)
  감사 로그 (Audit)
  Dynamic Config [P2]
  오류 처리
```

### 4.4 나머지 도식 (D-02~D-07)

각 도식에 대해 소스 코드 기반으로 실제 흐름을 표현한다.

**D-02 AS-IS/TO-BE**: v3 문제점(P1~P8) → v4 개선 대응을 나란히 배치

**D-03 파이프라인 흐름**: `pipeline/orchestrator.py` 기반
  단계: Loading → Processing → Snapshot → Training → Evaluation → TFLite → Release

**D-04 논리 ERD**: 핵심 테이블 중심 (class, image, snapshot, training_run, evaluation_result, release, isolation_image, dynamic_config_version, golden_set_version)

**D-05 학습 시퀀스**: `training/service.py` 기반
  행위자: Admin UI / Training API / Training Service / Evaluation Service / Pipeline Ledger

**D-06 Bleed-Class 탐지 흐름**: `evaluation/bleed_detector.py` 기반
  Confusion Matrix 집계 → FP 비율 계산 → 임계값 비교 → Bleed 판정 → 릴리스 제외

**D-07 릴리스 파이프라인**: `release/service.py` 기반
  빌드 → Gate 체크 (C1~C4) → 승인 대기 → 활성화 → 롤백 경로

---

## 5. PNG 내보내기

draw.io 파일 작성 완료 후 아래 명령을 실행하여 PNG를 생성한다.

```powershell
$drawio = "C:\Users\byung8lim\AppData\Local\Programs\draw.io\draw.io.exe"
$diagrams = @(
    "system_architecture",
    "network_architecture",
    "sw_component_view",
    "as_is_to_be",
    "pipeline_flow",
    "erd",
    "training_sequence",
    "bleed_detection",
    "release_pipeline"
)
foreach ($d in $diagrams) {
    $in  = "docs/design/diagrams/$d.drawio"
    $out = "docs/design/diagrams/$d.png"
    & "$drawio" --export --format png --output $out $in
    $size = (Get-Item $out -ErrorAction SilentlyContinue).Length
    if ($size -lt 10240) {
        Write-Host "FAIL: $out ($size bytes) — 도식 내용 부족"
    } else {
        Write-Host "PASS: $out ($size bytes)"
    }
}
```

**D-01, D-08, D-09 PNG는 50KB 이상이어야 합격.**

---

## 6. 완료 체크리스트 (전부 충족해야 작업 완료)

아래 항목을 하나씩 확인하고 `docs/design/architecture/01_초안_codex.md` 파일에 체크 결과를 기록한다.

```
[ ] 아키텍처정의서.md — 12장 전부 실제 내용 존재 (제목만 있는 장 없음)
[ ] 아키텍처정의서.md — 600줄 이상
[ ] 아키텍처정의서.md — "TBD", "TODO", "추후 작성" 없음
[ ] D-01 system_architecture.drawio — Zone 3개 이상, 번호 콜아웃 존재
[ ] D-08 network_architecture.drawio — Zone 4개 이상, 포트 번호 최소 3개
[ ] D-09 sw_component_view.drawio — 계층 5개 이상, Cross-Cutting 블록 존재
[ ] D-02~D-07 drawio 파일 — 모두 존재, 빈 파일 없음
[ ] PNG 내보내기 — D-01/D-08/D-09 각 50KB 이상
[ ] PNG 내보내기 — D-02~D-07 각 10KB 이상
[ ] 아키텍처정의서.md에 PNG 삽입 경로 (![D-01](../diagrams/system_architecture.png) 형식)
[ ] 4장에 D-01·D-08·D-09 PNG 3개 모두 삽입
[ ] P1~P8 모두 12장 추적표에 매핑됨
[ ] 소스 파일 경로가 실제 존재하는 경로와 일치
```

완료 체크리스트 작성 후 `docs/agents/log.md`에 다음을 기록한다:

```
[Phase 1 / Cycle 1] Author: Codex
작업: 아키텍처정의서 초안 작성
완료시각: YYYY-MM-DD HH:MM
산출물:
  - docs/design/architecture/아키텍처정의서.md
  - docs/design/architecture/01_초안_codex.md (체크리스트 포함)
  - docs/design/diagrams/ (D-01~D-09 drawio + PNG)
다음 단계: Claude 검토 (02_검토_claude.md)
```

---

## 7. 절대 금지 사항

- `reference/` 디렉터리 수정 금지 (읽기 전용)
- 비밀정보·토큰·실제 패스워드 문서에 포함 금지
- 소스를 읽지 않고 추측으로 API 경로·테이블명 기재 금지
- 완료 체크리스트 미확인 상태로 완료 선언 금지
