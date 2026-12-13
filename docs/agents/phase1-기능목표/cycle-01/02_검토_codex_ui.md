# 어드민 화면 명세 독립 검토서

검토자 Codex · 2026-12-13

**종합 판정 FAIL.** `docs/design/ui/screens/LFM.*.md` 37개를 전수 검토했습니다. 화면 ID, 역할 표기, 기본 HTTP 메서드·경로는 37개 모두에서 확인했습니다. 37개 모두 ASCII 와이어프레임을 사용하고 있으며, 지침에서 요구하는 `wireframes.drawio`는 확인되지 않았습니다. P7의 문제 이미지 조회와 P2의 런타임 설정은 사용자 흐름이 명세되어 있으나 구현·검증에 필요한 계약이 부족합니다.

요청 경로의 [02_검토_codex_ui.md](<C:/dev/workspace/healthpiard-lfm.v4/docs/agents/phase1-기능목표/cycle-01/02_검토_codex_ui.md>)는 0바이트입니다. 읽기 전용 환경에서 저장할 수 없어 검토서 전문을 아래에 제공합니다. 이번 판정 범위는 화면 MD와 관련 설계·소스 계약이며, PDF와 렌더링은 미검증입니다.

## 화면별 전수 검토

권한 열은 화면 진입 역할과 동작 권한을, 기능 목록 열은 기능과 요소·이벤트 명세를 함께 확인한 결과입니다. API 열의 `기본`은 HTTP 메서드와 경로가 있다는 뜻입니다. `차이`는 해당 화면과 대조한 서버 경로 또는 데이터 계약의 차이가 확인된 경우입니다. 화면별 열은 항목의 존재와 누락을 나타내며, 최종 판정에는 공통 와이어프레임 결함을 반영했습니다. [UI 설계 가이드](/C:/dev/workspace/healthpiard-lfm.v4/UI_DESIGN_GUIDE.md) · [도식 스타일 가이드](/C:/dev/workspace/healthpiard-lfm.v4/DIAGRAM_STYLE_GUIDE.md) · [역할별 메뉴 IA](/C:/dev/workspace/healthpiard-lfm.v4/docs/design/ui/IA.md)

