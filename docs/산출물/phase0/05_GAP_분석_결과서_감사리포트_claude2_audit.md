# Phase 0 산출물 ② 감사 리포트 — LFM-V3 요구사항 GAP 분석 결과서

## 문서 정보

- 대상 산출물: `docs/산출물/phase0/04_LFM_V3_GAP_분석_결과서_claude2.md` (465줄)
- 감사자: Claude2 (독립 세션 — 작성 세션과 분리된 비판적 감사자)
- 감사일: 2026-12-04
- 역할: Phase 0 산출물 ② 감사 (AGENTS.md §2)
- 참조 자료: `01_요구사항_상세_리스트.csv` (126건), `03_취합_변경사유서_claude2.md`, `docs/agents/phase0/현황분석.md`, `reference/healthpiard-lfm.v3/` 실제 코드

## 1. 총평

작성 문서는 126건 요구 전체를 표 형식으로 매핑하고 v3 코드 경로·줄 번호를 대부분 정확히 인용한 점에서 **기본 품질은 통과 수준**이다. 특히 (a) Golden Set·Confusion Matrix·격리 저장소 신설 필요성, (b) pipeline_policy·환경변수·UI 하드코딩의 3중 중복 진단, (c) MutationObserver 전면 폐기 결정, (d) 자동 활성화 기본 TRUE의 "왜곡" 판정, (e) feeder SharedPreferences 평문 토큰의 보안 치명 분류는 모두 `현황분석.md`와 정합한다. §4.1~§4.6 표의 열 구성은 Phase 2 진입 시 바로 참조 가능할 수준이다.

그러나 다음 **다섯 가지 구조적 결함**이 있다.

1. **상위 분석과 불일치**: 치명 GAP Top 10이 현황분석 §5.1의 "P1 4대 측정축" 중 F-003(전처리 계약)·F-004(디바이스 런타임 재현)를 **누락**한다. §4.1 본문에서는 둘 다 ❗치명으로 분류했음에도 §7 Top 10에서 빠져 **문서 내부 비일관**.
2. **v3 자산 목록의 누락**: `inference_contract.py`(CONTRACT_VERSION=3의 유일한 구현)가 §5 재사용 자산 목록에서 **누락** — REQ-F-003(전처리 계약 일치화)·REQ-F-016(모델 메타 고정)의 가장 중요한 기반인데도. `app/worker.py`·`app/storage_layout.py`·`app/training_dataset.py`도 §5에 없음.
3. **폐기 대상 파일 과소 열거**: §6의 .js 폐기 목록이 실제 저장소 10종 중 2종(`class-status-filter.js`, `job-final-metrics.js`)을 **누락**. 현황분석 §5.4의 "7개" 축소 표기가 그대로 전이.
4. **v3 참조 줄 번호 오류**: REQ-F-015의 "`main.jsx:78` UI 기본 30"은 실제로 import 작업의 placeholder이며 "클래스별 최소 학습 이미지 수"와 다른 개념. 교차 검증 31건 중 2건 명확한 오류.
5. **심각도 공격성**: 치명 39건은 전체의 **31%**로, 일반적 GAP 분석 기준(치명 5~15%)보다 공격적. REQ-F-083·084·093·094 등은 상위 치명 ID에 흡수 가능한 파생 성격.

**치명 결함 재확인**: 작성 문서가 제시한 39건은 §2.3 기준 재적용 시 25~30건 수준으로 보수화 가능. 적어도 F-003·F-004·F-011은 Top 10으로 승격해야 한다.

**REQ 커버리지**: CSV 126건 전원이 §4 표에서 한 번씩 매핑되고 §8 매트릭스에서 Phase 배정도 100% — 커버리지는 완전. 중복·누락 없음.

**Phase 2·3 결정 침범**: §4의 "v4 보완 방향" 열에서 URL 경로(`/classes/{id}/interference`)·manifest 필드명·테이블 스키마 5필드 지정·수치 기본값 단정 등 **구체 설계 결정 선점**이 15건 이상 산견. 변경사유서 §D-24 결정("AGENTS 기본값과 범위 제안값을 비고에 구분 명시")과 어긋남.

---

## 2. 결함 리스트

