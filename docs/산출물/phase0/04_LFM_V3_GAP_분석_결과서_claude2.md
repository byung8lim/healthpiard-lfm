# Phase 0 산출물 ② — LFM-V3 요구사항 GAP 분석 결과서

## 1. 문서 정보

- 제목: LFM-V3 요구사항 GAP 분석 결과서
- 버전: v2.0 (Phase 0 1차 산출 + 감사 반영)
- 작성일: 2026-12-03 (초판) / 2026-12-04 (감사 반영 취합판)
- 작성자: Claude2 (취합자 — 초판 작성 세션과 분리된 독립 세션)
- 역할: Phase 0 산출물 ② (AGENTS.md §2)
- 역할 교대 사유: Codex 저장 실패로 초판을 Claude2가 역할 교대 예외로 작성. 감사 반영 취합도 동일 사유로 독립 Claude2 세션이 담당. 다음 사이클에서는 Codex가 Phase 1 초안 작성으로 복귀 예정
- 선행 산출물: `docs/산출물/phase0/01_요구사항_상세_리스트.csv` (126건), `docs/산출물/phase0/03_취합_변경사유서_claude2.md`, `docs/산출물/phase0/05_GAP_분석_결과서_감사리포트_claude2_audit.md` (감사 결함 15·누락 13·개선 11)
- 변경 사유 공시: 본 취합판의 감사 반영 내역은 `docs/산출물/phase0/06_취합_변경사유서_claude2.md`에 결함별·누락별·개선별로 분리 공시

### 1.1 작성 범위 (Phase 0 vs Phase 1·2)

본 산출물은 **요구사항 ↔ v3 자산 매핑과 격차 분류**까지만 다룬다. 다음 항목은 **다음 단계로 이월**하고 본 문서 "v4 보완 방향" 열에서는 **방향 수준**으로만 적는다.

- **Phase 1 Cycle 확정 사항**: 기능 수식, 수용 기준 수치(신뢰수준·표본 수·하락 폭 한계·목표 수치 등), 측정 프로토콜
- **Phase 2 Cycle 확정 사항**: 데이터 모델(테이블·필드명), API 주소(URL 경로), 설정 항목의 구체 기본값, 아키텍처 세부 결정
- 본문에 나오는 수치·필드명은 모두 "AGENTS §1의 제안값 또는 변경사유서 §D-16·D-24 참고"이며 Phase 1·2 사이클에서 확정된다

## 2. 분석 기준

### 2.1 v3 분석 범위

- `reference/healthpiard-lfm.v3/feeder/` — 수집용 Flutter 앱
- `reference/healthpiard-lfm.v3/server/lfm-server/` — FastAPI 학습·TFLite·릴리스
- `reference/healthpiard-lfm.v3/server/admin-server/` — Spring Boot 어드민·Vite/React 프론트엔드
- `reference/healthpiard-lfm.v3/server/lfm-server/db/migration/` — **실제 저장된 5개 파일**: V001·V002·V003·V008·V009 (V004~V007은 부재). 본문에서 "V001~V009"처럼 범위로 표기해도 실체는 5개임을 전제

### 2.2 GAP 분류

- **없음**: v3에 해당 기능·데이터·보안 요구가 전혀 없음
- **부분구현**: v3에 비슷한 코드·테이블·화면이 있으나 수용 기준에 못 미침
- **왜곡**: v3에 유사한 구현이 있으나 **처음부터 설계 방향 자체가 요구와 어긋남** (예: 자동 활성화 기본 TRUE, 평문 토큰 저장). 유지보수 중 생긴 기술 부채는 "부분구현"
- **중복**: 같은 설정·규칙이 2곳 이상에 분산
- **충돌**: 저장 위치가 다르거나 기본값이 서로 다른 중복

### 2.3 심각도

- **치명**: P1~P8 중 어느 사이클의 핵심 측정축·승인 경계·폐곡선 성립 자체가 불가능해지는 GAP
  - 예시: REQ-F-001(Golden Set 부재→Lab-Field 측정축 성립 불가), REQ-F-050(격리 저장소 없음→법·윤리 리스크), REQ-F-080(폐곡선 통합 없음→플랫폼 비전 미실현)
- **중**: 품질 측정·운영·감사 체계의 완전성을 심하게 훼손
  - 예시: REQ-F-022(드릴다운 없음→운영 효율 저하), REQ-D-004(혼동 보존기간 미정→감사 공백)
- **경**: 비기능·사용성·호환성·범위 선언처럼 품질 수렴 이후 보강 가능
  - 예시: REQ-NF-001(설정 반영 성능 측정 체계), REQ-O-011(수정본 이력 보존)
- **경계가 애매할 때의 가이드**:
  - 데이터 모델만 있고 흐름(API·승인·감사)이 비어 있다 → **중** (측정·운영 훼손)
  - 데이터 모델 자체가 없고 흐름도 없다 → **치명** (성립 불가)
  - 수식·수치는 있으나 검증 체계가 없다 → **중** (측정 체계 보강)

### 2.4 v3 참조 표기 규칙

- v3 파일은 `reference/healthpiard-lfm.v3/<경로>` 접두어로 표시하되, 표에서는 공간상 접두어를 생략한 상대 경로만 적는다
- 줄 번호는 `경로:줄A-줄B` 통일, § 참조는 문서 내부 섹션에만 사용

## 3. 영역별 GAP 요약 표

### 3.1 기능 흐름별 집계 (초판 유지)

| 영역 | 요구 수 | 없음 | 부분구현 | 왜곡 | 중복 | 충돌 | 치명 | 중 | 경 |
|---|---|---|---|---|---|---|---|---|---|
| 수집·이미지·라벨 | 6 | 2 | 4 | 0 | 0 | 0 | 0 | 5 | 1 |
| 평가·Golden·혼동 행렬 | 19 | 12 | 7 | 0 | 0 | 0 | 7 | 10 | 2 |
| Bleed 탐지·제외 | 6 | 5 | 0 | 1 | 0 | 0 | 4 | 1 | 1 |
| 사전학습 반복 | 9 | 1 | 8 | 0 | 0 | 0 | 1 | 5 | 3 |
| 격리·재사용 | 7 | 7 | 0 | 0 | 0 | 0 | 3 | 4 | 0 |
| 현장 피드백 | 10 | 10 | 0 | 0 | 0 | 0 | 9 | 1 | 0 |
| Config | 11 | 1 | 5 | 1 | 1 | 3 | 3 | 7 | 1 |
| 어드민 | 6 | 4 | 0 | 0 | 0 | 0 | 2 | 2 | 2 |
| 보안·감사 | 15 | 8 | 6 | 1 | 0 | 0 | 4 | 9 | 2 |
| 운영·비기능·제약 | 37 | 18 | 18 | 1 | 0 | 0 | 4 | 9 | 24 |
| 합계 | 126 | 68 | 48 | 4 | 1 | 3 | 37 | 53 | 36 |

- 초판 대비 변경: REQ-F-093·094 치명→중 격하(2건), REQ-F-073·REQ-NF-006 왜곡→부분구현(2건). 상세는 변경사유서 §4·§5

### 3.2 CSV 카테고리별 집계 (감사 개선 §3)

| 카테고리 | 건수 | 치명 | 중 | 경 |
|---|---|---|---|---|
| F (기능) | 56 | 23 | 25 | 8 |
| NF (비기능) | 17 | 1 | 3 | 13 |
| D (데이터) | 18 | 4 | 8 | 6 |
| S (보안) | 14 | 4 | 7 | 3 |
| O (운영) | 14 | 1 | 9 | 4 |
| C (제약) | 7 | 0 | 0 | 7* |
| 합계 | 126 | 37 | 53 | 36 |

*C(제약)는 "범위 선언" 성격이라 GAP 유형 5종이 완전히 부합하지 않음. 모두 "범위 외 선언으로 충족" 성격으로 해석하며 심각도는 "경"으로 수렴 (감사 개선 §4.6).

## 4. 요구사항별 상세 GAP (126건)

표 열 정의: REQ_ID · 제목 요약 · v3 현황(파일:줄) · GAP 유형 · 심각도 · v4 보완 방향(범주 수준) · 영향 P. 치명 GAP은 제목 앞에 ❗ 표시.

### 4.1 기능(F) — 측정축·폐곡선 (56건)

