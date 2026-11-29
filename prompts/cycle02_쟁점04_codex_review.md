# Codex 지시서 — 쟁점-04 자동 반복 상태 검토 (간소)

너는 쟁점별 사이클의 **검토 담당**. 핵심 3개 질문 중심. `--sandbox workspace-write`.

## 입력

1. 검토 대상: `docs/agents/phase2-아키텍처/cycle-02-쟁점별분석/쟁점-04-자동반복상태/01_다각도분석_claude.md`
2. 참조:
   - Phase 2 §3.3 `auto_pretrain_cycle`, §4.8 오케스트레이션, §2.1·§3.4 `pipeline_run_ledger`
   - v3 `auto_orchestrator.py` 상태 관리 패턴

## 질문 3개

### 질문 1 — 상태 enum 적정 개수

Claude 1차 추천: 접근 Y (주 상태 4개 + 보조 필드). 반론 가능?
- 접근 X의 11개 enum이 운영 UX에 더 명확한가?
- Y의 "(state, active_phase, pause_reason) 조합" 해석 부담 실제로 큰가?
- 산업 표준(상태 머신 설계) 관점에서 권고

### 질문 2 — Z의 cycle_activity_log vs. pipeline_run_ledger 중복

Claude는 중복 위험으로 Z 배제. 재검토:
- Phase 2 §2.1·§3.4 `pipeline_run_ledger`가 이미 "전이 이력 전체 영속"
- Z의 `cycle_activity_log`가 **중복**인가, **다른 scope**(cycle 단위 세부)인가?
- 둘 다 필요한 경우가 있는가? 또는 pipeline_run_ledger에 cycle 전이도 넣으면 충분?

### 질문 3 — 타임아웃 기본값

Claude 제안: `data_wait_timeout_hours=72`, `approval_wait_timeout_hours=48`
- 기준선 데이터 없이 **임의 숫자**를 config 기본값으로 두는 것이 적절한가?
- Phase 1·2가 임의 수치를 "초기 운영 목표"로 명시한 선례 있음 (p95≤60초 등)
- 선택지: ① 지금 임의 기본값 명시 (조정 가능 표시), ② [Phase 3에서 확정], ③ 다른 방식

## 추가 확인

Claude 최종 추천: **접근 Y + pipeline_run_ledger 활용**.
- 동의/반대/부분 동의
- Phase 2 반영 상세에서 누락된 필수 필드·플로우

## 출력

파일: `docs/agents/phase2-아키텍처/cycle-02-쟁점별분석/쟁점-04-자동반복상태/02_검토_codex.md`

구조:
```markdown
# 쟁점-04 — 검토 (Codex)

## A. 전체 평가 (3~5줄)
## B. 질문 1 — 상태 enum 개수
## C. 질문 2 — Z vs. pipeline_run_ledger
## D. 질문 3 — 타임아웃 기본값
## E. Claude 추천 최종 판정
## F. 전달 사항
```

## 규칙

- **쉬운 한국어** (전문 용어 괄호 풀이)
- 1200~1800 단어
- §단위 또는 파일:줄번호 인용

## 종료

- 질문 1~3 답변
- 최종 판정 명시
- 파일 저장 성공