| ID | 유형 | 심각도 | 내용 | 제안 수정 |
|---|---|---|---|---|
| F-01 | REQ ↔ GAP 매핑 오류 | 필수 | REQ-F-015 "main.jsx:78 (UI 기본 30)"는 import 작업의 "클래스당 신규 이미지 로딩" 입력 기본값(placeholder "30 또는 all")이며 "클래스별 최소 학습 이미지 수"와 다른 개념. `imageLimit` 기본 30은 line 9(`useState(30)`)이고, 클래스별 최소 학습 장수와 관련된 실제 서버 측 제약은 `platform.py:70-75`의 "클래스당 최소 3장". | 참조를 `platform.py:70-75` + `V009:12`(min_images_per_class 50)로 교체하고 "UI 하드코딩 30" 주장은 삭제 |
| F-02 | 치명 Top 10 누락 | 필수 | 현황분석 §5.1은 P1 측정축 4대 요소(Golden Set·현장 채널·전처리 계약·디바이스 재현)를 명시했으나, Top 10은 F-001·F-002만 포함하고 F-003(전처리 계약)·F-004(디바이스 런타임 재현)를 **치명 Top 10에서 누락**. §4.1 본문에선 둘 다 ❗ 치명으로 분류했는데 §7 Top 10에선 빠진 비일관성. | F-003·F-004를 Top 10으로 승격. 기존 10위 이하로 밀되 총 12건 Top 리스트 유지 권고 |
| F-03 | 치명 Top 10 누락 | 필수 | REQ-F-011(단일 설정 저장소)은 §6 두 번째 폐기 대상이자 "P2 다수 요구의 전제"로 §9.3에 명시됐는데 §7 Top 10에는 없음. 중복/충돌 치명 3건(F-011·F-017·F-083) 중 진정한 뿌리는 F-011. | Top 12로 확장해 F-011 추가, F-017·F-083은 "F-011 해결 시 동반 해소" 각주 |
| F-04 | v3 참조 정확도 | 권장 | §2.1 "V001~V009 스키마"와 §5.3 "V001~V008 기본 테이블" 표기. 실제 저장된 마이그레이션은 V001·V002·V003·V008·V009 **5개**이며 V004~V007은 없음. 독자가 "9개 연속" 또는 "8개 연속"으로 오인할 가능성. | "V001·V002·V003·V008 기반 + V009 추가" 형태로 명시하고 중간 V004~V007 부재 사실 각주 |
| F-05 | Phase 2 설계 결정 침범 | 권장 | §4의 v4 보완 방향에서 구체 설계 결정이 노출됨: (a) REQ-F-060 "`/classes/{id}/interference` API" — URL 경로 지정, (b) REQ-D-010 "`class_map_hash·preprocess_contract_hash·golden_version·approvals` 필드" — manifest 필드명 지정, (c) REQ-F-051 "원본 해시·참조·격리 사유·라벨 이력·승인 이벤트 ID 5필드" — 테이블 스키마 지정. | 방향 서술은 "라벨·메타 식별자 기반 조회", "모델·전처리·라벨·동의의 4계열 해시 보존", "원본·사유·이력·승인의 4~5분류 메타 보존"처럼 범주 수준으로 축소 |
| F-06 | Phase 2 설계 결정 침범 | 권장 | 구체 기본값 단정: REQ-F-013(기본 0.80), REQ-F-014(기본 2), REQ-F-015(기본 30). 변경사유서 §2 D-24는 "AGENTS 기본값과 범위 제안값을 비고에 구분 명시"로 반영했으나 GAP 결과서 본문에서 그 단서 없이 단정 어조로 재기술됨. | 보완 방향에 "AGENTS §1 기본값 제안이며 Phase 2 Cycle에서 확정" 단서를 공통 각주로 추가 |
| F-07 | Phase 1 수치 선고정 | 권장 | REQ-F-005 "신뢰수준 95%, 최소 표본 100건", REQ-F-086 "3%p 초과 차단", REQ-F-088 "10%p 이하 목표"는 Phase 1 기능목표 산출물의 수치 결정권 영역. Phase 0에서 선고정하면 Phase 1 Cycle의 재검토 폭이 좁아짐. | "제안값(Phase 1 Cycle 확정)" 또는 "변경사유서 §D-16 참고" 단서 추가 |
| F-08 | 심각도 판정 보수 필요 | 권장 | 치명 39건(31%)은 공격적. 특히 REQ-F-093·094(Bleed 수식 정밀도·확정)는 Phase 1에서 수식을 "신설"하는 성격이라 중 수준이 적절. REQ-F-083(승인-릴리스 활성화)은 F-017·F-072와 중복 치명으로 상위에 흡수 가능. REQ-F-084(Golden 교체 승인)는 F-001·S-002의 파생. | 치명 재검토 대상: F-083, F-084, F-093, F-094 — 치명→중 격하 또는 상위 ID에 명시적 흡수 |
| F-09 | GAP 유형 분류 적절성 | 권장 | REQ-F-073(어드민 UI 재구성)과 REQ-NF-006(유지보수성)이 "왜곡"으로 분류. "왜곡"의 정의("설계 방향이 요구와 어긋남")에 완전히 부합하지 않으며, MutationObserver 누적은 "초기 설계 방향 자체는 React 기반이었으나 유지 과정에서 생긴 기술 부채"이므로 "부분구현"이 더 정확. REQ-S-003(평문 토큰 저장)은 처음부터 보안 요구와 상충하므로 "왜곡" 유지 타당. | REQ-F-073·NF-006 유형을 "부분구현"으로 변경, 심각도는 치명 유지 가능 |
| F-10 | 영향 P 매핑 누락 | 참고 | (a) REQ-F-073은 P8만 배정됐으나 P7(간섭 시각화 UI)도 동 화면에 포함되므로 영향. (b) REQ-D-004(혼동 보존기간)는 P3만, P4(Bleed)·P7(간섭 조회)도 데이터 의존. (c) REQ-F-010(어드민 품질 임계값 관리)은 P2만, P8(어드민 UI) 포함. (d) REQ-F-005(Delta 산출)는 P1만, P7(리포트) 포함. | 영향 P 열에 각각 P7, P4·P7, P8, P7 추가 |
| F-11 | 영역 합계 불일치 | 참고 | §3 요약 표에서 "운영 37건"은 NF 17+O 14+C 7의 합(=38)에서 오차 1건. "어드민 6" 등 다른 영역도 CSV 카테고리와 1:1 매핑되지 않아 재현성 낮음. 독자가 §3과 §9.1 통계를 교차 검증하기 어려움. | §3 영역 구분을 CSV 카테고리(F/NF/D/S/O/C) 기준의 재집계 표로 보완 또는 교체 |
| F-12 | 문구 오해 소지 | 참고 | REQ-F-001 v3 현황 "스냅샷마다 TEST 재생성"은 오해 유발 — 실제로는 "각 스냅샷에 TEST가 고정(immutable)되지만 스냅샷 간 TEST가 다르다". 현황분석 §5.1은 "스냅샷마다 TEST가 바뀌어"로 더 정확. "재생성"은 동일 스냅샷 내 재생성처럼 읽힐 수 있음. | "스냅샷별 TEST 생성, 릴리스 간 동일 평가 세트 없음"으로 교체 |
| F-13 | 폐기 범위 과확장 | 참고 | §6 폐기 대상 `release_builder.py:20-30`의 "라벨 맵은 스냅샷 기반"은 "유지·보강"이지 폐기 대상이 아님. 작성 문서 본문도 "(구조 유지, 로직 추가)"라고 명시했는데도 §6(폐기 대상) 항목에 둠. 독자 혼선 가능. | §5.1로 이동하거나 §6 제목을 "교체·보강 대상"으로 변경 |
| F-14 | 숫자 과장 | 참고 | §5.4·§6의 "7종 MutationObserver 패치" 표현. main.jsx 내 활성 Observer는 114·115·116·120의 4개(125는 주석). 외부 `*.js` 파일까지 합산한 집계라면 명시 필요. | "`main.jsx` 내 4개 Observer + 외부 .js 파일 N종"으로 분리 표기 |
| F-15 | v3 서술 과소 | 참고 | REQ-F-014 비고 "min_initial_classes 100으로 하드코딩됨" — `V009:13`은 DEFAULT 값이며 DB UPDATE로 변경 가능. "하드코딩"은 부정확. | "`V009:13` DEFAULT 100 (DB에서 수정 가능하나 UI·API 노출 없음)"으로 교체 |