| REQ_ID | 제목 요약 | v3 현황 (경로:줄 또는 §) | GAP | 심각도 | v4 보완 방향 | 영향 P |
|---|---|---|---|---|---|---|
| REQ-F-001 | ❗ Golden Set 분리 보관 | `server/lfm-server/app/trainer/core.py:195-204` (스냅샷별 TEST 생성, 릴리스 간 동일 평가 세트 없음) | 없음 | 치명 | 스냅샷 TEST와 분리된 불변 Golden 저장소·버전 태그·콘텐츠 해시 체계가 필요하다. | P1 |
| REQ-F-002 | ❗ 현장 테스트 결과 수집 채널 | `feeder/lib/main.dart:45-50` (수집 전용, 피드백 경로 없음) | 없음 | 치명 | feeder→서버 테스트 이벤트 전송 경로와 분리 저장소가 필요하고, 릴리스·요청·설치 식별 정보를 필수로 둔다. | P1 |
| REQ-F-003 | ❗ 전처리 계약 일치화 | `server/lfm-server/app/inference_contract.py (CONTRACT_VERSION=3)` + `release_builder.py:62-67` (매니페스트에 입력 규약은 있으나 feeder·모바일과 분리) | 부분구현 | 치명 | feeder·서버·스마트폰 세 지점에서 공유되는 단일 전처리 계약과 테스트 벡터 검증이 필요하다. | P1 |
| REQ-F-004 | ❗ 디바이스 런타임 재현 평가 | `server/lfm-server/app/trainer/export.py:33-67` (서버 CPU 인터프리터만 비교) | 부분구현 | 치명 | 지원 기종·OS·실행 경로 조합별 Golden 정확도와 서버-기기 일치율을 릴리스 전 측정·저장하는 체계가 필요하다. | P1 |
| REQ-F-005 | ❗ Lab-Field Delta 산출 | `현황분석.md §102` (Delta 지표 자체 부재) | 없음 | 치명 | 확정 정답 표본·신뢰수준·최소 표본 규칙(변경사유서 §D-16 참고, Phase 1 Cycle 확정)에 따라 릴리스·분기 Delta를 자동 산출한다. | P1·P7 |
| REQ-F-006 | ❗ 현장 정답 2단계 확정 | `현황분석.md §102` (운영자 재확인 경로 없음) | 없음 | 치명 | 사용자 정답·운영자 판정·확정 라벨 3분류와 블라인드 운영자 화면이 필요하다. | P1·P5·P6 |
| REQ-F-007 | ❗ 분기 품질 리포트 5종 | `server/lfm-server/app/quality_report.py` (학습 품질 리포트만, 5종 통합 없음) | 부분구현 | 치명 | Delta·Bleed·격리·반복·승인 5종을 포함하는 분기 리포트 자동 생성기가 필요하다. | P1·P3·P4·P5·P6·P7 |
| REQ-F-010 | ❗ 어드민 품질 임계값 관리 | `server/admin-server/frontend/src/main.jsx:116,120` (UI 리터럴 하드코딩), `db/migration/V009:4-27` (일부 저장) | 부분구현 | 치명 | 모든 품질 임계값의 조회·수정·이력 조회 경로(기능)와 어드민 화면이 필요하고 변경 이력 원장이 보존돼야 한다. | P2·P8 |
| REQ-F-011 | ❗ 단일 기준 설정 저장소 | `server/lfm-server/app/trainer/export.py:12-18` (환경변수), `db/migration/V009:4-27` (DB), `main.jsx:116,120` (UI 리터럴 70%·90%) 3중 중복 | 중복 | 치명 | 환경변수·DB·UI 3중 중복을 단일 설정 저장소로 통합하고 환경변수·UI 리터럴을 폐기한다. | P2·P8 |
| REQ-F-012 | 설정 변경 즉시 반영 | `server/lfm-server/app/trainer/export.py:12-18` (환경변수는 재배포 필요) | 부분구현 | 중 | DB 기반 설정 즉시 로드 체계와 반영 지연 측정 지표가 필요하다. | P2 |
| REQ-F-013 | 클래스별 정확도 기준 | `db/migration/V009:18` (`min_class_accuracy` DEFAULT 0.7500), `export.py:74` (환경변수 `MIN_CLASS_HOLDOUT_ACCURACY` DEFAULT 0.70) — 기본값 충돌 | 충돌 | 중 | 기본값은 AGENTS §1 제안(0.80)을 기준으로 Phase 2 Cycle에서 확정. 단일 설정 키로 통합하고 환경변수·DB 기본값 불일치를 제거한다. | P2 |
| REQ-F-014 | 최소 릴리스 클래스 수 | `db/migration/V009:13` (`min_initial_classes` DEFAULT 100, UI·API 노출 없음) | 충돌 | 중 | AGENTS §1 제안(2)을 기준으로 Phase 2 Cycle에서 확정. 범위·활성화 시 설정 저장소에서 읽도록 바꾼다. | P2 |
| REQ-F-015 | 클래스별 최소 학습 이미지 수 | `platform.py:70-75` (스냅샷 생성 시 "클래스당 최소 3장" 강제), `db/migration/V009:12` (`min_images_per_class` DEFAULT 50) — 두 값이 다른 목적으로 공존, 설정 저장소 미통합 | 충돌 | 중 | AGENTS §1 제안(30)을 기준으로 Phase 2 Cycle에서 확정. 중복·격리·동의 제외 이미지의 분모 규칙도 문서화한다. | P2·P5 |
| REQ-F-016 | 모델 메타 고정 전처리 설정 | `server/lfm-server/app/release_builder.py:62-67` (매니페스트 입력 규약과 `contractVersion:3` 기록 중), `inference_contract.py` CONTRACT_VERSION=3 | 부분구현 | 중 | 전처리 계약 해시를 모델 산출물 메타에 고정하고 런타임 변경 경로를 차단한다. | P1·P2 |
| REQ-F-017 | ❗ 승인 필요 설정 분류 | `db/migration/V009:23` (`auto_activate_release` DEFAULT TRUE — 승인 경계 부재) | 왜곡 | 치명 | 자동 제외 활성화·격리 자동 이동·Golden 교체·릴리스 활성화 4종을 승인 필수 범주로 분리한다. | P2·P4·P6·P8 |
| REQ-F-020 | ❗ 혼동 행렬 수집·영속화 | `server/lfm-server/app/trainer/export.py:59-61` (클래스별 total/correct만 집계) | 없음 | 치명 | 정답·예측·릴리스 식별자·클래스 사전 버전 4분류 기록을 보존하는 데이터 모델이 필요하다. | P3 |
| REQ-F-021 | ❗ 클래스별 지표·혼동 상대 오분류 분리 | `export.py:77` (클래스별 정확도만, 정밀도·재현율 없음) | 부분구현 | 치명 | 클래스별 정밀도·재현율·F1과 혼동 상대 오분류 수·비율을 분리 산출한다. | P3 |
| REQ-F-022 | 문제 이미지 역추적 | `현황분석.md §88` (드릴다운 화면 전무) | 없음 | 중 | 클래스→혼동 상대→이미지→평가/현장 이벤트 4단계 드릴다운 경로가 필요하다. | P3·P7 |
| REQ-F-030 | ❗ Bleed-Class 자동 탐지 | `db/migration/V009:48-52` (`pred_class_id`·`is_noisy_suspect` 컬럼만, Bleed 지표 없음) | 없음 | 치명 | 혼동 행렬 기반 수식 A(거짓 양성 유입)·수식 B(동일 표본 재평가)와 임계값 버전 관리가 필요하다. | P4 |
| REQ-F-031 | ❗ Bleed-Class 릴리스 제외 | `server/lfm-server/app/release_builder.py:20-30` (라벨 맵은 스냅샷 기반, 제외 메커니즘 없음) | 없음 | 치명 | 승인된 Bleed-Class를 라벨 맵과 릴리스 메타에서 제외하는 결정 레이어가 필요하다. | P4 |
| REQ-F-032 | ❗ Bleed 자동 제외 승인 경계 | `db/migration/V009:23` (`auto_activate_release` DEFAULT TRUE), `auto_orchestrator.py:304-345` (자동 재큐잉) | 왜곡 | 치명 | 자동 제외 활성화 기본값을 거짓으로 바꾸고 운영자 승인 이벤트·되돌릴 수 있는 경로를 보장한다. | P4 |
| REQ-F-040 | 디렉토리 단위 일괄 적재 | `server/importer` (디렉토리 임포터 존재), `현황분석.md §70` | 부분구현 | 중 | 이미지별 해시·출처 식별자·클래스 연결을 데이터 모델 수준에서 보장하도록 보강한다. | P5 |
| REQ-F-041 | 자동 반복 사전학습 | `server/lfm-server/app/auto_orchestrator.py:304-345` (반복 상한 존재), `db/migration/V009:14-15` (`class_delta_trigger=5`, `image_delta_trigger=300` 트리거 임계값 DB화) | 부분구현 | 중 | 스냅샷·매니페스트·설정 버전을 반복마다 새로 발행하고 상한 도달·실패 시 안전 중단 로직을 확장한다. | P5 |
| REQ-F-042 | 반복간 품질 수렴 지표 | `auto_orchestrator.py:304-345` (라운드 번호만 기록, 수렴 지표 부재) | 없음 | 중 | 반복별 Golden Top-1 차이·Bleed 후보 변화·격리 안정화 번호를 기록하는 수렴 지표 데이터 모델이 필요하다. | P5 |
| REQ-F-043 | 라벨 노이즈 정화 후보 추천 | `auto_orchestrator.py:348-439` (loss·confidence 임계 기반, 통계적 Confident Learning 아님), `db/migration/V009:19-20` (`prune_min_loss=2.200`, `prune_max_confidence=0.1500`) | 부분구현 | 중 | 통계 기반 후보 점수와 플래그를 보존하고 자동 삭제를 금지한다. | P5·P6 |
| REQ-F-044 | 안전 중단·운영자 검토 큐 | `auto_orchestrator.py:304-345` (`MAX_PRUNE_ROUNDS_EXCEEDED` 반환만), `db/migration/V009:21-22` (`max_prune_ratio=0.150`, `max_auto_prune_rounds=2` DB화) | 부분구현 | 중 | 중단 사유·입력·실패 단계와 담당자·종결 사유를 포함하는 검토 큐 데이터 모델이 필요하다. | P5 |
| REQ-F-050 | ❗ 격리 저장소 운영 | `db/migration/V009:46-52` (`is_noisy_suspect` 플래그), `db/migration/V009:24` (`quarantine_retention_days=3` 보존기간 필드만 선존재, 격리 테이블 미신설) | 없음 | 치명 | 원본과 분리된 격리 저장소와 승인 이벤트 연결 모델이 필요하고 원본 삭제를 금지한다. | P6 |
| REQ-F-051 | 격리 이미지 메타 보존 | `db/migration/V009:46-52` (해시·pred만, 원본 참조·사유·라벨 이력 없음) | 없음 | 중 | 원본·사유·이력·승인의 4~5분류 메타 보존이 필요하다. | P6 |
| REQ-F-052 | 격리 이미지 회귀 테스트 재활용 | `현황분석.md §87` (회귀 재주입 체계 없음) | 없음 | 중 | 재사용 목적(회귀/학습) 분리 기록과 동의 유효성 검사 경로가 필요하다. | P5·P6 |
| REQ-F-053 | 격리 자동 복귀 금지 | `db/migration/V009:46-52` (복귀 흐름 미정의) | 없음 | 중 | 격리 해제 시 새 입력 버전 발행·승인 이력 기록을 필수화한다. | P6 |
| REQ-F-060 | 클래스 간 간섭 조회 | `server/admin-server/frontend/src/main.jsx:102` (클래스별 테이블만) | 없음 | 중 | 라벨·메타 식별자 기반의 클래스 간 혼동 수·비율 조회 경로가 필요하다. | P7 |
| REQ-F-061 | 선택 클래스 영향 조회 | `main.jsx:102` (방향 분리 조회 없음) | 없음 | 중 | 실제→예측·예측→실제 두 방향 드릴다운을 분리 반환한다. | P7 |
| REQ-F-062 | 간섭 시각화 화면 | `frontend/src/*.js` (DOM 감시 패치 누적, 간섭 화면 없음) | 없음 | 경 | 컴포넌트 기반 간섭 교차표·썸네일 흐름을 단일 화면으로 재구성한다. | P7 |
| REQ-F-070 | ❗ 5단계 파이프라인 상태 추적 | `server/lfm-server/app/main.py` (단계 상태를 `training_job`·`release` 테이블에 분산, 원장 없음) | 부분구현 | 치명 | 실행 식별자·입력·설정 버전·시각·결과·재시도 분류를 포함하는 상태 전이 원장이 필요하다. | P8 |
| REQ-F-071 | 멱등 재시도 | `server/lfm-server/app/auto_orchestrator.py:220-345` (중복 실행 방지 식별자 없음) | 없음 | 중 | 단계별 중복 실행 방지 키를 입력 식별자에 바인딩하고 중복 산출물을 거부한다. | P8 |
| REQ-F-072 | ❗ 단계 Gate 승인 경계 | `db/migration/V009:23` (`auto_activate_release` DEFAULT TRUE), `release_builder.py:38-41` (CANDIDATE 생성만, Gate 분리 모호) | 왜곡 | 치명 | 품질 Gate와 승인 Gate를 별도 상태 분류로 분리한다. | P8 |
| REQ-F-073 | ❗ 어드민 화면 재구성 | `frontend/src/main.jsx` (128줄 단일 파일), `main.jsx:114·115·116·120`의 활성 DOM 감시(MutationObserver) 4개 + 외부 `*.js` 10종 | 부분구현 | 치명 | 컴포넌트·상태관리·테스트 가능한 구조로 어드민 화면을 재구성한다. | P7·P8 |
| REQ-F-074 | feeder 테스트 모드 추가 | `feeder/lib/main.dart:54-66` (수집만, 테스트 화면 없음) | 없음 | 중 | Flutter 유지 상태로 테스트 모드 화면과 전송 성공률 측정 경로가 필요하다. | P1·P5·P6 |
| REQ-F-080 | ❗ 지속적 품질 개선 폐곡선 | `auto_orchestrator.handle_post_training_lifecycle:220-345` (조각만, 피드백→사전학습 단절) | 부분구현 | 치명 | 현장 실패→사전학습 입력 후보 큐 자동 연결과 승인 경계 3종을 통합한 루프로 묶는다. | P1·P5·P6·P8 |
| REQ-F-081 | 승인 — 클래스 변경 | `server/lfm-server/app/platform.py:37-39` (`ClassDeleteRequest` 경로 존재, 승인 이벤트 없음) | 부분구현 | 중 | 운영자 승인 이벤트와 전후 클래스 목록·모델 영향 요약을 영속한다. | P5·P8 |
| REQ-F-082 | ❗ 승인 — 격리 저장소 이동 | `현황분석.md §87` (격리 자체가 없음, 승인도 없음) | 없음 | 치명 | 격리 이동 요청·승인·실행 상태 모델과 단위(개별/일괄) 명시가 필요하다. | P6 |
| REQ-F-083 | 승인 — 릴리스 활성화 | `db/migration/V009:23` (`auto_activate_release` DEFAULT TRUE), `main.jsx:111` (수동 활성화 버튼은 있음) | 부분구현 | 치명* | 품질 Gate 통과와 별개로 운영자 승인 이벤트를 영속하고 자동 활성화 기본값을 거짓으로 바꾼다. *REQ-F-017·F-072 해결 시 동반 해소되는 파생 치명 | P2·P8 |
| REQ-F-084 | 승인 — Golden Set 교체 | `현황분석.md §72` (Golden 자체가 없음) | 없음 | 치명* | Golden 버전 교체·클래스 변경에 승인 이벤트·버전 태그·감사 기록을 필수화한다. *REQ-F-001·REQ-S-002 해결 시 동반 해소되는 파생 치명 | P1 |
| REQ-F-085 | 라벨 맵-Golden Set 호환성 검사 | `release_builder.py:20-30` (라벨 맵은 스냅샷 기반, Golden 참조 없음) | 없음 | 중 | 릴리스 후보 생성 시 라벨 맵의 각 클래스가 Golden 표본을 갖는지 자동 검사하는 Gate가 필요하다. | P1·P4 |
| REQ-F-086 | ❗ 변환 경로 전후 Golden 정확도 하락 폭 | `trainer/export.py:62-67` (keras↔tflite 일치율만, Golden 미연계) | 부분구현 | 치명 | 동일 Golden·전처리 계약에서 원본↔배포 모델 Delta를 계산하고 하락 폭 한계를 릴리스 차단 사유로 둔다. 하락 폭 수치는 Phase 1 Cycle에서 확정(변경사유서 §D-16 참고). | P1 |
| REQ-F-087 | ❗ Golden 전체·클래스별 Top-1 보고 | `export.py:77` (클래스별 holdout만, Golden 아님) | 없음 | 치명 | Golden 전체·클래스별 Top-1·표본 수·신뢰구간을 모든 릴리스 후보 메타에 기록한다. | P1 |
| REQ-F-088 | ❗ Lab-Field Delta 기준선·목표 | `현황분석.md §102` (Delta 자체 부재) | 없음 | 치명 | 첫 몇 릴리스는 측정만, 이후 목표 수치 평가 지표를 리포트에 표준화한다. 목표 수치는 Phase 1 Cycle에서 확정(변경사유서 §D-16 참고). | P1 |
| REQ-F-089 | 전체 설정 스키마 정의 | `db/migration/V009:4-27` (일부 컬럼만, 스키마 문서 없음) | 부분구현 | 중 | 키·자료형·기본값·허용 범위·반영 시점·승인 여부 분류 명세와 범위 밖 값 저장 차단이 필요하다. | P2 |
| REQ-F-090 | 설정 동시 변경 충돌 감지 | `db/migration/V009` (버전 분류 없음, 덮어쓰기) | 없음 | 경 | 설정 버전 번호·변경 요청 충돌 감지·사용자 알림 경로가 필요하다. | P2 |
| REQ-F-091 | 클래스별 정밀도·재현율·F1 자동 산출 | `export.py:77` (정확도만) | 없음 | 중 | 혼동 행렬 기반 정밀도·재현율·F1 산출과 0분모 표기 규칙이 필요하다. | P3 |
| REQ-F-092 | 혼동 행렬 집계 분리 | `현황분석.md §84` (행·열 정의 없음) | 없음 | 중 | 실제 클래스 행·예측 클래스 열 정의를 고정하고 Golden/현장 분리 집계를 적용한다. | P3 |
| REQ-F-093 | Bleed 후보 정밀도·재현율 측정 | `현황분석.md §85` (Bleed 자체 없음) | 없음 | 중 | 눈가림 운영자 판정 표본 기준의 정밀도·재현율을 기록하고 첫 몇 릴리스는 기준선을 수립한다. (Phase 1에서 수식을 "신설"하는 성격이라 초판 치명→중 격하; 상위 REQ-F-030에 종속) | P4 |
| REQ-F-094 | Bleed 수식 A/B 비교·확정 | `현황분석.md §85` (수식 미정의) | 없음 | 중 | 수식 A·B 비교·민감도 분석·확정 승인 이벤트를 Phase 1 산출물로 연결한다. (초판 치명→중 격하; 상위 REQ-F-030·031의 선행 과제) | P4 |
| REQ-F-095 | Bleed 제외 가역성 | `현황분석.md §85` (제외 자체가 없음) | 없음 | 경 | 제외 취소·재활성화 승인 이벤트와 과거 릴리스 메타 불변 규칙이 필요하다. | P4 |
| REQ-F-096 | 자동 반복 종료 정책 | `auto_orchestrator.py:304-345` (상한만, 종료 사유 분류 없음) | 부분구현 | 중 | 목표 충족·상한·악화·정체 4종 종료 사유 전환 기록과 자동 재큐잉 차단이 필요하다. | P5 |
| REQ-F-097 | ❗ 동의 철회 시 영향 자료 반영 | `db/migration` (동의 메타 없음) | 없음 | 치명 | 철회 이벤트별 영향 범위·처리 결과 기록과 재사용 차단·대체 처리 경로가 필요하다. | P1·P6 |