| 화면 ID | 권한 | 기능 목록 | API 명세 | 오류 처리 | 판정 |
|---|---|---|---|---|---|
| LFM.AUTH.LOGIN | 공개 진입 명시 | 로그인·만료 처리 | 기본 | 401·403·500 명시. 입력 유지와 초기화 규칙 충돌 | FAIL |
| LFM.CFG.HISTORY | `config.read` | 키 필터·이력 조회. 요소표 누락 | 기본 | 빈 이력·실패·권한 상태 누락 | FAIL |
| LFM.CFG.OPS | 읽기·쓰기 명시. 진입 조건 충돌 | 5개 설정·버전·이력. Bleed 입력 누락 | 기본, 설정 키 차이 | 조회·저장 실패 명시. 조회 권한 없음·버전 충돌 분기 누락 | FAIL |
| LFM.CLASS.CREATE | `class.write` | 등록 입력·검증. 저장 이벤트표 누락 | 기본 | 필드 오류 일부 명시. 저장 실패·권한 상태 누락 | FAIL |
| LFM.CLASS.DETAIL | 전체 운영자. 편집·비활성화 권한 누락 | 조회·편집·비활성화. 요소표 누락 | 기본 | 조회·저장·비활성화 실패 및 권한 상태 누락 | FAIL |
| LFM.CLASS.LIST | 전체 운영자. 등록 버튼 권한 누락 | 검색·필터·등록 이동. 페이지 전환 계약 누락 | 기본 | 초기 실패 메시지 개요만 있음. 빈 결과·페이지 경계·권한 상태 누락 | FAIL |
| LFM.CYCLE.DETAIL | 전체 운영자. 제어 권한 누락 | 반복 이력·정지·중단. 재개 이벤트 누락 | 기본, 제어 경로 차이 | 실패·권한 상태 누락 | FAIL |
| LFM.CYCLE.LIST | 전체 운영자. 시작 권한 누락 | 목록·시작. 요소표 누락 | GET과 시작 POST가 서로 다른 표에 분산 | 빈 결과·시작 실패·페이지 경계·권한 상태 누락 | FAIL |
| LFM.DASH.01 | 전체 운영자 | KPI·30초 갱신. 이벤트 로그 목적지 ID 누락 | 기본 | 조회·갱신 실패 있음. 빈 현황·권한 상태 누락 | FAIL |
| LFM.EVAL.BLEED | 전체 운영자. 제외 권한 누락 | 후보·제외·이미지 이동. 요소표와 클래스 쌍 전달 규칙 누락 | 기본, 제외 상태 계약 차이 | 후보 없음은 TC에 명시. 조회·제외 실패와 권한 상태 누락 | FAIL |
| LFM.EVAL.MATRIX | 조회 역할 명시 | 히트맵·필터·썸네일. 더 보기 이벤트 누락 | 기본, 클래스 버전·스코프·이미지 응답 계약 누락 | 행렬 오류·빈 행렬 명시. 이미지 0건·실패·권한 상태 누락 | FAIL |
| LFM.EVAL.RESULT | 전체 운영자. IA와 차이 | 평가 지표·행렬·릴리스 이동. 요소표 누락 | 단건 조회 명시. IA·화면 목록의 목록 정의와 차이 | 평가 없음·조회 실패·권한 상태 누락 | FAIL |
| LFM.FEED.IMPACT | 전체 운영자 | 집계·기간 변경. 요소표 누락 | 기본. 영향 보고서와의 관계 미정의 | 빈 집계·실패·권한 상태 누락 | FAIL |
| LFM.FEED.LIST | 전체 운영자. IA와 차이 | 목록·검증 화면 이동. 요소표 누락 | 기본 | 빈 결과·실패·페이지 경계·권한 상태 누락 | FAIL |
| LFM.FEED.VERIFY | `feedback.write` 명시. IA의 현장 검증자와 차이 | 재라벨·격리·건너뜀. 맹검 단계 누락 | 상세 조회·PUT 흐름과 서버 맹검 경로 차이 | 부분 실패·재시도·권한 상태 누락 | FAIL |
| LFM.GOLDEN.CREATE | `golden.write` | ZIP 등록·일부 검증. 요소·이벤트표 누락 | 단일 POST와 후보·버전 경로 차이 | 필드 오류 일부 명시. 저장 실패·권한 상태 누락 | FAIL |
| LFM.GOLDEN.LIST | 전체 운영자. 등록 버튼 권한 누락 | 목록·상세 모달·등록 이동. 요소표 누락 | 기본 | 빈 결과·실패·페이지 경계·권한 상태 누락 | FAIL |
| LFM.IMG.DETAIL | 전체 운영자. 변경·격리 권한 누락 | 메타데이터·재분류·격리. 요소표 누락 | 조회·변경 경로 명시. 격리는 이벤트표에만 명시 | 조회·저장·격리 실패 및 권한 상태 누락 | FAIL |
| LFM.IMG.IMPORT | `image.write` | 일괄 업로드·미리보기. 요소표와 작업 복원 계약 누락 | 기본 | 입력 오류·일반 실패 명시. 부분 성공·권한 상태 누락 | FAIL |
| LFM.IMG.LIST | 전체 운영자. 일괄 변경 권한 누락 | 필터·다중 선택·격리·클래스 변경. 요소표 누락 | 조회 경로 명시. 변경 경로는 이벤트표에만 명시 | 빈 결과·실패·페이지 경계·권한 상태 누락 | FAIL |
| LFM.ISOL.BULK | `isolation.write`. 승인 주체 조건 누락 | 복원·삭제. 승인과 실행 이벤트표 누락 | 경로·승인 요청 계약 차이 | 선택 오류·삭제 확인 있음. 승인 충돌·권한 상태 누락 | FAIL |
| LFM.ISOL.DETAIL | 전체 운영자. 복원·삭제 권한 누락 | 사유·점수·복원·삭제. 요소표 누락 | 기본 정보와 이벤트표의 변경 경로 불일치 | 조회·복원·삭제 실패 및 권한 상태 누락 | FAIL |
| LFM.ISOL.LIST | 전체 운영자. 복원·삭제 권한 누락 | 조회·복원·영구 삭제. 요소표 누락 | 변경 경로는 이벤트표에만 명시. 승인 계약 연결 누락 | 빈 결과·실패·페이지 경계·권한 상태 누락 | FAIL |
| LFM.OPS.CREATE | `system_admin` | 계정 등록·역할 부여. 요소·이벤트표 누락 | 기본 | 입력 오류 일부 명시. 저장 실패·권한 상태 누락 | FAIL |
| LFM.OPS.DETAIL | `system_admin` | 조회·편집·정지. 요소·유효성 표 누락 | 기본 | 조회·수정·정지 실패 및 권한 상태 누락 | FAIL |
| LFM.OPS.LIST | `system_admin` | 목록·등록 이동. 역할·상태 필터 이벤트 누락 | 기본 | 빈 결과·실패·페이지 경계·권한 상태 누락 | FAIL |
| LFM.QUAL.LIST | 전체 운영자. 검사·격리 권한 누락 | 후보·검사·격리. 필터·작업 상태 계약 누락 | 변경 경로는 이벤트표에만 명시 | 빈 결과·실패·페이지 경계·권한 상태 누락 | FAIL |
| LFM.REL.BUILD | 조회·빌드 권한 명시. 진입 조건 충돌 | 빌드·재빌드. Gate 예시·수용 기준 불일치 | 기본, 빌드 경로 차이 | 400·409 일부 명시. 권한·재빌드 실패 상태 누락 | FAIL |
| LFM.REL.DETAIL | 전체 운영자. IA와 차이 | Gate·다운로드·적용 범위. 승인·활성화 흐름 누락 | 조회·다운로드·적용 범위 명시. 승인·활성화 계약 누락 | 조회·다운로드 실패와 권한 상태 누락 | FAIL |
| LFM.REL.LIST | 전체 운영자. IA와 차이 | 목록·상세 이동. 요소표와 페이지 이벤트 누락 | 기본 | 빈 결과·실패·페이지 경계·권한 상태 누락 | FAIL |
| LFM.ROLE.LIST | `system_admin` | 권한 매핑·저장. 요소표 누락 | PUT은 이벤트표에만 명시 | 필수 권한 해제 오류 있음. 조회·저장 실패 및 권한 상태 누락 | FAIL |
| LFM.SNAP.CREATE | `snapshot.write` | 미리보기·생성. 요소·이벤트표 누락 | 생성만 명시. 미리보기 데이터 계약 누락 | 생성 조건 메시지 있음. 저장 실패·권한 상태 누락 | FAIL |
| LFM.SNAP.DETAIL | 전체 운영자 | 클래스별 구성·연결 이력. 요소·이벤트표 및 분할별 분포 누락 | 기본 | 연결 학습 없음은 TC에 명시. 조회 실패·권한 상태 누락 | FAIL |
| LFM.SNAP.LIST | 전체 운영자. 생성 버튼 권한 누락 | 목록·상세·생성 이동. 요소표 누락 | 기본 | 빈 결과·실패·페이지 경계·권한 상태 누락 | FAIL |
| LFM.TRAIN.DETAIL | 전체 운영자. 중단·재시작 권한 누락 | 로그·추이·중단. 재시작·상태 복원 계약 누락 | 중단 경로는 이벤트표에만 명시 | 학습 실패 상세·조회 실패·권한 상태 누락 | FAIL |
| LFM.TRAIN.EXEC | 조회·시작 권한 명시. 진입·거부 동작 모호 | 스냅샷·설정 선택·시작. 설정 선택과 P2 적용 규칙 미정의 | 기본, 학습 생성 경로 차이 | 400·409·500 명시. 권한 미달 동작 미확정 | FAIL |
| LFM.TRAIN.LIST | 전체 운영자. 시작 버튼 권한 누락 | 이력·상세·시작 이동. 요소표 누락 | 기본 | 빈 결과·실패·페이지 경계·권한 상태 누락 | FAIL |