## 3. 누락 리스트

| 영역 | 심각도 | 누락 내용 | 제안 보완 |
|---|---|---|---|
| §5 재사용 자산 | 필수 | `server/lfm-server/app/inference_contract.py` 전체(`preprocess_image`, `CONTRACT_VERSION=3`) — REQ-F-003(전처리 계약 일치화)·REQ-F-016(모델 메타 고정 전처리)의 **유일한 기준 구현**이며, `release_builder.py:67`의 `contractVersion:3`와 1:1 대응. §5 어디에도 언급 없음 | §5.1 또는 신설 §5.5 "전처리 계약"으로 추가. "feeder·서버·모바일 세 지점 공유 계약 테스트 벡터의 레퍼런스 구현" 표기 |
| §6 폐기 대상 | 필수 | `admin-server/frontend/src/` 실제 파일 목록은 main.jsx 외 10개 `.js`(`class-delete-enhancement.js`, `class-status-filter.js`, `image-review-enhancements.js`, `job-final-metrics.js`, `job-import-all-classes.js`, `job-import-cleanup.js`, `job-import-merge-metrics.js`, `job-import-metrics.js`, `job-release-enhancements.js`, `quality-test-enhancement.js`). 작성 문서 §6는 8개만 열거 — `class-status-filter.js`, `job-final-metrics.js` **누락**. 현황분석 §5.4(§120)의 7개 축소 표기가 그대로 전이 | §6 폐기 파일 목록을 실제 ls 결과대로 10개 전수 열거 |
| 치명 GAP Top 10 | 필수 | F-003(전처리 계약), F-004(디바이스 런타임), F-011(단일 설정 저장소)이 §4에선 ❗치명으로 분류됐으나 §7 Top 10에는 없음. F-011은 P2 모든 요구의 전제이자 §6의 두 번째 폐기 대상, §9.1 "왜곡 6건의 뿌리" | Top 10을 Top 12(또는 Top 15)로 확장. F-003·F-004·F-011을 상위에 삽입 |
| §5 재사용 자산 | 권장 | `app/worker.py`(학습 서브프로세스 실행), `app/storage_layout.py`(저장 경로 체계), `app/training_dataset.py`(데이터셋 구성) — 현황분석 §151에 핵심 파일로 열거됐으나 §5에 없음. storage_layout.py는 격리 저장소 설계(REQ-F-050)·계보 추적(REQ-D-017)과 직결 | §5.2에 세 파일 추가 |
| §5 재사용 자산 | 권장 | admin-server 백엔드 `BulkQualityService.java`·`TrainingProgressService.java`·`TrainingLogService.java` — 승인 흐름·진행률·학습 로그 조회 코드가 유지·확장 기반. §5.4의 `AdminController.java`만으론 어드민 백엔드 자산 전모 불충분 | §5.4에 세 클래스 추가 |
| §5 재사용 자산 | 권장 | `app/trainer/data_integrity.py`는 §5.2에 있으나, 생성되는 `split_integrity.json` 산출물 자체가 REQ-D-015(Snapshot 완전성)·REQ-D-017(계보 추적)의 기반임이 서술되지 않음 | §5.2에 산출물(`split_integrity.json`, `dataset_diagnostics.json`) 매핑 명시 |
| v3 사실 누락 | 권장 | v3 서버에 `tests_v014.py ~ tests_v024.py` 11개 회귀 테스트가 실제로 존재. REQ-NF-014 v3 현황이 "frontend·backend 테스트 커버 부재"로 적혀 있으나 서버측 파편적 테스트는 존재(통합 체계 없음은 사실) | 현황을 "서버 회귀 테스트 11개 파편 존재, 통합·CI 체계 없음"으로 수정 |
| v3 사실 누락 | 권장 | V009:14-15 `class_delta_trigger=5`, `image_delta_trigger=300` — 자동 반복 **트리거 임계값이 이미 DB화** 상태. REQ-F-041(자동 반복 사전학습)이 "부분구현"으로 분류됐으나 트리거 임계가 DB에서 관리된다는 사실이 현황 설명에서 누락 | REQ-F-041 v3 현황에 `V009:14-15 (delta_trigger 2종)` 추가 |
| v3 사실 누락 | 권장 | V009:21-22 `max_prune_ratio=0.150`, `max_auto_prune_rounds=2` — 라벨 노이즈 정화 상한값이 DB화. REQ-F-043·044에 반영 안 됨 | REQ-F-043·044 v3 현황에 해당 두 필드 추가 |
| v3 사실 누락 | 권장 | V009:19-20 `prune_min_loss=2.200`, `prune_max_confidence=0.1500` — 정화 임계값 DB화. REQ-F-043 비고에 "통계 기반 아님"으로만 서술됨 | REQ-F-043 v3 현황을 "loss·confidence 임계 기반(통계적 Confident Learning 아님)"로 구체화 |
| 설정 저장소 범위 | 권장 | v3 `pipeline_policy`(V009:4-27)는 품질 Gate(top1·top3·per-class)·pruning 임계·auto_activate_release·quarantine_retention_days까지 포함하는 사실상의 "정책 저장소". REQ-F-011(단일 기준 저장소)의 "DB는 이미 상당 커버"라는 사실이 §6 폐기 대상(환경변수·UI 하드코딩) 서술에 묻힘 | §5.3 또는 REQ-F-011 보완 방향에 "pipeline_policy를 확장 기반으로 삼아 환경변수·UI 기본값 통합 흡수" 명시 |
| v3 사실 누락 | 참고 | `V009:24` `quarantine_retention_days=3` — 격리 보존기간이 이미 DB 필드로 존재. REQ-F-050·051·D-005가 "격리 저장소 없음"으로 서술되나, **보존기간 필드만 선구현** 상태 | REQ-F-050 v3 현황에 "V009:24 quarantine_retention_days(격리 테이블은 미신설 상태에서 보존기간 필드만 선존재)" 추가 |
| 기존 아티팩트 | 참고 | `server/` 하위 `AUDIT_V012.md`, `V017_RELEASE_NOTES.md` 등 릴리스 노트 15종이 운영 기록으로 존재. REQ-O-004(분기 리포트)·REQ-O-011(기한·수정본 이력)의 v3 현황 설명에 반영 안 됨 | 참고 자료로만 각주, 폐기 대상 아님 |

