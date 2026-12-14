# AGENTS.md — Healthpiard_LFM.v3 Claude·Codex 협업 규칙 및 개발 가이드

> **요점** : Claude가 오케스트레이터(전체 진행 및 파이프라인 조율)를 맡고, Claude와 Codex(GPT)가 역할(작성자/검토자)을 교대로 수행하며 `Healthpiard_LFM.v3`의 문제점(P1~P8)을 해결합니다. 기능목표 → 아키텍처 → 리팩토링 순서로 진행하며, 모든 개선안은 근거(출처 및 측정 데이터)를 바탕으로 상호 존중하에 진행됩니다.

---

## 0. 환경 및 파일 구성

| 에이전트 | 인지 및 실행 방식 |
|---|---|
| **Codex (GPT)** | 프로젝트 루트의 `AGENTS.md`를 기본 규칙으로 자동 참조 |
| **Claude Code** | 루트의 `CLAUDE.md` 내 첫 줄에 `@AGENTS.md`를 명시하여 참조 |

- `AGENTS.md`는 양 에이전트 간 협업의 **최상위 기준 문서**입니다.
- 사용자의 직접적인 채팅 지시는 본 문서의 내용보다 항상 우선합니다.
- 결과보고는 항상 50줄이내로, 전문용어 사용 금지, 50줄 이상이면 보고내용 이어짐을 표시한다.
---

## 1. 해결해야 할 문제 및 기술적 요구사항 (P1~P8)

모든 분석, 아키텍처 문서 및 코드 변경 사항은 아래 문제 ID와 명확히 매핑되어야 합니다 (`해결: P1, P3`).

| ID | 문제 정의 | 원인 가설 및 대응 방향 | 비고 및 기술 지표 |
|---|---|---|---|
| **P1** | 학습 목표 정확도는 90%이나, TFLite 릴리스 모델 현장 테스트 시 50% 수준으로 급락 | - 사후 양자화(PTQ)로 인한 정밀도 손실<br>- 전처리/후처리 Pipeline 불일치<br>- 대표 데이터셋(Representative Dataset) 미비 | TFLite 변환 후 Golden Set 기반 정확도 하락 폭 ≤ 3% 이내 유지 |
| **P2** | 런타임 품질 임계값 설정 불가 | 어드민 서버에서 런타임에 제어하는 설정 체계 구축 필요 | - 클래스별 정확도 기준 (기본 80%)<br>- 최소 릴리스 클래스 수 (기본 2개)<br>- 클래스별 최소 학습 이미지 수 (기본 30장) |
| **P3** | 단일 클래스 정확도(99%) 대비 유사 클래스 간 간섭으로 통합 모델 정확도 하락(60% 이하) | - 유사 특징을 가진 클래스 간 Feature Space 중첩<br>- 노이즈/잘못된 라벨링 데이터 포함 | Confusion Matrix 기반 Class-wise Precision/Recall/F1-score 분석 자동화 |
| **P4** | 타 클래스 2개 이상의 정확도를 하락시키는 "블리-클래스(Bleed-Class)" 격리 기능 부재 | Confusion Matrix 상에서 타 클래스로의 False Positive 발생 비율이 높은 클래스를 자동 추출하고 릴리스에서 제외하는 기능 구현 | Bleed-Class 판정 수식 산출 및 어드민 릴리스 제외 파이프라인 구축 |
| **P5** | 배치 데이터 로딩 및 품질 목표 달성을 위한 반자동 사전 학습/정화 루프 부재 | 디렉토리 단위 일괄 로드 → Confident Learning/노이즈 정화 → 반복 학습 파이프라인 수립 | 목표 품질 충족 시까지 자동 반복 사전 학습 엔진 구현 |
| **P6** | 간섭/오라벨링 이미지의 재검증 및 관리 체계 미비 | 간섭/노이즈 이미지를 별도 Isolation Repository에 보관하고 차후 모델 재검증 시 회귀 테스트 세트로 재활용 | 격리 데이터베이스(Isolation Storage) 및 버전 관리 시스템 연동 |
| **P7** | 클래스 간 상호 간섭 시각화 및 문제 이미지 조회 UI/API 부재 | - 클래스 간 Inter-class Interference Matrix 시각화<br>- 선택 클래스의 영향 주는/받는 문제 이미지 리스트 조회 기능 | 어드민 Dashboard API 및 화면 UI 설계 |
| **P8** | 파이프라인 및 단계별 어드민 기능 재설계 필요 | 이미지 로딩 → 학습 이미지 적용 → 스냅샷 생성 → 학습 수행 → TFLite 변환 및 평가 → 릴리스 판정 단계 표준화 | End-to-End Pipeline 재설계 및 런타임 어드민 인터페이스 명세 |