## P7·P2 요건 충족 검토

- **LFM.EVAL.MATRIX — P7 부분 명세, FAIL.** 실제×예측 히트맵, 건수·비율 전환, 셀 클릭 후 문제 이미지 패널과 상세 이동이 명시되어 있습니다. `true`·`pred`의 타입, 평가 스코프, `sample_ref_hash`의 이미지 매핑, 썸네일 응답과 더 보기 동작이 빠져 있습니다. 마이그레이션에는 실제·예측 **클래스 버전 ID**와 `scope_type`·`scope_id`가 있으므로 화면 요청에서 어떤 평가·스코프·클래스 쌍을 고정하는지 정해야 합니다. 비율의 분모와 10% 색상 경계도 확정이 필요합니다. 현재 등록된 서버 라우트에서는 문서의 행렬·이미지 조회 경로를 확인하지 못했습니다. [MATRIX 명세](/C:/dev/workspace/healthpiard-lfm.v4/docs/design/ui/screens/LFM.EVAL.MATRIX.md) · [평가 스키마](/C:/dev/workspace/healthpiard-lfm.v4/server/lfm-server/db/migration/V003__cycle2_domain.sql:95)
- **LFM.EVAL.BLEED — P7 부분 명세, FAIL.** 영향 이미지 버튼은 MATRIX를 클래스 필터로 열지만 평가 ID, 선택한 영향 클래스 쌍, 실제·예측 방향, 이미지 패널을 여는 조건이 없습니다. 판정 예시에서는 영향 클래스가 최소 2개라고 표시하면서 영향 클래스가 하나인 복숭아를 Bleed로 표시합니다. 현재 탐지 로직은 기여 클래스별 임계값과 최소 표본 수도 사용합니다. 제외 이벤트의 `bleed_candidate.excluded`는 마이그레이션의 `operator_decision`과 `approval_event_id` 계약에 맞춰야 합니다. [BLEED 명세](/C:/dev/workspace/healthpiard-lfm.v4/docs/design/ui/screens/LFM.EVAL.BLEED.md) · [탐지 로직](/C:/dev/workspace/healthpiard-lfm.v4/server/lfm-server/app/evaluation/bleed_detector.py:5) · [Bleed 후보 스키마](/C:/dev/workspace/healthpiard-lfm.v4/server/lfm-server/db/migration/V003__cycle2_domain.sql:106)
- **LFM.CFG.OPS — P2 부분 명세, FAIL.** 설정 조회·저장, 저장 중 중복 제출 방지, 차기 실행 적용 안내, 진행 중 학습의 버전 유지 TC가 있습니다. UI의 `release.min_class_accuracy` 80은 서버 기본 레지스트리의 `class.min_accuracy` 0.80과 키·단위가 다르고, 최소 클래스 수도 `release.min_release_class_count`와 `release.min_class_count`로 다릅니다. 3%p의 저장 단위와 매핑, Bleed 설정 입력, 두 namespace 저장 중 부분 성공 처리, `base_version_id` 충돌 처리도 정의되어 있지 않습니다. 현재 라우트에서 문서의 설정 GET·PUT을 확인하지 못했습니다. 저장 직후 차기 실행이 어떤 게시 버전을 선택하는지 명세하고, TRAIN.EXEC의 설정 버전 선택과 같은 수용 기준으로 대조해야 합니다. [CFG 명세](/C:/dev/workspace/healthpiard-lfm.v4/docs/design/ui/screens/LFM.CFG.OPS.md) · [기본 설정 레지스트리](/C:/dev/workspace/healthpiard-lfm.v4/server/lfm-server/app/config/defaults.py:1) · [설정 게시 서비스](/C:/dev/workspace/healthpiard-lfm.v4/server/lfm-server/app/config/service.py:8)