## 4. 개선 리스트

| 위치 | 현재 | 제안 개선 | 사유 |
|---|---|---|---|
| §4 전체 표의 "v4 보완 방향" 열 | 구체 URL 경로·필드명·값 노출 | 서술을 "~필드 보존", "~조회 API", "~Gate"처럼 범주 수준으로 축소. 구체 결정이 꼭 필요한 Phase 1 수치(측정 프로토콜 등)와 Phase 2 결정(스키마·URL)을 작성자가 구분할 수 있도록 §2에 "작성 범위" 문단 추가 | AGENTS §4.1 Phase 0 범위 — Phase 2 설계 결정 선점 방지 |
| §2.3 심각도 정의 | 치명·중·경 3단계 | "치명=폐곡선 성립 불가 / 중=측정·감사 훼손 / 경=개선 가능"에 각각 **예시 2~3건**을 덧붙이고, 등급 간 경계가 애매한 상황("데이터 모델만 있고 흐름 없음" 등)에 대한 가이드 1~2개 추가 | Codex·Claude 교차 감사 시 등급 재현성 확보, 치명 공격성 완화 |
| §3 요약 표 | "운영" 등 임시 영역명(NF+O+C 혼합) | 열 이름을 CSV 카테고리(F/NF/D/S/O/C)로 통일한 집계표를 별표로 추가. 기존 영역 집계는 유지 | §3과 §4·§9.1 통계 교차 검증 가능 |
| §4.1 REQ-F-005·086·088 | "95%/100건/3%p/10%p" 단정 | "신뢰수준·최소 표본 규칙(변경사유서 §D-16 참고)"과 "하락 폭·목표 수치(Phase 1 Cycle 확정)"로 바꾸고 숫자는 Phase 1 지시서로 이관 | Phase 1 Cycle 재검토 폭 확보, AGENTS §1 변경 여지 보호 |
| §4 전반 — 쉬운 한국어 | "엔티티", "매니페스트", "매트릭스", "contractVersion", "idempotency_key", "tombstone", "RBAC", "CRUD" 등 외래 용어 | "데이터 모델(엔티티)", "목록 파일(매니페스트)", "교차표(매트릭스)", "전처리 계약 번호(contractVersion)", "중복 실행 방지 키(idempotency_key)", "삭제 흔적 기록(tombstone)", "역할 기반 권한(RBAC)", "조회·수정·이력(CRU)"처럼 괄호 풀이 병기 | AGENTS §0·사용자 메모리 "쉬운 한국어" 원칙 |
| §4.6 제약(C) | 7건 모두 "부분구현/경"으로 일률 분류 | REQ-C-001·007은 범위 선언 성격이라 "충족" 또는 "범위 외"로 별도 라벨. GAP 유형 5종이 범위 선언에 부적합한 점 각주 | GAP 유형 "없음/부분구현/왜곡/중복/충돌" 5종이 범위 선언 요구에 부적합 |
| §7 치명 Top 10 | 사유 서술이 1줄, 열 2개 | 각 건에 "직접 영향 P"와 "의존되는 다른 치명 ID"를 추가. 예: F-030(Bleed 자동 탐지) → F-020(혼동 수집) 선행, F-050(격리) → F-082(격리 이동 승인) 선행 | Phase 1·2 설계 순서 결정에 직접 활용 |
| §9.3 핵심 7개 영역 | 서술만 | 각 영역에 "Phase 2 Cycle 1 지시서 필수 산출물" 1~2줄 부기 (예: "단일 설정 저장소 ERD·CRU API 규약·변경 전파 규약 3종") | Phase 1 완료 후 Phase 2 Cycle 1 지시서 작성 즉시 활용 |
| §4 전반 — v3 참조 줄 번호 | "§" 또는 "줄 번호" 혼재 | 줄 번호 참조는 "`경로:줄A-줄B`" 통일, § 참조는 문서 내부 섹션에 한정 | 변경사유서 §D-32 결정 준수 |
| §4.5 운영(O) | O-004·011은 F-007 의존, 중복 서술 | F-007 → O-004 → O-011 순 체인을 §9.3에 별도 항목화 | 운영 자동화의 산출물 체인 추적성 |
| §9.1 통계 결론 | "없음 비율 54%"로 종결 | "없음 54% + 부분구현 38% = 92%는 신설 또는 대규모 보강 — v4가 사실상 재구축에 가까움"의 함의를 Phase 1·2 공수 산정의 전제로 명시 | 사용자 메모리 `project_healthpiard_platform_vision`과 정합 — "단순 버그 수정 아님"을 수치로 뒷받침 |