### 4.2 비기능(NF) (17건)

| REQ_ID | 제목 요약 | v3 현황 (경로:줄 또는 §) | GAP | 심각도 | v4 보완 방향 | 영향 P |
|---|---|---|---|---|---|---|
| REQ-NF-001 | 설정 반영 성능 목표 | `현황분석.md §112-116` (측정 자체 없음) | 없음 | 경 | 지연 측정 체계가 필요하다. 수치는 Phase 2 Cycle 확정. | P2 |
| REQ-NF-002 | 간섭 조회 응답 성능 목표 | `현황분석.md §88` (조회 화면 자체 없음) | 없음 | 경 | 표준 페이지·부하 조건에서 응답 측정 지표가 필요하다. 수치는 Phase 2 Cycle 확정. | P7 |
| REQ-NF-003 | 재현성 | `server/lfm-server/app/trainer/core.py:195-204` (스냅샷 TEST 가변) | 없음 | 중 | Golden Set·전처리 계약·실행 라이브러리 버전 고정으로 동일 조건 재평가 결과를 보장한다. | P1 |
| REQ-NF-004 | 양자화 전환 범위 밖 | `server/lfm-server/app/trainer/export.py:22-25` (Float32 운영 중) | 부분구현 | 경 | Float32 유지 선언과 변환 경로 차이 측정(REQ-F-086)만 남긴다. | P1 |
| REQ-NF-005 | 기술 스택 유지 | `현황분석.md §29` (Flutter·FastAPI·Spring Boot·React/Vite 유지 중) | 부분구현 | 경 | 교체 금지를 범위 외로 선언하고 라이브러리 갱신 예외는 이력에 남긴다. | P8 |
| REQ-NF-006 | ❗ 어드민 화면 유지보수성 | `frontend/src/main.jsx:114·115·116·120` (활성 DOM 감시 4개) + 외부 `.js` 10종 | 부분구현 | 치명 | DOM 직접 패치 파일 전량 폐기와 컴포넌트·테스트 가능한 구조 전환을 강제한다. (초판 "왜곡"→"부분구현": 초기 설계 자체는 React 기반, 유지 과정의 기술 부채) | P8 |
| REQ-NF-007 | 관측 가능성 | `현황분석.md §131` (감사 원장 부재) | 부분구현 | 중 | 파이프라인 실행·설정·승인 이벤트를 구조화 로그·감사 원장에 연결한다. | P_공통 |
| REQ-NF-008 | 확장성 측정 기준선 | `현황분석.md §111` (측정 체계 없음) | 없음 | 경 | 클래스·이미지·동시 실행·조회 페이지 크기별 기준선 측정 체계가 필요하다. | P5·P7 |
| REQ-NF-009 | 가용성 측정 체계 | `server/lfm-server/app/main.py` (`/health` 하나만) | 부분구현 | 경 | 서비스별 상태 체크·업타임 수집 체계와 측정 창이 필요하다. | P_공통 |
| REQ-NF-010 | 처리 성능 기준선 | `현황분석.md §111` (측정 체계 없음) | 없음 | 경 | 데이터 규모·동시성별 처리량·완료 시간·오류율 기준선 측정 결과를 보존한다. | P5·P7·P8 |
| REQ-NF-011 | 가용성 목표·복구 지표 | `현황분석.md §267` (목표 미정의) | 없음 | 경 | 서비스별 가용성 창·장애 감지·복구 목표·백업 복원 주기가 필요하다. | P_공통 |
| REQ-NF-012 | 보안 요구 통합 추적 | `현황분석.md §62,125` (보안 체계 분산) | 없음 | 중 | 역할별 허용 행위·보호·감사 확인을 보안 요구 목록으로 통합 추적한다. | P_공통 |
| REQ-NF-013 | 지원 런타임·실행 경로 버전 호환성 | `server/compose.yml`·`requirements.txt` (버전 조합 시험 결과 없음) | 없음 | 경 | 버전 조합 호환 시험 결과를 저장한다. | P1·P7·P8 |
| REQ-NF-014 | 유지보수성 기준 | `server/` 하위 `tests_v014.py ~ tests_v024.py` 11개 파편 회귀 테스트 존재, 통합·CI 체계 없음 | 부분구현 | 경 | 파편 테스트의 통합 대상·폐기 대상 분류와 핵심 흐름 회귀 시험 유지가 필요하다. | P8 |
| REQ-NF-015 | 배포 환경 이식성 | `server/compose.lfm-public.example.yml` (단일 환경 예시만) | 부분구현 | 경 | 이식 조합별 결과를 기록한다. | P8 |
| REQ-NF-016 | 사용성 시나리오 평가 | `현황분석.md §88` (평가 체계 없음) | 없음 | 경 | 대표 운영 작업 시나리오별 성공률·완료 시간·오류 복구 평가가 필요하다. | P7·P8 |
| REQ-NF-017 | 요구사항 검증 커버리지 | `현황분석.md §131` (검증 연결 없음) | 없음 | 경 | 필수 요구의 미검증 비율 0% 체계와 추적 교차표 자동 검사가 필요하다. | P_공통 |