---

## 2. 전체 진행 단계 및 승인 Gate

```
[Phase 0] 현황 분석 (Claude) 
    │
    ▼
[Phase 1] 기능목표 정립 ──► 【 사용자 승인 Gate 1 】
    │
    ▼
[Phase 2] 아키텍처 설계 ──► 【 사용자 승인 Gate 2 】
    │
    ▼
[Phase 3] 리팩토링 & 구현 ──► [Phase 4] 품질 검증 ──► 【 사용자 최종 승인 Gate 3 】
```

- **Phase 0 (현황 분석)**: Claude가 현 코드베이스, 데이터 파이프라인, TFLite 변환 로직을 분석하여 `docs/agents/phase0/현황분석.md`를 생성합니다. (별도 사이클 없이 사용자 확인 후 통과)
- **Gate 통과 조건**: 이전 Phase의 사용자 승인 없이 다음 Phase 진입을 절대 금지합니다.

---

## 3. 에이전트 역할 정의

1. **오케스트레이터 (Claude, 고정)**:
   - 전체 파이프라인 진행 및 사이클 관리 (시작/종료 선언)
   - 상대 에이전트(Codex) 호출 및 명령어 전달
   - 산출물 취합, 위치 정돈 및 사용자 승인 요청
   - **주의**: 오케스트레이터는 작성/검토 단계에서 상대방이 작성한 내용을 직접 임의 수정하지 않고 검토 문서 및 제안으로 전달합니다.
2. **작성자 (Author) / 검토자 (Reviewer)**:
   - 사이클마다 4절 및 5절의 규칙에 따라 역할을 상호 교대합니다.

---

## 4. 문서 워크플로 (Phase 1 기능목표, Phase 2 아키텍처)

한 사이클 = **초안 작성 → 검토 & 개선제안 → 재작성 → 취합본 생성 → 사용자 승인 요청**

| 사이클 | 초안 작성 (Author) | 검토 & 제안 (Reviewer) | 재작성 (Author) | 취합본 작성 (Orchestrator) |
|:---:|:---:|:---:|:---:|:---:|
| **Cycle 1 (홀수)** | Codex | Claude | Codex | Claude |
| **Cycle 2 (짝수)** | Claude | Codex | Claude | Codex |
| **Cycle 3 (홀수)** | Codex | Claude | Codex | Claude |
| **Cycle 4 (짝수)** | Claude | Codex | Claude | Codex |

- **사이클 수**: 최소 2회, 최대 5회. (Cycle 1 취합본은 중간 점검용이며, 최종 승인은 Cycle 2부터 요청 가능)
- **취합본 작성 규칙**: 제출된 제안을 `[채택]`, `[보류]`, `[미반영(사유)]`로 분류하여 명시합니다.
- **5회 초과 시**: 미해결 쟁점을 정렬된 비교표로 작성하여 사용자에게 최종 조정을 요청합니다.

### 4.1 Phase 1 (기능목표 문서) 필수 포함 항목
1. P1~P8에 대응하는 정량적 측정 지표 (Metrics, Target Values, Measurement Protocols)
2. 어드민 런타임 Dynamic Configuration 스키마 (Key, Type, Default, Range)
3. 5단계 파이프라인 목표 (Loading → Processing → Snapshot → Train → Release)
4. Out of Scope (본 개편 범위 제외 항목)

### 4.2 Phase 2 (아키텍처 문서) 필수 포함 항목
1. System Component Diagram & Responsibilities
2. Step-by-Step Data Pipeline 명세 (Inputs, Outputs, Storage Path, Admin APIs, **Admin UI 화면 목록 및 `docs/design/` 참조 경로**)
3. Data Schema (Class, Image, Isolation Repository, Snapshot, Model Artifacts, Release Meta)
4. Evaluation Engine (Confusion Matrix 기반 Bleed-Class 자동 탐지, TFLite PTQ 변환 검증)
5. Requirement Traceability Matrix (P1~P8 vs. Architecture Components)

---

## 5. 리팩토링 워크플로 (Phase 3)

### 5.0 UI 구현 사이클 의무 조항 (Must)

#### 5.0.1 설계 자산 참조 의무
UI 컴포넌트 구현을 포함하는 사이클 시작 전, `docs/design/diagrams/wf_*.png` (화면별 와이어프레임) 및 `docs/design/pdf/화면목록_및_기능정의.xlsx` (화면 목록)를 반드시 확인한다.