## 5. v3 참조 교차 검증 결과

실제 파일을 열어 샘플 20건 이상 교차 검증. 범례: ○=정확, △=소폭 오차(±2줄), ✕=불일치.

| 참조 | 실제 파일 존재 | 줄 번호 정확 | 내용 일치 | 비고 |
|---|---|---|---|---|
| `trainer/core.py:195-204` (스냅샷 TEST) | ○ | ○ | △ | 195에 `te=get_rows(...'TEST')` 확인. 다만 "재생성" 표현은 "스냅샷별 생성"이 더 정확 |
| `trainer/export.py:12-18` (환경변수) | ○ | ○ | ○ | 12-16줄에 MIN_RELEASE_HOLDOUT_ACCURACY·TOLERANCE·AGREEMENT·TOP3 환경변수 확인 |
| `trainer/export.py:22-25` (Float32) | ○ | ○ | ○ | 22-25에 `target_spec.supported_types=[tf.float32]` 확인 |
| `trainer/export.py:33-67` (CPU interpreter) | ○ | ○ | ○ | 31에 Interpreter 할당, 33-67에 비교 루프 확인 |
| `trainer/export.py:59-61` (by_class total/correct) | ○ | ○ | ○ | 59-61에 `stat["total"]+=1 / stat["correct"]+=...` 확인 |
| `trainer/export.py:77` (by_class accuracy) | ○ | ○ | ○ | 77에 `by_class={str(k):dict(v,accuracy=...)}` 확인 |
| `trainer/export.py:74` (MIN_CLASS_HOLDOUT_ACCURACY) | ○ | ○ | ○ | 74에 `float(os.getenv('MIN_CLASS_HOLDOUT_ACCURACY','0.70'))` 확인 |
| `release_builder.py:20-30` (스냅샷 기반 라벨 맵) | ○ | ○ | ○ | 20-23에 snapshot→class_index 구성 확인 |
| `release_builder.py:38-41` (CANDIDATE 생성) | ○ | ○ | ○ | 38-41에 `INSERT model_release ... status='CANDIDATE'` 확인 |
| `release_builder.py:62-67` (manifest input 규약) | ○ | ○ | ○ | 62-67에 input·normalization·padding·exifTranspose·contractVersion 확인 |
| `db/migration/V009:4-27` (pipeline_policy) | ○ | ○ | ○ | 4-27 테이블 정의 확인 |
| `db/migration/V009:23` (auto_activate TRUE) | ○ | ○ | ○ | 23에 `auto_activate_release BOOLEAN NOT NULL DEFAULT TRUE` 확인 |
| `db/migration/V009:18` (min_class_accuracy 0.75) | ○ | ○ | ○ | 18에 `min_class_accuracy ... DEFAULT 0.7500` 확인 |
| `db/migration/V009:12,13` (min_images_per_class 50, min_initial_classes 100) | ○ | ○ | ○ | 12·13에 각 50·100 확인. **다만 min_initial_classes 100은 "하드코딩됨"이 아니라 DEFAULT 값**임 |
| `db/migration/V009:48-52` (pred_class_id·is_noisy_suspect) | ○ | ○ | ○ | 50-52 확인 |
| `db/migration/V009:55` (prune_round) | ○ | △ | ○ | 55=prune_round, 56=parent_job_id. 참조에 56 포함 권장 |
| `platform.py:41-104` (스냅샷 불변성) | ○ | ○ | ○ | 41-104 전역 확인 |
| `platform.py:37-39` (ClassDeleteRequest) | ○ | ○ | ○ | 37-39 확인 |
| `feeder/lib/main.dart:22-23` (SharedPreferences 평문) | ○ | ○ | ○ | 22에 `p.getString('token')` 확인 |
| `feeder/lib/main.dart:47` (clientId='flutter-feeder') | ○ | ○ | ○ | 47에 `'clientId':'flutter-feeder'` 확인 |
| `feeder/lib/main.dart:45-50` (feed 전용) | ○ | ○ | ○ | 45-50 feed() 함수 확인, 피드백 경로 없음 |
| `auto_orchestrator.py:304-345` (MAX_PRUNE_ROUNDS) | ○ | ○ | ○ | 304 `if prune_round >= policy["max_auto_prune_rounds"]` 확인 |
| `auto_orchestrator.py:348-439` (sample loss pruning) | ○ | ○ | ○ | 348-439 `_auto_prune_noisy_images` 확인 |
| `auto_orchestrator.py:300` (ex 메시지만 반환) | ○ | ○ | ○ | 300-301 `return {"error": str(ex)}` 확인 |
| `admin-server/frontend/src/main.jsx:113-120` (MutationObserver) | ○ | △ | ○ | 활성 Observer는 114·115·116·120의 **4개** (125는 주석). "7종 활성"은 외부 .js 포함 집계로 보임 |
| `admin-server/frontend/src/main.jsx:78` (UI 기본 30) | ○ | ✕ | ✕ | 78에 import 작업의 placeholder "30 또는 all"이 있을 뿐 "클래스별 최소 학습 이미지 수"와 무관. `imageLimit` 기본 30은 line 9 |
| `admin-server/frontend/src/main.jsx:116,120` (70%·90% 하드코딩) | ○ | ○ | ○ | 116에 `.7` 미만 필터, 120에 `.9` 미만 경고 리터럴 확인 |
| `admin-server/frontend/src/main.jsx:102` (per-class 테이블만) | ○ | △ | ○ | 102는 jobs 테이블과 jobDetail. per-class 지표는 `jobDiagnostics?.perClass` 통해 50에서 참조 |
| `admin-server/frontend/src/main.jsx:111` (수동 활성화 버튼) | ○ | ○ | ○ | 111에 `/releases/activate` 버튼 확인 |
| `admin-server/backend/.../SecurityConfig.java` (Basic auth, 역할 분리 없음) | ○ | — | ○ | 전체 23줄, Basic auth 단일 ADMIN 역할 확인 |
| `db/migration V001~V008 기본 테이블` | ✕ | — | — | 실제 디렉터리에 V001·V002·V003·V008만 존재. V004~V007은 없음. 표기 교정 필요 |