### 4.3 데이터(D) (18건)

| REQ_ID | 제목 요약 | v3 현황 (경로:줄 또는 §) | GAP | 심각도 | v4 보완 방향 | 영향 P |
|---|---|---|---|---|---|---|
| REQ-D-001 | 이미지 콘텐츠 해시 | `server/lfm-server/app/platform.py:47-85` (sha256 컬럼 존재) | 부분구현 | 중 | 이미지 레코드 전역에 SHA-256을 강제하고 저장 객체 해시 일치 검증을 추가한다. | P1·P5·P6 |
| REQ-D-002 | Snapshot 불변성 | `server/lfm-server/app/platform.py:41-104` (스냅샷 불변 구현 완료) | 부분구현 | 경 | 저장소 직접 조작 차단 정책을 명문화하고 반복 시 새 스냅샷 식별자 발급을 유지한다. | P5·P8 |
| REQ-D-003 | ❗ Golden Set 버전·해시 보존 | `server/lfm-server/app/trainer/core.py:195-204` (TEST가 Golden 역할을 못함) | 없음 | 치명 | Golden Set(버전·해시·항목) 데이터 모델과 해시 중복 차단이 필요하다. | P1 |
| REQ-D-004 | 혼동 행렬 보존기간 | `현황분석.md §84` (혼동 행렬 자체 부재) | 없음 | 중 | 기본 보존기간(수치는 Phase 2 Cycle 확정)과 조회 가능성을 보장한다. | P3·P4·P7 |
| REQ-D-005 | ❗ 격리 저장소 분리 | `현황분석.md §87` (격리 저장소 없음) | 없음 | 치명 | 별도 경로·네임스페이스·접근 권한의 격리 저장소가 필요하다. | P6 |
| REQ-D-006 | 라벨 이력 보존 | `db/migration/V009` (라벨 이력 테이블 없음) | 없음 | 중 | 이전/신규 라벨·사유·검토자·승인 식별자·원본 이벤트·시각 분류 보존을 강제한다. | P5·P6 |
| REQ-D-007 | Snapshot 매니페스트 해시 일치 | `server/lfm-server/app/platform.py:87-104` (`manifest_sha256` 저장·생성 중) | 부분구현 | 경 | 학습 진입 전 저장 객체 해시 일치를 Gate로 두고 불일치 시 재시도 정책을 문서화한다. | P5·P8 |
| REQ-D-008 | 설정 변경 원자성 | `db/migration/V009` (단일 레코드 정책, 부분 반영 가능) | 부분구현 | 중 | 범주 단위 트랜잭션과 실패 시 전체 복원·실패 이벤트 기록이 필요하다. | P2 |
| REQ-D-009 | ❗ 현장 피드백 저장소 분리 | `현황분석.md §102` (피드백 저장소 없음) | 없음 | 치명 | 릴리스·설치 토큰·이벤트 식별자를 필수로 하는 분리 저장소가 필요하다. | P1 |
| REQ-D-010 | 릴리스 메타 산출물 | `server/lfm-server/app/release_builder.py:62-67` (매니페스트 존재, Golden·동의 계열 해시 미흡) | 부분구현 | 중 | 모델·전처리·라벨·동의·Golden의 다계열 해시 보존이 필요하다. | P1·P4·P8 |
| REQ-D-011 | 지원 기기·OS 조합 버전 | `현황분석.md §104` (조합 버전 이력 없음) | 없음 | 경 | 조합 버전 이력·미지원 조합 결과 분리 집계 체계가 필요하다. | P1 |
| REQ-D-012 | 라벨 노이즈 정화 기록 | `auto_orchestrator.py:348-439` (`last_loss`만 기록, 도구·버전·점수 없음) | 부분구현 | 경 | 탐지 도구·버전·점수·원 라벨·검토 결과·사유 분류 보존이 필요하다. | P5 |
| REQ-D-013 | 원본 삭제·이동 흔적 | `server/lfm-server/app/platform.py` (파일 삭제 시 삭제 흔적 기록 없음) | 없음 | 중 | 해시·출처·삭제 시각·사유·대체 참조를 가진 삭제 흔적 기록(tombstone — 삭제된 레코드의 자리 표시)이 필요하다. | P6 |
| REQ-D-014 | ❗ 데이터 삭제 요청 처리·증명 | `db/migration` (동의·삭제 처리 흐름 없음) | 없음 | 치명 | 삭제 요청별 대상·영향 범위·완료 시각·백업 만료 기록과 재사용 0건 검사가 필요하다. | P1·P6 |
| REQ-D-015 | Snapshot 구성 완전성 | `server/lfm-server/app/platform.py:87-104` (매니페스트 기본 필드 존재, 시드·설정 버전은 미흡), `trainer/data_integrity.py`가 `split_integrity.json`·`dataset_diagnostics.json` 산출 중 | 부분구현 | 경 | 입력 해시·클래스 사전 버전·분할 시드·생성기 버전·설정 버전을 매니페스트에 강제한다. | P5·P8 |
| REQ-D-016 | Golden 사용 이력 보존 | `현황분석.md §72` (Golden 없음) | 없음 | 중 | Golden 조회·평가 사용 이력과 버전 이력 보존이 필요하다. | P1 |
| REQ-D-017 | 데이터 계보 추적 | `server/lfm-server/app/release_builder.py:38-41` (릴리스→작업만 연결), `app/storage_layout.py` (저장 경로 체계가 계보 추적 기반) | 부분구현 | 중 | 파생 기록마다 원본 해시·상위 버전 식별자 참조가 필요하다. | P1·P5·P6·P8 |
| REQ-D-018 | 데이터·정책 변경 원자성 | `db/migration` (클래스 병합·삭제 트랜잭션 분리 기준 미명시) | 부분구현 | 경 | 부분 적용 금지·이전 유효 버전 유지·실패 기록 100% 체계가 필요하다. | P2·P5·P8 |

### 4.4 보안(S) (14건)