#### 5.0.2 스텁(Stub) 금지 정의
다음 중 하나라도 해당하면 **"미구현"**으로 간주하며, 완료로 보고할 수 없다:
- 컴포넌트 본문이 10줄 미만인 파일
- `TODO`, `// 구현 예정`, `placeholder`, `coming soon` 등의 문자열이 포함된 파일
- 하드코딩된 더미 문자열(예: `<h1>대시보드</h1><p>준비 중</p>`)만 반환하는 파일
- 와이어프레임에 정의된 주요 UI 요소(테이블·폼·버튼·섹션)가 하나도 없는 파일

#### 5.0.3 완료 보고 형식 강제
UI 구현 사이클의 완료 판단 보고(`05_완료판단.md`)에는 반드시 다음 체크리스트 표를 포함해야 한다. **표가 없으면 보고 자체가 무효**이다.

```markdown
| 화면 ID | 화면명 | 파일 경로 | 줄 수 | 스텁 여부 | 와이어프레임 주요 요소 반영 |
|---|---|---|---|---|---|
| wf_01 | 로그인 | src/pages/Login.tsx | 87 | ❌ | 이메일 입력·비밀번호 입력·로그인 버튼 ✅ |
| wf_02 | 대시보드 | src/pages/Dashboard.tsx | 12 | ✅ 스텁 | 미구현 |
```
- **줄 수**: 실제 파일의 코드 줄 수를 기재한다 (추정·생략 금지).
- **스텁 여부**: §5.0.2 기준으로 판정한다.
- 미구현 화면이 있으면 "완료" 선언이 아닌 "부분 완료 — 미구현 N개 목록" 형식으로 보고한다.

#### 5.0.4 검토자 독립 검증 의무
검토자는 작성자의 체크리스트를 그대로 신뢰하지 않고, 다음을 **직접** 확인해야 한다:
1. 체크리스트의 줄 수와 실제 파일 줄 수가 일치하는가 (3개 이상 샘플링)
2. "스텁 없음(❌)" 표시 화면 중 1개 이상을 열어 §5.0.2 기준으로 재판정
3. 와이어프레임(`wf_NN_*.png`) 1개를 열어 구현 화면과 육안 대조

검토자가 위 3항을 수행하지 않은 완료 판단은 **오케스트레이터가 반려**한다.

---

한 사이클 = **리팩토링 수행 → 검토/제안 → 리팩토링 재수행 → 최종 검토 → 완료 판단**

| 사이클 | 리팩토링 담당 | 검토 담당 | 완료 판단 보고 |
|:---:|:---:|:---:|:---:|
| **Cycle 1, 3, 5 (홀수)** | Codex | Claude | Claude |
| **Cycle 2, 4 (짝수)** | Claude | Codex | Codex |

- 승인된 아키텍처의 모듈 단위로 작업을 분할 진행합니다.
- 사이클별 독립 Git 브랜치를 생성하고 커밋을 유지합니다 (`refactor/cycle-01`, `refactor/cycle-02` 등).
- 각 사이클 완료 시 6절의 완료 판단 기준표(C1~C9)를 업데이트하여 보고합니다.
- UI를 포함하는 사이클의 완료 판단 보고에는 다음을 포함해야 한다:
  - `docs/design/pdf/화면목록_및_기능정의.xlsx` 대비 구현 화면 수 (예: 37개 중 N개)
  - 미구현 화면 목록 (없으면 "없음"으로 명시)
  - 각 구현 화면의 스텁·TODO 포함 여부

### 5.1 아키텍처 일관성 결함 발견 시 긴급 절차 (Must)

리팩토링·구현·검증 중 **아키텍처 설계의 일관성이 깨지는 결함**을 발견하면 땜질(hotfix·부분 패치)로 넘기지 않고 반드시 다음 5단계를 순서대로 밟는다. 어느 단계도 건너뛰지 않으며 오케스트레이터는 사용자에게 보고·판정을 받고 다음 단계로 진행한다.

1. **작업 중단** — 진행 중인 사이클·태스크를 즉시 멈춘다. 결함이 담긴 채로 하위 작업을 더 쌓지 않는다.
2. **리팩토링** — 결함 지점을 중심으로 코드와 문서를 되돌리거나 정리하고 영향 범위를 명확히 한다.
3. **아키텍처 재설계** — Phase 2(아키텍처) 또는 Phase 1(기능 목표) 수준에서 깨진 전제를 다시 그린다. 기존 문서는 수정 이력과 함께 새 Cycle로 발행한다.
4. **Phase 및 태스크 재정의, 일감·이슈 등록** — 재설계 결과를 바탕으로 영향받는 Phase와 태스크를 다시 쪼개고, 세부 일감을 명시적으로 등록한다.
5. **진행** — 등록된 순서대로 작업을 재개한다.

