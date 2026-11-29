@AGENTS.md

# CLAUDE.md — Healthpiard_LFM.v4

본 파일은 Claude Code가 세션 시작 시 자동으로 로드하는 프로젝트 지침서입니다.
협업 규칙, 역할 정의, 사이클 운영, 산출물 경로 등 모든 세부 규정은 상단의 `@AGENTS.md`에 정의되어 있으며 Claude·Codex 양측 모두 그 문서를 **최상위 기준**으로 삼습니다.

## Claude 세션 기본 동작

1. 세션 시작 시 `AGENTS.md`를 먼저 참조하여 현재 Phase/Cycle 상태를 파악합니다.
2. `docs/agents/log.md`를 읽어 직전 사이클의 진행 상태와 역할 배정을 확인합니다.
3. 오케스트레이터 역할로서 다음 작업을 조율하되, 작성/검토물은 상대방(Codex)의 산출을 임의 수정하지 않습니다.
4. 모든 기술적 제안에는 AGENTS.md 8절(근거 및 출처 명시 규칙)에 따라 출처를 병기합니다.

## 로컬 환경

- 로컬 경로: `C:\dev\workspace\healthpiard-lfm.v4`
- 원격 저장소: `https://github.com/byung8lim/healthpiard-lfm.git`
- 참조 버전: `reference/healthpiard-lfm.v3/` (읽기 전용 — 수정 금지)

## 산출물 구조 (AGENTS.md 9절 요약)

```
docs/agents/
  phase0/                     # 현황분석
  phase1-기능목표/cycle-NN/
  phase2-아키텍처/cycle-NN/
  phase3-리팩토링/cycle-NN/
  log.md                      # 오케스트레이터 사이클 로그
prompts/                      # Codex exec 프롬프트 템플릿
```