| REQ_ID | 제목 요약 | v3 현황 (경로:줄 또는 §) | GAP | 심각도 | v4 보완 방향 | 영향 P |
|---|---|---|---|---|---|---|
| REQ-S-001 | 설정 변경 감사 완전성 | `db/migration/V009:25-26` (`updated_by`·`updated_at`만, 전후값·사유 없음) | 부분구현 | 중 | 주체·전후 값·사유·결과·요청 상태까지 포함하는 설정 변경 원장이 필요하다. | P2 |
| REQ-S-002 | ❗ 승인 이벤트 영속화 | `현황분석.md §167` (승인 이벤트 자체 없음) | 없음 | 치명 | 모든 승인 유형에 대한 승인 이벤트 데이터 모델이 필요하다. | P2·P4·P6·P8 |
| REQ-S-003 | ❗ feeder 접근 토큰 보호 | `feeder/lib/main.dart:22-23` (`SharedPreferences` 평문 저장) | 왜곡 | 치명 | 기기 보안 저장소로 토큰 저장 경로를 바꾼다. | P1·P_공통 |
| REQ-S-004 | 디바이스 식별자 보호 | `feeder/lib/main.dart:47` (`clientId='flutter-feeder'` 고정) | 없음 | 중 | 앱 설치별 랜덤 토큰 발급과 운영체제 전역 식별자 수집 0건을 강제한다. | P1 |
| REQ-S-005 | ❗ 사용자 동의 상태 보존 | `현황분석.md §197` (동의 플래그 자체 없음) | 없음 | 치명 | 동의 메타·유효 검사와 미동의·만료 이벤트 0건 편입 체계가 필요하다. | P1·P6 |
| REQ-S-006 | 승인 권한 분리 | `server/admin-server/backend/.../SecurityConfig.java` (단일 기본 인증, 역할 분리 없음) | 없음 | 중 | 실행 주체·승인 주체를 역할 수준에서 분리하고 긴급 예외는 감사로 남긴다. | P_공통 |
| REQ-S-007 | 어드민 접근 통제 | `server/admin-server/backend/.../AdminController.java` (기본 인증만, 역할 기반 권한 없음) | 부분구현 | 중 | 모든 상태 변경 작업에 인증·권한 검사를 분리 적용하고 우회 경로를 차단한다. | P_공통 |
| REQ-S-008 | 민감 정보 로그 마스킹 | `server/lfm-server/app/main.py` (로그 마스킹 미확인) | 부분구현 | 경 | 토큰·사진 링크·식별자의 로그 마스킹 또는 해시화가 필요하다. | P_공통 |
| REQ-S-009 | ❗ 동의 메타 기록 | `db/migration` (사용자·목적·시각·철회 메타 없음) | 없음 | 치명 | 동의 메타 분류 전체 기록과 미동의 편입 0건 검사가 필요하다. | P1 |
| REQ-S-010 | 역할 기반 권한 체계 | `server/admin-server/backend/.../SecurityConfig.java` (단일 역할) | 없음 | 중 | 역할 기반 권한(RBAC — 역할·접근 권한 매핑)으로 읽기·검토·설정 변경·승인·릴리스 권한을 분리하고 부여·회수 이력을 남긴다. | P_공통 |
| REQ-S-011 | 승인 상태 전이 기록 | `현황분석.md §167` (승인 상태 전이 없음) | 없음 | 중 | 요청·승인·거부·취소·만료 상태를 기록하고 대상 변경 시 재사용을 차단한다. | P2·P4·P6·P8 |
| REQ-S-012 | 감사 로그 보존·무결성 | `server/lfm-server/app/main.py` (로그 보존 정책 미정) | 없음 | 중 | 감사 로그 유형별 보존기간·읽기 권한·무결성 검증(해시 체인 등) 체계가 필요하다. | P_공통 |
| REQ-S-013 | 인증·세션·비밀값 보호 | `server/admin-server/backend/.../SecurityConfig.java` (세션 만료·비밀값 교체 정책 미명시) | 부분구현 | 경 | 실패 경로 접근 차단·세션 만료·비밀값 교체·전송 보호 정책이 필요하다. | P_공통 |
| REQ-S-014 | 데이터 최소화·목적 제한 | `db/migration` (피드백·격리 필드 목적 매핑 없음) | 없음 | 중 | 수집 필드 목적별 최소화와 만료·철회 후 식별 정보 잔존 0건 검사가 필요하다. | P1·P6 |

### 4.5 운영(O) (14건)

| REQ_ID | 제목 요약 | v3 현황 (경로:줄 또는 §) | GAP | 심각도 | v4 보완 방향 | 영향 P |
|---|---|---|---|---|---|---|
| REQ-O-001 | 상태 전이 흐름 조회 | `server/lfm-server/app/main.py` (`/jobs`·`/releases` 단계별 조회 분산) | 부분구현 | 중 | 실행·릴리스 단일 조회로 모든 단계 상태를 반환하는 경로가 필요하다. | P8 |
| REQ-O-002 | 실패 사유 보존 | `server/lfm-server/app/auto_orchestrator.py:300` (예외 메시지만 반환, 코드 분류 없음) | 부분구현 | 중 | 분류 가능한 실패 코드·사용자 설명·내부 원인 참조 분류를 영속한다. | P5·P8 |
| REQ-O-003 | 재시도 운영 관측 | `db/migration/V009:55-56` (`prune_round`·`parent_job_id` 존재) | 부분구현 | 경 | 재시도 횟수·최종 상태를 통합 조회할 수 있도록 운영 관측 지표가 필요하다. | P8 |
| REQ-O-004 | 분기 리포트 자동 생성 | `server/lfm-server/app/quality_report.py` (학습 리포트만, 분기 자동화 없음) | 없음 | 중 | 분기 종료 후 기한 내 자동 생성·전달 경로와 지연 사유 기록이 필요하다. | P7·P8 |
| REQ-O-005 | 백업·보존 | `server/compose.yml` (단일 MySQL, 백업 전략 미명시) | 없음 | 경 | 혼동·격리·Golden·릴리스 메타 보존기간 설정 가능·백업 복원 테스트 통과가 필요하다. | P_공통 |
| REQ-O-006 | 모니터링·알림 | `현황분석.md §76-77` (알림 체계 없음) | 없음 | 경 | 품질 임계값·릴리스 활성화·실패·안전 중단 4종 이벤트 알림 채널이 필요하다. | P2·P5·P8 |
| REQ-O-007 | ❗ 장애 롤백 기본 | `server/lfm-server/app/release_builder.py` (활성 전환 후 복귀 함수 부재) | 없음 | 치명 | 이전 승인 릴리스로 되돌리는 롤백 기능과 감사 원장 기록이 필요하다. | P8 |
| REQ-O-008 | 배포 재현 | `server/lfm-server/app/release_builder.py:62-67` (매니페스트 존재, Golden·전처리 해시 미포함) | 부분구현 | 중 | 모델·전처리·라벨·Golden 다계열 해시를 포함한 재배포 재현 체계가 필요하다. | P1·P8 |
| REQ-O-009 | 3일 이상 즉시 조회 로그 | `server/lfm-server/app/main.py` (로그 보존 정책 미정) | 없음 | 중 | 대상 로그 유형별 조회 가능성과 만료 시각 기록이 필요하다. | P_공통 |
| REQ-O-010 | 동시·재전송 멱등성 강화 | `server/lfm-server/app/platform.py:41-91` (`clientRequestId` 일부 존재, 전역 적용 미흡) | 부분구현 | 중 | 스냅샷·학습·릴리스 활성화의 중복 판단 키를 공통 규약으로 통일한다. | P5·P8 |
| REQ-O-011 | 분기 리포트 기한·수정본 이력 | `현황분석.md §43` (분기 자동화 없음) | 없음 | 경 | 기한 내 생성·지연 사유·수정본 버전 100% 보존 체계가 필요하다. | P7·P8 |
| REQ-O-012 | 롤백 승인·결과 대조 | `현황분석.md §125` (롤백 승인·대조 없음) | 없음 | 중 | 이전 활성 릴리스·복귀 승인·복귀 결과 대조 분류를 영속한다. | P2·P8 |
| REQ-O-013 | 배포 산출물·환경 추적 | `server/lfm-server/app/release_builder.py:62-67` (매니페스트 존재, 환경 추적 미흡) | 부분구현 | 중 | 후보 산출물 해시·환경 기록과 실패 시 기존 활성본 유지 100% 체계가 필요하다. | P1·P8 |
| REQ-O-014 | 요구사항-교차표 자동 검사 | `docs/산출물/phase0/02_요구사항_상세_리스트_감사리포트_codex.md §5` (수동 감사) | 없음 | 경 | 요구 식별자·관련 P 추적 교차표 자동 생성·검사 스크립트와 자동화 체계 연결이 필요하다. | P_공통 |

### 4.6 제약(C) (7건)

C(제약)는 범위 선언 성격이라 일반 GAP 유형 5종이 완전히 부합하지 않음. 모두 "범위 외 선언으로 충족" 성격이며 심각도는 "경"으로 수렴.

| REQ_ID | 제목 요약 | v3 현황 (경로:줄 또는 §) | GAP | 심각도 | v4 보완 방향 | 영향 P |
|---|---|---|---|---|---|---|
| REQ-C-001 | 범위 외 — 양자화 전환 | `server/lfm-server/app/trainer/export.py:22-25` (Float32 운영 중) | 부분구현 | 경 | Float32 유지·양자화 작업 0건 선언으로 범위를 분리한다. | P1 |
| REQ-C-002 | 범위 외 — feeder 프레임워크 재작성 | `feeder/pubspec.yaml` (Flutter 유지 중) | 부분구현 | 경 | Flutter 유지를 공식 선언한다. | P_공통 |
| REQ-C-003 | 범위 외 — 서버 언어·프레임워크 교체 | `server/lfm-server`·`admin-server` (Python·Spring 유지 중) | 부분구현 | 경 | Python FastAPI·Spring Boot 유지를 공식 선언한다. | P_공통 |
| REQ-C-004 | 범위 외 — DB 엔진 교체 | `server/compose.yml` (MySQL 8 유지 중) | 부분구현 | 경 | MySQL 유지를 공식 선언한다. | P_공통 |
| REQ-C-005 | 범위 외 — Admin 프레임워크 제거 | `server/admin-server/frontend/package.json` (Vite + React 유지 중) | 부분구현 | 경 | Vite + React 유지를 공식 선언하고 DOM 패치 제거는 REQ-NF-006으로 처리한다. | P8 |
| REQ-C-006 | 범위 외 — 최종 기술 선택 | `현황분석.md §206` (Phase 2 결정 대상) | 없음 | 경 | 데이터 모델·권한·기기 지원 조합·법무 정책·용량·배포 전송 규약 최종 기술 선택을 Phase 2로 분리한다. | P_공통 |
| REQ-C-007 | 범위 외 — 영양 데이터 개편 | `server/lfm-server/app/trainer/nutrition_db.py` (유지 중), feeder USDA 조회 유지 | 부분구현 | 경 | 품질 회귀 루프와 연결되지 않는 영양 데이터 개편을 범위에서 제외한다. | P_공통 |

## 5. v3 보유 자산 (유지·확장 가능)