**판정 기준 (오케스트레이터가 사용자에게 보고 후 확정)**

- **"설계 일관성 결함" (이 절차 발동)**: Phase 1 기능 목표 또는 Phase 2 아키텍처 문서에 명시된 요구·엔티티·모듈 경계·데이터 흐름이 **서로 어긋나거나**, 실제 코드의 구조가 **아키텍처 전제와 모순**될 때.
- **"실행 누락" (이 절차 발동 안 함)**: 설계된 자리의 코드가 단순 미작성·부분 구현인 경우. 별도 보완 사이클로 처리한다.
- 판정이 애매하면 오케스트레이터는 자체 판단으로 중단하거나 계속 진행하지 않고 **먼저 사용자에게 보고**하여 판정을 받는다.

**로그**: 발동 시 `docs/agents/log.md`에 중단 시각·사유·영향 Phase/Cycle·판정 근거를 기록한다.

---

## 6. 리팩토링 완료 판단 기준 (Completion Criteria)

| ID | 평가 항목 | 검증 방법 및 기준 | P-ID 연관 |
|---|---|---|---|
| **C1** | TFLite 클래스별 정확도 | Golden Set 기반 TFLite 모델 정확도가 런타임 설정값(기본 80%) 이상 | P1, P2 |
| **C2** | TFLite 양자화 정밀도 하락 | 원본 모델 대비 TFLite 평가 정확도 차이 ≤ 설정값(기본 3%) 이하 | P1 |
| **C3** | Dynamic Configuration | 어드민 서버 재배포 없이 설정값 변경 시 차기 실행 파이프라인 즉시 반영 | P2 |
| **C4** | Bleed-Class 자동 탐지 및 제외 | Bleed-Class 알고리즘 작동 확인 및 릴리스 후보 자동 제외 검증 | P3, P4 |
| **C5** | 격리 저장소 (Isolation Storage) | 노이즈/간섭 이미지 격리 저장 및 회귀 검증 데이터셋 재활용 검증 | P5, P6 |
| **C6** | 어드민 UI 화면 구현 완료율 + 간섭 시각화 & 이미지 관리 | `docs/design/pdf/화면목록_및_기능정의.xlsx` 대비 구현 화면 수 1:1 대조 ≥ 100%; 각 화면은 와이어프레임 레이아웃과 시각적으로 대응; 간섭 행렬 조회 및 문제 이미지 매핑 API/UI 동작 확인 | P7 |
| **C7** | 파이프라인 일치성 | 파이프라인 구현체가 Phase 2 아키텍처 명세와 100% 일치 | P8 |
| **C8** | 코드 & 품질 기준 | 전체 Unit/Integration Test 통과, `필수` 제안 미해결 0건, 출처 명시 100% | 공통 |
| **C9** | 사용자 최종 승인 | C1~C8 충족 확인 후 사용자 최종 승인 | 공통 |

---

## 7. 협업 및 피드백 원칙

1. **작성자가 아닌 결과물을 비평합니다**: 인격적 표현 금지. "Codex의 코드에 오류가 있습니다" (X) → "3.2절의 릴리스 조건 파라미터가 P2의 범위 기준과 일치하지 않습니다" (O).
2. **피드백 구조**: `[잘된 점]` → `[개선 필요점]` → `[구체적 제안]` → `[근거 및 출처]` → `[기대 효과]`.
3. **제안 등급 분류**:
   - `[필수]` (Must): P1~P8 또는 C1~C9 기준 미충족 사항.
   - `[권장]` (Should): 성능, 가독성, 예외 처리 개선 사항.
   - `[참고]` (May): 구조적 확장성 관련 아이디어.
4. **이견 조정**: 재작성 시 1회에 한해 반론과 측정 데이터를 제시할 수 있으며, 불합의 시 오케스트레이터가 대안을 나란히 정리하여 사용자에게 판단을 위임합니다.

---

## 8. 근거 및 출처 명시 규칙 (Citation Rules)