**교차 검증 정확률**: 전체 31건 중 완전 정확 25건, 소폭 오차(±2줄 또는 서술 해석) 4건, 명확한 오류 2건 → **정확률 약 90%**. 실질 결함은 **F-01(REQ-F-015 참조 오매핑)**과 **V001~V008 표기**.

---

## 6. 종합 권고

작성 Claude2 세션이 **취합(최종 출판) 단계에서 반영해야 할 우선순위**. 번호는 반영 순서이자 Gate 통과의 필요성 순위.

### 6.1 P0 — Gate 통과 전 반드시 (4건)

1. **치명 Top 10 재구성**: §7에 F-003(전처리 계약)·F-004(디바이스 런타임)·F-011(단일 설정 저장소)을 **반드시 추가**해 Top 12로 재편. §4.1에서 이미 ❗치명으로 분류했는데 Top에서 빠진 비일관을 해소. F-011은 "왜곡 6건 중 뿌리"임을 §9.1·§6에서 이미 인정했으면서도 Top에 없는 모순 해결.
2. **§5 재사용 자산에 `inference_contract.py` 신설**: 작성 문서 §5.1·§5.2·§5.3·§5.4 어디에도 없음. 현황분석 §151에는 핵심 파일로 명시됨. `CONTRACT_VERSION=3`은 `release_builder.py:67`의 `contractVersion:3`과 1:1 대응 — REQ-F-003의 테스트 벡터 설계에 필수.
3. **§6 폐기 대상 파일 전수 교정**: 10개 `.js`(main.jsx 제외) 전부 열거. 누락된 `class-status-filter.js`, `job-final-metrics.js` 추가. "7종" 표기는 "10종(main.jsx 안의 Observer 4개 + 외부 .js 10개)"으로 수정.
4. **REQ-F-015 v3 현황 참조 교정**: "main.jsx:78 (UI 기본 30)" → "`platform.py:70-75` (클래스당 최소 3장 강제) + `V009:12` (min_images_per_class 50)". 현재 서술은 import placeholder와 min images per class를 혼동.