Phase 2·3에서 재사용·확장할 수 있는 v3 모듈·함수·스키마 목록. 폐기 여부는 §6에서 별도 정리.

### 5.1 학습·릴리스 산출물

- `reference/healthpiard-lfm.v3/server/lfm-server/app/trainer/core.py:150-361` — 2단계 학습 루프와 `split_integrity.json`·`dataset_diagnostics.json` 산출
- `reference/healthpiard-lfm.v3/server/lfm-server/app/trainer/export.py:22-25` — Float32 TFLite 변환 (양자화 없이 운영 중, REQ-NF-004와 정합)
- `reference/healthpiard-lfm.v3/server/lfm-server/app/trainer/export.py:39-67` — Keras↔TFLite 일치율·클래스별 holdout 산출 → 디바이스 재현 평가(REQ-F-004)로 확장 가능
- `reference/healthpiard-lfm.v3/server/lfm-server/app/release_builder.py:38-71` — 릴리스 매니페스트·해시·산출물 구조 → 다계열 해시 추가로 REQ-D-010·REQ-O-008 충족
- `reference/healthpiard-lfm.v3/server/lfm-server/app/release_builder.py:62-67` — 전처리 입력 규약(scale/offset/resize/padding/exifTranspose/contractVersion) → REQ-F-003·REQ-F-016 기반
- `reference/healthpiard-lfm.v3/server/lfm-server/app/release_builder.py:20-30` — 스냅샷 기반 라벨 맵 (유지·보강 대상; Golden 호환성 검사와 Bleed 제외 결정 레이어로 보강)

### 5.2 파이프라인·스냅샷

- `reference/healthpiard-lfm.v3/server/lfm-server/app/platform.py:41-104` — 스냅샷 생성·매니페스트 해시·불변성 (REQ-D-002·REQ-D-007)
- `reference/healthpiard-lfm.v3/server/lfm-server/app/auto_orchestrator.py:220-345` — 자동 재큐잉·반복 상한 (REQ-F-041·REQ-F-096)
- `reference/healthpiard-lfm.v3/server/lfm-server/app/auto_orchestrator.py:348-439` — 노이즈 의심 플래그·last_loss 기록 (REQ-D-012의 부분 기반)
- `reference/healthpiard-lfm.v3/server/lfm-server/app/trainer/data_integrity.py` — TRAIN/VAL/TEST 분할 무결성 진단, `split_integrity.json`·`dataset_diagnostics.json` 산출 → REQ-D-015(Snapshot 완전성)·REQ-D-017(계보 추적)의 기반
- `reference/healthpiard-lfm.v3/server/lfm-server/app/trainer/tensor_cache.py` — TEST 텐서 사전 빌드 → Golden Set 재평가 캐시로 전환 가능
- `reference/healthpiard-lfm.v3/server/lfm-server/app/worker.py` — 학습 하위 프로세스 실행기 → 재시도·멱등 키 바인딩(REQ-F-071) 확장 기반
- `reference/healthpiard-lfm.v3/server/lfm-server/app/storage_layout.py` — 저장 경로 체계 → 격리 저장소(REQ-F-050)·계보 추적(REQ-D-017)과 직결
- `reference/healthpiard-lfm.v3/server/lfm-server/app/training_dataset.py` — 데이터셋 구성 → 반복 수렴 지표(REQ-F-042) 입력 기반

### 5.3 데이터 모델

- `reference/healthpiard-lfm.v3/server/lfm-server/db/migration/V001·V002·V003·V008` — food_class·image_object·image_quality·dataset_snapshot·training_job·model_release 기본 테이블 (V004~V007은 부재)
- `reference/healthpiard-lfm.v3/server/lfm-server/db/migration/V009__auto_pipeline_and_human_paths.sql:4-27` — pipeline_policy 테이블 (품질 Gate·pruning 임계·auto_activate_release·quarantine_retention_days까지 포함한 사실상의 "정책 저장소"). REQ-F-011의 단일 설정 저장소를 신설할 때 **이 테이블을 확장 기반**으로 삼아 환경변수·UI 리터럴을 흡수한다
- `reference/healthpiard-lfm.v3/server/lfm-server/db/migration/V009:14-15` — `class_delta_trigger=5`, `image_delta_trigger=300` (자동 반복 트리거 임계가 DB화됨, REQ-F-041의 기반)
- `reference/healthpiard-lfm.v3/server/lfm-server/db/migration/V009:19-22` — `prune_min_loss`·`prune_max_confidence`·`max_prune_ratio`·`max_auto_prune_rounds` (라벨 노이즈 정화 임계가 DB화됨, REQ-F-043·044의 기반)
- `reference/healthpiard-lfm.v3/server/lfm-server/db/migration/V009:24` — `quarantine_retention_days=3` (격리 보존기간 필드 선존재, REQ-F-050의 부분 기반)
- `reference/healthpiard-lfm.v3/server/lfm-server/db/migration/V009:37-52` — image_object/image_quality에 phash·blur_score·pred_class_id·is_noisy_suspect 컬럼 (Bleed·노이즈 정화 기반)

### 5.4 수집·어드민

- `reference/healthpiard-lfm.v3/feeder/lib/main.dart:20-52` — Flutter 수집·USDA·Wikimedia 조회 틀 → 테스트 모드(REQ-F-074) 추가 기반
- `reference/healthpiard-lfm.v3/server/admin-server/backend/.../AdminController.java` — 프록시·권한 체크 틀 (역할 기반 권한 확장 기반, REQ-S-010)
- `reference/healthpiard-lfm.v3/server/admin-server/backend/.../BulkQualityService.java` — 일괄 품질 승인 흐름 (REQ-F-081·S-006 확장 기반)
- `reference/healthpiard-lfm.v3/server/admin-server/backend/.../TrainingProgressService.java` — 학습 진행률 조회 (REQ-F-070·O-001 확장 기반)
- `reference/healthpiard-lfm.v3/server/admin-server/backend/.../TrainingLogService.java` — 학습 로그 조회 (REQ-O-002·O-009 확장 기반)
- `reference/healthpiard-lfm.v3/server/admin-server/frontend/src/main.jsx:76-112` — 승인·스냅샷·학습·릴리스 기본 화면 (재구성 대상이지만 메뉴 구조 자체는 유지)
- `reference/healthpiard-lfm.v3/server/importer` — 디렉토리 일괄 적재 (REQ-F-040 기반)

### 5.5 전처리 계약 (신설 — 감사 §3 필수 반영)

- `reference/healthpiard-lfm.v3/server/lfm-server/app/inference_contract.py` — **feeder·서버·모바일 세 지점 공유 전처리 계약의 레퍼런스 구현**. `CONTRACT_VERSION=3` 상수와 `preprocess_image`·`batch_for_interpreter`·`output_probabilities`·`predict_tflite`·`predict_keras`·`class_entries` 함수. `release_builder.py:67`의 `contractVersion:3`과 1:1 대응. REQ-F-003(전처리 계약 일치화)·REQ-F-016(모델 메타 고정 전처리)의 **유일한 기준 구현**이자 테스트 벡터 설계의 레퍼런스

## 6. 교체·보강 대상

v4에서 제거·대체·재구성되어야 할 v3 자산 목록. (일부 항목은 "구조 유지, 로직 추가" 성격이므로 §5의 유지 항목과 구별)

- **Admin 화면 DOM 감시 패치 전량 (REQ-NF-006 치명)**: `reference/healthpiard-lfm.v3/server/admin-server/frontend/src/main.jsx:114·115·116·120`의 활성 MutationObserver **4개** + 외부 `.js` **10종** (`class-delete-enhancement.js`, `class-status-filter.js`, `image-review-enhancements.js`, `job-final-metrics.js`, `job-import-all-classes.js`, `job-import-cleanup.js`, `job-import-merge-metrics.js`, `job-import-metrics.js`, `job-release-enhancements.js`, `quality-test-enhancement.js`) — DOM 직접 패치는 선택자 변경에 취약하고 테스트 불가. 감사 §5·감사 §3 필수 반영으로 2종(class-status-filter.js, job-final-metrics.js) 추가 열거
- **pipeline_policy 분산 저장과 환경변수 혼용 (REQ-F-011 치명)**: `server/lfm-server/app/trainer/export.py:12-18`의 `MIN_RELEASE_HOLDOUT_ACCURACY`·`MAX_TFLITE_ABSOLUTE_ERROR`·`MIN_TOP1_AGREEMENT`·`MIN_RELEASE_TOP3_ACCURACY`·`MIN_HOLDOUT_PER_CLASS`·`MIN_CLASS_HOLDOUT_ACCURACY` 환경변수 사용 전량 → `pipeline_policy`를 확장 기반으로 삼아 단일 설정 저장소로 통합
- **UI 하드코딩 품질 임계값 (REQ-F-011·REQ-F-013)**: `server/admin-server/frontend/src/main.jsx:116`의 `.7`(70%) 필터 리터럴, `main.jsx:120`의 `.9`(90%) 경고 리터럴 → 설정 저장소 조회로 교체
- **자동 활성화 기본 TRUE (REQ-F-017·REQ-F-083)**: `server/lfm-server/db/migration/V009__auto_pipeline_and_human_paths.sql:23` `auto_activate_release BOOLEAN NOT NULL DEFAULT TRUE` → 기본 FALSE + 운영자 승인 이벤트 필수
- **스냅샷별 TEST 생성 기반 평가 (REQ-F-001·REQ-NF-003)**: `server/lfm-server/app/trainer/core.py:195-204`의 `get_rows('TEST')` 기반 평가 (릴리스 간 동일 평가 세트 없음) → Golden Set 기반 평가로 교체
- **feeder SharedPreferences 평문 토큰 저장 (REQ-S-003)**: `feeder/lib/main.dart:22-23` → 기기 보안 저장소로 이관
- **feeder clientId 상수 `'flutter-feeder'` (REQ-S-004)**: `feeder/lib/main.dart:47` → 설치별 랜덤 토큰으로 교체
- **export.py 내부 품질 Gate 하드코딩 (REQ-F-010·REQ-F-011)**: `server/lfm-server/app/trainer/export.py:9-18`의 `min_accuracy`·`tolerance`·`min_agreement`·`min_top3`·`min_per_class`·`min_class_accuracy` 기본값 → 설정 저장소 조회로 교체
- **스냅샷 클래스만으로 라벨 맵 생성 (REQ-F-085·REQ-F-031 — 구조 유지·로직 추가)**: `server/lfm-server/app/release_builder.py:20-30` → Golden 호환성 검사와 Bleed 제외 결정 레이어로 보강 (§5.1 유지 자산과 중복 언급되나, 보강 지점임을 강조하기 위해 남김)