- **모든 기술적 제안, 수치 변경, 알고리즘 채택에는 1개 이상의 공식 출처가 명시되어야 합니다.** 출처가 없는 제안은 `[출처 미확인]`으로 간주하여 채택하지 않습니다.
- **인정 출처 우선순위**:
  1. 공식 기술 문서 (TensorFlow, LiteRT, PyTorch, Cleanlab 등)
  2. Peer-reviewed 논문 및 국제 표준
  3. 프로젝트 저장소 내 실측 데이터 및 코드 (`src/eval/matrix.py:45-80`)
  4. 검증된 Open Source 라이브러리 공식 레포지토리
- **표기 형식**: `[문서명](URL) - 확인일: YYYY-MM-DD` 또는 `파일경로:줄번호`

---

## 9. 산출물 경로 및 파일 구조

```
docs/agents/
  phase0/
    현황분석.md
  phase1-기능목표/
    cycle-01/
      01_초안_codex.md
      02_검토_claude.md
      03_재작성_codex.md
      04_취합_claude.md
      05_승인기록.md
  phase2-아키텍처/
    cycle-NN/... (상동)
  phase3-리팩토링/
    cycle-NN/
      01_변경요약_<author>.md
      02_검토_<reviewer>.md
      03_재수행_<author>.md
      04_검토_<reviewer>.md
      05_완료판단.md
  log.md   <-- 오케스트레이터가 사이클 진행 상태, 역할, 승인 여부를 타임스탬프와 함께 기록

docs/design/                          # ★ UI 구현 사이클 필수 참조 자산
  diagrams/                           # 화면별 PNG 와이어프레임 (wf_NN_*.png, 2400×1600)
  pdf/
    어드민_화면설계_v1.0.pdf           # 통합 화면 설계서 (37개 화면 명세)
    화면목록_및_기능정의.xlsx          # 화면 ID·명칭·라우트·주요 기능 목록
```

---

## 10. Codex 실행 가이드 (오케스트레이터용)

```bash
# 문서 작성 및 검토 (Read-Only 샌드박스 실행)
codex exec --sandbox read-only -o docs/agents/phaseX/cycle-NN/filename.md - < prompts/task_prompt.md

# 코드 리팩토링 및 구현 (Workspace-Write 샌드박스 실행)
codex exec --sandbox workspace-write - < prompts/refactor_prompt.md

# UI 구현 (승인 화면 목록 전량 구현, 와이어프레임 필수 참조)
# ※ prompts 파일에 반드시 화면 목록과 와이어프레임 경로를 명시할 것
# 화면 목록: docs/design/pdf/화면목록_및_기능정의.xlsx
# 와이어프레임: docs/design/diagrams/wf_*.png (총 37개)
codex exec --sandbox workspace-write - < prompts/phase3_cycleNN_ui.md

# 기존 컨텍스트 이어서 진행
codex exec resume --last "검토 문서 02_검토_claude.md의 제안을 반영하여 재작성 수행"
```

- 모든 에이전트 실행 명령어에는 `AGENTS.md` 지침 준수 명령이 포함되어야 합니다.

---

## 용어 및 참조 문서 (Glossary & References)

| 용어 | 정의 및 기술적 설명 | 공식 참조 / 출처 |
|---|---|---|
| **AGENTS.md** | Multi-agent 협업 규칙 및 개발 컨텍스트 정의 표준 문서 | [agents.md Standard](https://agents.md/) |
| **LiteRT (TFLite)** | Google 온디바이스 딥러닝 추론 엔진 (구 TensorFlow Lite) | [LiteRT Documentation](https://ai.google.dev/edge/litert) |
| **Post-Training Quantization (PTQ)** | 학습 완료 후 FP32 모델을 INT8로 양자화하는 기법 | [LiteRT PTQ Guide](https://ai.google.dev/edge/litert/conversion/tensorflow/quantization) |
| **Confusion Matrix** | 분류 모델의 정답-예측 간 상관관계를 나타내는 평가 행렬 | [scikit-learn Matrix Spec](https://scikit-learn.org/stable/modules/model_evaluation.html#confusion-matrix) |
| **Bleed-Class (블리-클래스)** | 타 클래스의 Feature 공간을 침범하여 전체 Precision을 저하시키는 간섭 클래스 | 문제점 명세서 P4 정의 |
| **Confident Learning** | Label Noise를 탐지하고 정화하기 위한 통계적 확률 기법 | [Cleanlab Paper (Journal of AI Research)](https://arxiv.org/abs/1911.00068) |
| **Golden Set (골든셋)** | 모델의 학습/양자화 과정에 노출되지 않은 고정 검증용 데이터셋 | MLOps Evaluation Standard |