## 결함 목록

| ID | 등급 | 화면 | 결함 | 제안 |
|---|---|---|---|---|
| UI-01 | [필수] | 전체 37개 | ASCII 와이어프레임 사용. 37개 화면별 draw.io 원본 부재 | 화면 ID별 draw.io 페이지와 현실적 샘플을 작성한다. 목록에 5행 이상과 빈 결과·오류·페이지 경계를 표현하고, 적용되는 도식의 브레드크럼·번호 콜아웃과 대응 설명을 검증한다. |
| UI-02 | [필수] | 전체 공통 | §5 필수 항목 불완전. 요소 명세 섹션 누락 29개, 상태 정의 섹션 누락 32개, 이벤트 명세 섹션 누락 6개 | 표준 요소·이벤트·검증·상태 표를 완성한다. 조회·입력 성공, 실패, 재시도, 이동 결과와 TC-ID를 연결한다. |
| UI-03 | [필수] | CLASS.DETAIL, IMG.LIST, ISOL.LIST, CYCLE.DETAIL, EVAL.BLEED, TRAIN.DETAIL 등 | 조회 역할과 변경·실행 권한 구분 누락. 일부 화면의 전체 운영자 접근이 IA와 불일치 | IA와 화면별 capability를 일치시키고 버튼·직접 URL·서버 403 동작을 각 권한 조합으로 명세한다. |
| UI-04 | [필수] | EVAL.MATRIX, EVAL.BLEED | 문제 이미지 조회의 평가 범위·클래스 쌍·샘플 매핑과 더 보기 계약 누락 | 동일 평가·스코프의 선택 셀에서 반환할 이미지 계약을 확정한다. 클래스 선택부터 정확한 썸네일과 상세 화면까지의 TC 및 0건·실패·권한 TC를 추가한다. |
| UI-05 | [필수] | EVAL.BLEED, REL.BUILD | Bleed 예시가 판정 조건과 충돌하고, 제외 상태와 실제 모델 출력 검증 사이의 연결이 빠짐 | 기여 클래스·표본 기준·판정 보류를 표시한다. 제외 결정과 승인 이력을 기록하고 재빌드 산출물의 출력 인덱스·라벨에서 제외 여부를 검증한다. |
| UI-06 | [필수] | CFG.OPS, TRAIN.EXEC, REL.BUILD | 설정 키·단위·게시 버전과 소비자 버전 선택이 일치하지 않으며, 버전 충돌·부분 저장 계약이 없음 | 레지스트리 매핑과 저장 경계를 확정하고 기준 버전, 충돌·재조회 동작을 명세한다. 저장 직후 신규 실행과 진행 중 실행 각각의 설정 버전을 TC에서 확인한다. |
| UI-07 | [필수] | CYCLE.DETAIL, TRAIN.EXEC, REL.BUILD, GOLDEN.CREATE, FEED.VERIFY, ISOL.BULK | 화면의 `/api/v1` 호출 계약이 현재 `/admin-api` 경로 및 일부 처리 흐름과 다름 | 최종 경로와 요청·응답을 참조 가능한 API 계약으로 확정한다. 맹검 피드백, 골든셋 후보·버전 관리, 격리 승인·실행의 단계별 화면 동작을 맞춘다. |
| UI-08 | [필수] | CYCLE.DETAIL, TRAIN.DETAIL, IMG.IMPORT, QUAL.LIST, REL.BUILD | 비동기 작업 상태 매핑, 갱신·재접속·실패 상세 흐름 부족 | 상태 enum, 갱신 주기, 취소·재시도 가능 조건, 작업 ID 기반 복원 및 실패 상세 경로를 정의한다. |
| UI-09 | [필수] | EVAL.RESULT, REL.BUILD, REL.DETAIL | 평가 목록과 단건 상세 정의 충돌. 빌드 예시에서 76% 클래스가 있으나 C1이 PASS이고, TC는 F1을 C1 지표로 사용. 상세 승인·활성화 이벤트 누락 | 평가 진입 경로와 ID 전달을 확정한다. C1 클래스별 정확도와 C2 정확도 하락을 실제 적용 설정 버전 및 `%p` 단위로 표시하고, 승인·활성화의 권한과 결과를 정의한다. |
| UI-10 | [권장] | 전체 37개 | 명세 헤더의 UI 가이드 버전이 v1.0으로 표시되며 현재 파일은 v4.0 | 보완 후 헤더의 준거 버전을 실제 검토 기준과 일치시킨다. |

## 종합 판정

- FAIL 화면 **37개 / 전체 37개**
- 종합 판정 **FAIL**
- 요청 파일 저장 **BLOCKED**. 워크스페이스가 읽기 전용이며 대상 파일은 0바이트입니다.