## 7. 치명 GAP 우선순위 (Top 12)

P1~P8 초기 사이클에 직접 영향을 미치고 폐곡선 성립 자체를 가로막는 12건. §4에서 ❗ 분류와 일관하도록 초판 Top 10에 **REQ-F-003·F-004·F-011을 승격**하고, 파생 치명은 각주로 흡수.

| 순위 | REQ_ID | 사유 | 직접 영향 P | 선행·의존 관계 |
|---|---|---|---|---|
| 1 | REQ-F-001 | Golden Set 분리 보관 없음 → Lab-Field 측정축 성립 불가 | P1 전 사이클 | → F-003·F-004·F-086·F-087·F-088 선행 |
| 2 | REQ-F-002 | 현장 피드백 채널 없음 → 폐곡선 성립 불가 | P1·P5·P6 | → F-005·F-006·F-080 선행 |
| 3 | REQ-F-003 | 전처리 계약이 feeder·서버·모바일로 분리 → 측정 정합 불가 | P1 | F-001과 함께 F-016·F-086의 선행 |
| 4 | REQ-F-004 | 디바이스 런타임 재현 평가 체계 부재 → 서버-기기 Delta 측정 불가 | P1 | F-001·F-003 선행 필요 |
| 5 | REQ-F-011 | 환경변수·DB·UI 3중 중복 → 설정 저장소 단일화 전까지 P2 모든 요구가 공중에 뜸. "왜곡 6건 중 뿌리"이자 §6의 두 번째 교체 대상 | P2·P8 | → F-010·F-012·F-013·F-014·F-015·F-017·F-083 선행 |
| 6 | REQ-F-020 | 혼동 행렬 수집 자체 부재 → P3·P4·P7 데이터 기반 공백 | P3·P4·P7 | → F-021·F-022·F-030·F-031·F-091·F-092 선행 |
| 7 | REQ-F-030 | Bleed 자동 탐지 수식·데이터 전무 | P4 | F-020 선행, → F-031·F-032·F-093·F-094 선행 |
| 8 | REQ-F-050 | 격리 저장소 부재·원본 보존 규정 없음 | P6 | → F-051·F-052·F-053·F-082 선행 |
| 9 | REQ-F-070 | 5단계 상태 전이 원장 부재 → 추적성 공백 | P8 | → F-071·F-072·O-001·O-002·O-003 선행 |
| 10 | REQ-F-073 | 어드민 화면 DOM 감시 패치 누적·테스트 불가 | P7·P8 | NF-006과 동반; 시각화(F-062)의 기반 |
| 11 | REQ-F-080 | 폐곡선 통합 부재 → 플랫폼 비전 미실현 | P1·P5·P6·P8 | F-001·F-002·F-005·F-006 선행 필요 |
| 12 | REQ-S-002 | 모든 승인 이벤트 영속화 부재 | P2·P4·P6·P8 | → S-011·F-017·F-032·F-072·F-081·F-082·F-083·F-084 선행 |
| 참고 | REQ-S-005 | 동의 상태 보존 부재 → 법·윤리 리스크 | P1·P6 | S-009·D-014·F-097과 묶음 — Top 13 성격이나 S-002와 다른 축 |

**Top 12에서 명시적으로 흡수된 파생 치명**:
- REQ-F-017·F-032·F-083(승인 필수 분류·Bleed 자동 제외 승인·릴리스 활성화 승인): Top 5의 **REQ-F-011**과 Top 12의 **REQ-S-002** 해결 시 동반 해소
- REQ-F-072(단계 Gate 승인 경계): Top 9의 **REQ-F-070**과 Top 12의 **REQ-S-002** 해결 시 동반 해소
- REQ-F-031·F-082(Bleed 릴리스 제외·격리 이동 승인): Top 7의 **REQ-F-030**과 Top 8의 **REQ-F-050** 해결 시 동반 해소
- REQ-F-084(Golden 교체 승인): Top 1의 **REQ-F-001**과 Top 12의 **REQ-S-002** 해결 시 동반 해소
- REQ-F-085·086·087·088(Golden·변환·Top-1·Delta 계열): Top 1·Top 3·Top 4의 Golden·전처리·디바이스 3종 세트가 해결될 때 함께 산출
- REQ-F-097·D-003·D-005·D-009·D-014·S-003·S-009·O-007·NF-006: Top 1~12에서 영향 범위가 이미 다뤄졌거나 보안·데이터 축으로 Top 13 이하 별도 추적

**치명 재분류 결과**: 초판 39건 → 감사 반영 후 **37건** (REQ-F-093·094 치명→중 격하). 전체 치명 비율 31% → 29.4%로 보수화. 상세는 변경사유서 §4.

## 8. GAP ↔ v4 보완 계획 교차표

어느 Phase·산출물 유형에서 해당 GAP이 해결되는지 추적한다. Phase 2·3의 세부 설계 결정은 본 산출물에서 하지 않으며 방향만 기록.

| GAP_ID | 해결 Phase | 해결 산출물 유형 |
|---|---|---|
| REQ-F-001 | Phase 1 | 기능목표 명세 (AGENTS §4.1) |
| REQ-F-002 | Phase 1 | 기능목표 명세 (AGENTS §4.1) |
| REQ-F-003 | Phase 1 | 기능목표 명세 (AGENTS §4.1) |
| REQ-F-004 | Phase 1 | 기능목표 명세 (AGENTS §4.1) |
| REQ-F-005 | Phase 1 | 기능목표 명세 (AGENTS §4.1) |
| REQ-F-006 | Phase 1 | 기능목표 명세 (AGENTS §4.1) |
| REQ-F-007 | Phase 1 | 기능목표 명세 (AGENTS §4.1) |
| REQ-F-010 | Phase 2 | 아키텍처 설계 + 경로/스키마 |
| REQ-F-011 | Phase 2 | 아키텍처 설계 + 경로/스키마 |
| REQ-F-012 | Phase 2 | 아키텍처 설계 + 경로/스키마 |
| REQ-F-013 | Phase 2 | 아키텍처 설계 + 경로/스키마 |
| REQ-F-014 | Phase 2 | 아키텍처 설계 + 경로/스키마 |
| REQ-F-015 | Phase 2 | 아키텍처 설계 + 경로/스키마 |
| REQ-F-016 | Phase 2 | 아키텍처 설계 + 경로/스키마 |
| REQ-F-017 | Phase 2 | 아키텍처 설계 + 경로/스키마 |
| REQ-F-020 | Phase 2 | 아키텍처 설계 + 경로/스키마 |
| REQ-F-021 | Phase 2 | 아키텍처 설계 + 경로/스키마 |
| REQ-F-022 | Phase 2 | 아키텍처 설계 + 경로/스키마 |
| REQ-F-030 | Phase 1 | 기능목표 명세 (AGENTS §4.1) |
| REQ-F-031 | Phase 2 | 아키텍처 설계 + 경로/스키마 |
| REQ-F-032 | Phase 2 | 아키텍처 설계 + 경로/스키마 |
| REQ-F-040 | Phase 2 | 아키텍처 설계 + 경로/스키마 |
| REQ-F-041 | Phase 1 | 기능목표 명세 (AGENTS §4.1) |
| REQ-F-042 | Phase 1 | 기능목표 명세 (AGENTS §4.1) |
| REQ-F-043 | Phase 2 | 아키텍처 설계 + 경로/스키마 |
| REQ-F-044 | Phase 1 | 기능목표 명세 (AGENTS §4.1) |
| REQ-F-050 | Phase 2 | 아키텍처 설계 + 경로/스키마 |
| REQ-F-051 | Phase 2 | 아키텍처 설계 + 경로/스키마 |
| REQ-F-052 | Phase 2 | 아키텍처 설계 + 경로/스키마 |
| REQ-F-053 | Phase 2 | 아키텍처 설계 + 경로/스키마 |
| REQ-F-060 | Phase 2 | 아키텍처 설계 + 경로/스키마 |
| REQ-F-061 | Phase 2 | 아키텍처 설계 + 경로/스키마 |
| REQ-F-062 | Phase 2 | 아키텍처 설계 + 경로/스키마 |
| REQ-F-070 | Phase 2 | 아키텍처 설계 + 경로/스키마 |
| REQ-F-071 | Phase 2 | 아키텍처 설계 + 경로/스키마 |
| REQ-F-072 | Phase 2 | 아키텍처 설계 + 경로/스키마 |
| REQ-F-073 | Phase 2 | 아키텍처 설계 + 경로/스키마 |
| REQ-F-074 | Phase 1 | 기능목표 명세 (AGENTS §4.1) |
| REQ-F-080 | Phase 1 | 기능목표 명세 (AGENTS §4.1) |
| REQ-F-081 | Phase 2 | 아키텍처 설계 + 경로/스키마 |
| REQ-F-082 | Phase 2 | 아키텍처 설계 + 경로/스키마 |
| REQ-F-083 | Phase 2 | 아키텍처 설계 + 경로/스키마 |
| REQ-F-084 | Phase 2 | 아키텍처 설계 + 경로/스키마 |
| REQ-F-085 | Phase 2 | 아키텍처 설계 + 경로/스키마 |
| REQ-F-086 | Phase 1 | 기능목표 명세 (AGENTS §4.1) |
| REQ-F-087 | Phase 1 | 기능목표 명세 (AGENTS §4.1) |
| REQ-F-088 | Phase 1 | 기능목표 명세 (AGENTS §4.1) |
| REQ-F-089 | Phase 2 | 아키텍처 설계 + 경로/스키마 |
| REQ-F-090 | Phase 2 | 아키텍처 설계 + 경로/스키마 |
| REQ-F-091 | Phase 2 | 아키텍처 설계 + 경로/스키마 |
| REQ-F-092 | Phase 2 | 아키텍처 설계 + 경로/스키마 |
| REQ-F-093 | Phase 1 | 기능목표 명세 (AGENTS §4.1) |
| REQ-F-094 | Phase 1 | 기능목표 명세 (AGENTS §4.1) |
| REQ-F-095 | Phase 2 | 아키텍처 설계 + 경로/스키마 |
| REQ-F-096 | Phase 2 | 아키텍처 설계 + 경로/스키마 |
| REQ-F-097 | Phase 2 | 아키텍처 설계 + 경로/스키마 |
| REQ-NF-001~017 | Phase 2 | 품질 속성 기준선 설계 |
| REQ-D-001~018 | Phase 2 | 데이터 모델·보존 설계 |
| REQ-S-001~014 | Phase 2 | 보안·동의·감사 설계 |
| REQ-O-001~014 | Phase 2·3 | 운영 절차·관측 구현 |
| REQ-C-001~007 | Phase 0·2 | 범위 선언 + Phase 2 재확인 |

