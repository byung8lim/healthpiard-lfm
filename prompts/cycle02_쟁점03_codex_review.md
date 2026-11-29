# Codex 지시서 — 쟁점-03 격리 일괄 승인 범위 검토 (간소)

너는 Phase 2 Cycle 2 쟁점별 사이클의 **검토 담당**이다. 핵심 3개 질문 중심으로 검토. `--sandbox workspace-write`.

## 입력

1. 검토 대상: `docs/agents/phase2-아키텍처/cycle-02-쟁점별분석/쟁점-03-격리승인범위/01_다각도분석_claude.md`
2. 참조:
   - `docs/agents/phase2-아키텍처/cycle-01/03_재작성_codex.md` (§2.3, §3.1, §6.4, §4.9)
   - `docs/agents/phase2-아키텍처/cycle-02-쟁점별분석/쟁점-01-Bleed제외후모델/02_검토_codex.md` (쟁점-01에서 지적된 "불변 범위 해시" 아이디어)
   - `reference/healthpiard-lfm.v3/server/admin-server/backend/src/main/java/com/healthpiard/admin/BulkQualityService.java`

## 질문 3개

### 질문 1 — scope_hash 알고리즘

Claude 제안: "정렬된 isolation_id UUID 리스트를 ASCII 콜론으로 연결 후 SHA-256"
- Phase 2 §6.4 `isolation_access_control.scope_hash` 기존 필드 의미와 **정확히 일치**하는가?
- UUID 외에 이미지 해시·버전 등 **다른 식별자**도 포함해야 재현성·충돌 저항성이 강해지는가?
- 정규화 과정 (공백·대소문자·구분자)의 함정은?

### 질문 2 — Y 접근 1000 상한과 자동 사전학습 시나리오

v3 `selected`는 1000 상한. 자동 사전학습 반복에서 1회당 격리 후보 건수가 1000 넘을 가능성:
- Phase 2 §4.8 자동 트리거 흐름 또는 v3 `auto_orchestrator.py:348-439`의 pruning 로직을 참조하여 실제 **1회 반복 격리 건수 추정**
- 1000 넘으면 Y는 사실상 못 씀 → X(해시) 쓰지 않을 수 없음을 확인
- 자동 반복 시나리오의 **현실적 범위 크기** 평가

### 질문 3 — 접근 Z의 가치

Claude는 Z 배제 결정. 반론 가능한가?
- Z의 "조건 재사용" 기능이 플랫폼 비전에 **독립적 가치**가 있는가?
- X·Y로 커버되지 않는 **고유 유스케이스**가 있는가?
- 완전 배제 vs. **별도 기능**(rule-based auto-isolation 등)으로 분리 둘 중 어느 쪽?

## 추가 확인

Claude 최종 추천: **X 기본 + Y 보조, Z 배제**.
- 동의 / 반대 / 부분 동의 중 하나
- Phase 2 반영 상세에 **추가 필수 필드·플로우** 누락 여부

## 출력

파일: `docs/agents/phase2-아키텍처/cycle-02-쟁점별분석/쟁점-03-격리승인범위/02_검토_codex.md`

구조 간결:
```markdown
# 쟁점-03 — 검토 (Codex)

## A. 전체 평가 (3~5줄)
## B. 질문 1 — scope_hash 알고리즘
## C. 질문 2 — Y 1000 상한과 자동 반복
## D. 질문 3 — Z 가치 평가
## E. Claude 추천 최종 판정 (동의/반대/부분 동의)
## F. 전달 사항 (필수 반영·미해결)
```

## 규칙

- **쉬운 한국어** (어려운 용어는 괄호 풀이)
- 길이 1200~1800 단어
- Phase 2 §단위 또는 코드 파일:줄번호 인용

## 종료

- 질문 1~3 모두 답변
- 최종 판정 명시
- 파일 저장 성공