### 6.2 P1 — 신뢰성·일관성 보강 (4건)

5. **마이그레이션 표기 교정**: §2.1·§5.3·§6의 "V001~V009"·"V001~V008" 표기를 실제 5개 파일(V001·V002·V003·V008·V009)로 교정. V004~V007 부재 사실 각주.
6. **Phase 2 설계 결정 선점 완화**: §4의 v4 보완 방향에서 구체 URL·필드명·수치 기본값을 범주 수준으로 축소. 최소한 다음 7건은 반드시 완화: REQ-F-005(신뢰수준/표본), REQ-F-013·014·015(기본값), REQ-F-051(격리 5필드), REQ-F-060(URL), REQ-D-010(manifest 필드명).
7. **§3 집계표 보완**: 현재 임시 영역명("수집", "평가" 등)의 집계가 CSV 카테고리와 일치하지 않음. CSV 카테고리(F/NF/D/S/O/C) 기준 집계표를 §3 또는 §9.1에 병기.
8. **치명 재검토**: REQ-F-083·084·093·094를 중으로 격하하거나 상위 치명 ID(F-017·F-072·F-030·F-094)에 명시적으로 흡수. 39건 → 25~30건 수준으로 보수화.

### 6.3 P2 — 품질·운영성 (5건)

9. **GAP 유형 재분류**: REQ-F-073·REQ-NF-006을 "왜곡"→"부분구현"(심각도 치명 유지). "왜곡"은 REQ-F-017·032·072·S-003에 한정.
10. **영향 P 보정**: REQ-F-073→+P7, REQ-D-004→+P4·P7, REQ-F-005→+P7, REQ-F-010→+P8, REQ-F-052→+P5.
11. **문구 다듬기**: REQ-F-001 "스냅샷마다 TEST 재생성" → "스냅샷별 TEST 생성, 릴리스 간 동일 평가 세트 없음". REQ-F-014 "하드코딩" → "DEFAULT 값, UI·API 노출 없음".
12. **쉬운 한국어 교정**: "엔티티", "매니페스트", "contractVersion", "idempotency_key", "tombstone", "RBAC", "CRUD"에 괄호 풀이 병기. 사용자 메모리 `feedback_plain_korean` 준수.
13. **폐기 대상 §6 정비**: `release_builder.py:20-30`(라벨 맵)은 "유지·보강"이므로 §5.1로 이동 또는 §6 제목을 "교체·보강 대상"으로 변경.

### 6.4 P3 — 다음 Cycle 준비 (3건)

14. **§9.3 핵심 7영역의 Phase 2 Cycle 1 지시서 초안화**: 각 영역당 필수 산출물 1~2줄 부기.
15. **치명 ID ↔ Phase 1 수용 기준 1:1 매핑 체크리스트**: Phase 1 기능목표 산출물 작성 시 바로 점검 가능.
16. **v3 파편 테스트 자산 재평가**: `tests_v014.py~v024.py` 11개 파일을 REQ-NF-014 관점에서 재분류. 통합 대상인지 폐기 대상인지 Phase 1·2에서 결정.

### 6.5 반영 범위 요약

| 구분 | 건수 | 반영 대상 섹션 |
|---|---|---|
| P0 필수 | 4 | §5, §6, §7, §4.1 |
| P1 신뢰성 | 4 | §2.1, §3, §4 전반 |
| P2 품질 | 5 | §4 전반, §6 |
| P3 다음 Cycle | 3 | §9.3, 신설 부록 |
| 합계 | 16 | — |

---

## 7. 추가 관찰

### 7.1 치명 ID 간 의존 관계 (Phase 1·2 순서 결정용)

작성 문서 §7 Top 10은 각 건의 독립성만 서술하고 **의존 체인**이 비어 있다. Phase 1·2 설계 순서 결정에 쓰이도록 추가 필요:

- F-020(혼동 수집) → F-021(클래스 지표·오분류 분리) → F-022(드릴다운) → F-060·061(간섭 조회) → F-062(시각화)
- F-020(혼동 수집) → F-030(Bleed 자동 탐지) → F-031(Bleed 제외) → F-032(Bleed 승인 경계)
- F-001(Golden Set 분리) → F-003(전처리 계약) + F-004(디바이스 재현) → F-086(변환 전후 Delta) → F-087(Top-1 보고) → F-088(Delta 기준선)
- F-001 + F-002(피드백 채널) → F-005(Delta 산출) → F-006(현장 정답 2단계) → F-080(폐곡선 통합)
- F-050(격리 저장소) → F-051(메타) → F-052(회귀 재활용) → F-053(복귀 금지) → F-082(격리 이동 승인)
- F-011(단일 설정 저장소) → F-010(어드민 관리) → F-012(즉시 반영) → F-013·014·015(기본값 통일) → F-017(승인 필요 분류) → F-083(릴리스 활성화 승인)
- S-002(승인 이벤트) → S-011(상태 전이) → F-017·F-032·F-072·F-081·F-082·F-083·F-084 전체

### 7.2 "없음" 68건의 성격 분포

작성 §9.1은 "없음 68건(54%)"만 보고. 성격 분해 추가 권고:

| 성격 | 추정 건수 | 대표 ID | 함의 |
|---|---|---|---|
| 데이터 모델 신설 | ~28 | F-020·030·050, D-003·005·009·014 등 | Phase 2 데이터 모델 설계 영역 |
| 흐름·루프 신설 | ~15 | F-002·005·080·082·097 | Phase 1 기능목표 + Phase 2 흐름 설계 |
| 승인·감사 체계 신설 | ~12 | S-002·005·009·011, F-084 등 | Phase 2 보안·동의 설계 |
| 측정·리포트 체계 신설 | ~8 | F-007·042·091·092, NF-001·002·008·010 | Phase 1 수용 기준 + Phase 2 리포트 |
| 기타 | ~5 | O-005·006·009 등 | Phase 2·3 운영 설계 |

### 7.3 작성 문서가 잘한 점 (중복 검증)

- §4.1 REQ-F-011 "환경변수·DB·UI 3중 중복" 진단은 `export.py:12-18` + `V009:4-27` + `main.jsx:78,116,120` 교차 참조로 정확.
- §4.4 REQ-S-003 feeder 토큰 평문 저장을 "왜곡·치명"으로 분류한 판정은 보안 영향·수정 난이도 모두 적절.
- §4.5 REQ-O-007(장애 롤백)을 치명으로 분류한 판단은 `release_builder.py`에 활성 전환 후 복귀 함수가 실제 부재한 사실과 정합.
- §6 폐기 대상의 "스냅샷마다 TEST 재생성 → Golden 기반 평가로 교체"는 `core.py:195-204`와 Phase 1 Cycle 지시 축의 교차점을 정확히 짚음.
- §9.3의 7대 핵심 영역 분류는 사용자 메모리 `project_healthpiard_platform_vision`의 "지속적 품질 개선 플랫폼" 방향성과 정합.

---

## 부록 A. 감사자 교차 확인 파일

- `reference/healthpiard-lfm.v3/server/lfm-server/app/trainer/core.py` (195-204줄 교차 확인)
- `reference/healthpiard-lfm.v3/server/lfm-server/app/trainer/export.py` (전체 103줄, 환경변수·Float32·CPU interpreter 교차 확인)
- `reference/healthpiard-lfm.v3/server/lfm-server/app/release_builder.py` (전체 75줄, manifest 규약 교차 확인)
- `reference/healthpiard-lfm.v3/server/lfm-server/app/platform.py` (41-104줄, 스냅샷 불변성 교차 확인)
- `reference/healthpiard-lfm.v3/server/lfm-server/app/auto_orchestrator.py` (220-345, 348-439줄 교차 확인)
- `reference/healthpiard-lfm.v3/server/lfm-server/app/inference_contract.py` (전체 20+줄, CONTRACT_VERSION=3 확인 — 작성 문서에서 누락됨)
- `reference/healthpiard-lfm.v3/server/lfm-server/db/migration/V009__auto_pipeline_and_human_paths.sql` (전체 56줄)
- `reference/healthpiard-lfm.v3/server/lfm-server/db/migration/` 디렉터리 (V001·V002·V003·V008·V009 5개 파일 확인 — V004~V007 없음)
- `reference/healthpiard-lfm.v3/feeder/lib/main.dart` (전체 66줄)
- `reference/healthpiard-lfm.v3/server/admin-server/frontend/src/main.jsx` (전체 128줄)
- `reference/healthpiard-lfm.v3/server/admin-server/frontend/src/` 디렉터리 (10개 .js/.jsx 파일 확인 — 작성 문서는 8개만 열거)
- `reference/healthpiard-lfm.v3/server/admin-server/backend/src/main/java/com/healthpiard/admin/SecurityConfig.java`
- `docs/agents/phase0/현황분석.md` (전체 163줄)