## 9. 결론 및 권고

### 9.1 전체 GAP 통계 요약

- 전체 요구: **126건** (CSV 기준)
- GAP 유형 분포 — 없음 **68건**, 부분구현 **50건**, 왜곡 **4건**, 중복 **1건**, 충돌 **3건**
- 심각도 분포 — 치명 **37건** (29.4%), 중 **53건** (42.1%), 경 **36건** (28.6%)
- '없음' 비율 54% + '부분구현' 40% = **94%가 신설 또는 대규모 보강**. v4는 **단순 버그 수정이 아니라 사실상 재구축에 가까운 품질 플랫폼 구축**으로 접근해야 하며, Phase 1·2 공수 산정의 전제가 된다 (사용자 메모리 `project_healthpiard_platform_vision` 정합)
- '왜곡' 유형 4건(REQ-F-017·032·072, REQ-S-003)은 설계 방향 자체가 어긋나므로 **보강이 아닌 재설계**가 필요하며, 모두 치명 심각도에 해당. 초판에 비해 REQ-F-073·REQ-NF-006은 "유지 과정의 기술 부채"로 재해석하여 부분구현(치명)으로 격하
- '중복/충돌' 4건(REQ-F-011·013·014·015)은 모두 품질 임계값·설정 저장소에 집중되어 있어 **REQ-F-011(단일 기준 저장소)** 해결 시 동시에 정리됨 (Top 12의 5위)

### 9.2 Phase 1 기능정의 커버리지

Phase 1 기능정의 문서(현황분석 §6 및 §4.1)는 아래 4대 축을 중심으로 요구사항을 다음과 같이 커버한다.

- **P1 Lab→Field 측정축** — 11건: REQ-F-001·002·003·004·005·006·086·087·088, REQ-NF-003, REQ-D-003
- **P4 Bleed 수식** — 2건: REQ-F-093·094 (수식 A·B. 초판 치명 → 감사 반영 중)
- **P5 자동 반복 수렴** — 4건: REQ-F-041·042·044·096
- **P1·P5·P6 폐곡선** — 3건: REQ-F-074·080·097
- **분기 리포트 정의** — 1건: REQ-F-007 (운영 자동화는 REQ-O-004·011)

위 영역 합산 21건이 Phase 1에서 기능 수식·기준·흐름 수준으로 정의되며, 나머지 105건은 Phase 2 아키텍처·스키마·절차·보안 설계 또는 Phase 3 구현 단계에서 다뤄진다.

### 9.3 Phase 2·3 에서 반드시 다뤄야 할 핵심 영역

각 영역 끝에 "Phase 2 Cycle 1 지시서 필수 산출물" 1~2줄 부기 (감사 개선 §9.3 반영).

1. **단일 설정 저장소 + 조회·수정·이력 경로**: REQ-F-010·011·012·089·090 및 REQ-D-008·018. 환경변수·DB·UI 3중 중복을 하나의 기준 저장소로 통합하는 결정이 P2·P8 다수 요구의 전제
   - 필수 산출물: `pipeline_policy` 확장안 데이터 모델, 조회·수정·이력 경로 규약 2종
2. **승인 이벤트 데이터 모델과 상태 전이**: REQ-S-002·011 + REQ-F-017·032·072·081·082·083·084. 품질 Gate와 승인 Gate를 별도 상태로 분리하는 설계가 운영 안전성의 핵심
   - 필수 산출물: 승인 이벤트 데이터 모델, 상태 전이 다이어그램, 승인 유형 ↔ 상태 결합 교차표
3. **Golden Set + 전처리 계약 + 디바이스 평가의 3종 세트**: REQ-F-001·003·004·016 + REQ-D-003·016. Lab-Field 측정축 전체가 이 세트 위에 구축되므로 Phase 2에서 3종을 함께 설계해야 함
   - 필수 산출물: Golden Set 저장소 데이터 모델, `inference_contract.py` 확장안, 디바이스 재현 평가 프로토콜
4. **혼동 행렬 데이터 레이어**: REQ-F-020·021·022·091·092 + REQ-D-004. P3·P4·P7은 데이터 모델부터 신설이며, 릴리스·현장 자료 분리 집계와 보존기간 설계가 필수
   - 필수 산출물: 혼동 행렬 데이터 모델, 집계 규약, 보존기간 정책
5. **격리 저장소 + 원본 삭제 흔적 + 동의/삭제 처리**: REQ-F-050·051·052·053·082 + REQ-D-005·013·014 + REQ-S-005·009·014 + REQ-F-097. 법·윤리·운영 요구가 결합된 영역으로 Phase 2에서 통합 설계
   - 필수 산출물: 격리 저장소 데이터 모델, 삭제 흔적·동의 메타 데이터 모델, 삭제 요청 처리·증명 흐름
6. **어드민 화면 재구성 + feeder 테스트 모드**: REQ-F-073·074 + REQ-NF-006·016. DOM 감시 전량 폐기와 Flutter 테스트 화면 추가는 Phase 3의 가장 큰 공수 영역이며 보수적 산정 필요
   - 필수 산출물: 어드민 화면 컴포넌트 구조 설계, 테스트 모드 화면 흐름
7. **파이프라인 상태 전이 원장 + 멱등성 + 롤백**: REQ-F-070·071·072 + REQ-O-001·002·003·007·010·012·013. 운영·감사·재배포 재현의 기반
   - 필수 산출물: 상태 전이 원장 데이터 모델, 멱등 키 규약, 롤백 결정 레이어

### 9.4 분기 리포트 자동화 체인 (감사 개선 §4.5)

REQ-F-007(분기 리포트 5종) → REQ-O-004(자동 생성) → REQ-O-011(기한·수정본 이력). Phase 1에서 리포트 구성 정의 → Phase 2에서 생성·전달 경로 → Phase 3에서 수정본 이력. 분기 리포트는 **폐곡선의 산출물**이자 **다음 분기 사전학습의 입력**이므로 체인 전체가 끊어지면 안 된다.

### 9.5 다음 단계

- Phase 0 Gate 통과 후 Phase 1 Cycle 1 지시서에 §9.2의 21건 범위를 포함시키고, §9.3의 7개 핵심 영역을 Phase 2 Cycle 1 지시서에 선반영
- 치명 GAP 12건(§7)은 Phase 1·2 초안에서 설계 커버리지를 **의존 체인 순서대로** 명시적으로 확인
- `scratchpad/build_phase0_reqs.py`가 생성한 CSV·추적 교차표와 본 산출물의 REQ_ID는 1:1 대응을 유지
- 범위 제외 7건(REQ-C-001~007)은 Phase 1·2·3 검토 시 재확인
- Phase 1 사전 점검 체크리스트: 치명 12건 각각에 대해 "기능 수식·수용 기준·측정 프로토콜"이 Phase 1 산출물에 포함되는지 1:1 확인

---

## 부록 A. 출처

- `docs/산출물/phase0/01_요구사항_상세_리스트.csv` §2-127 (126 REQ 원본)
- `docs/산출물/phase0/01_요구사항_추적매트릭스.csv` (P 교차표)
- `docs/산출물/phase0/03_취합_변경사유서_claude2.md` §1-6 (변경 사유·신규 40건)
- `docs/산출물/phase0/05_GAP_분석_결과서_감사리포트_claude2_audit.md` §1-7 (감사 결함 15·누락 13·개선 11)
- `docs/산출물/phase0/06_취합_변경사유서_claude2.md` §1-8 (취합 변경 사유서)
- `docs/agents/phase0/현황분석.md` §1-8 (v3 전수 분석)
- `AGENTS.md` §1 P1~P8, §4.1 5단계 파이프라인
- v3 코드: `reference/healthpiard-lfm.v3/feeder/lib/main.dart`, `.../server/lfm-server/app/*.py` (inference_contract.py·worker.py·storage_layout.py·training_dataset.py 포함), `.../server/lfm-server/app/trainer/*.py`, `.../server/lfm-server/db/migration/V001·V002·V003·V008·V009`, `.../server/admin-server/frontend/src/main.jsx` 및 외부 DOM 감시 `.js` 10종, `.../server/admin-server/backend/.../AdminController.java`·`BulkQualityService.java`·`TrainingProgressService.java`·`TrainingLogService.java`·`SecurityConfig.java`

## 부록 B. 쉬운 한국어 용어표

| 외래 용어 | 본문 표기 |
|---|---|
| 엔티티 | 데이터 모델 |
| 매니페스트 | 매니페스트(목록 파일) |
| 매트릭스 | 교차표 |
| contractVersion | 전처리 계약 번호(contractVersion) |
| idempotency_key | 중복 실행 방지 키(idempotency_key) |
| tombstone | 삭제 흔적 기록(tombstone — 삭제된 레코드의 자리 표시) |
| RBAC | 역할 기반 권한(RBAC — 역할·접근 권한 매핑) |
| CRUD / CRU | 조회·수정·이력 경로 |
| Confident Learning | 통계적 Confident Learning (라벨 노이즈 통계 추정) |
| MutationObserver | DOM 감시(MutationObserver) |
| API | 경로 / 전송 규약 |
| URL | 주소 / 경로 |
| ERD | 데이터 모델 다이어그램 |
