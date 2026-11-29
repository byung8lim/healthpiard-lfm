# Codex 지시서 — Phase 2 Cycle 1 재작성 (Step 3)

너는 AGENTS.md의 "작성자(Author)" 역할로 Phase 2 Cycle 1 **재작성**을 수행한다. **파일을 직접 저장하라** (이번 실행은 `--sandbox workspace-write`).

## 입력

1. 원본 초안: `docs/agents/phase2-아키텍처/cycle-01/01_초안_codex.md`
2. Claude의 검토 문서: `docs/agents/phase2-아키텍처/cycle-01/02_검토_claude.md`
3. 상위 참조: `AGENTS.md`, `docs/agents/phase0/현황분석.md`, `docs/agents/phase1-기능목표/cycle-01/03_재작성_codex.md`, `docs/agents/phase1-기능목표/cycle-01/04_취합_claude.md`

## 재작성 원칙 (AGENTS.md §4·§7)

- **덧붙이는 방향**이며 섹션 번호와 전체 뼈대는 유지한다.
- Claude의 검토는 **[채택] / [보류] / [미반영(사유)]** 중 하나로 처리하라. 미반영은 반드시 **근거**를 함께 표기.
- **[필수] 4건은 모두 채택을 기본값**으로 하되, 측정 가능성 또는 아키텍처 일관성이 훼손되는 경우에 한해 "보류" 가능. "보류" 시 대체안 필수.
- **[권장] 3건**은 특별한 반론이 없으면 채택.
- **[참고] 2건**은 작성자 재량으로 채택/미반영 결정.

## 재작성 대상 항목 (Claude 검토 §C 요약)

**[필수]**
1. **Evaluation 오케스트레이션**: `evaluation_run` 엔티티 신설 (§3) + 트리거 규칙 명세 (§4 서두 또는 §2 신설 소절) + Release Gate에 "평가 완전성" 자동 검사.
2. **Config 반영 지연 측정**: `training_run.config_version_bound_at` 추가 또는 `config_version_propagation_sample` 엔티티 신설 (§3) — Phase 1 P2 p95 지표의 데이터 수집 포인트.
3. **`class_assignment` 선택 규칙 + 영향 분석 책임**: §3.1 아래 "snapshot 생성 시 유효 assignment 선택" 원칙 + §2.3 또는 §4에 "label_change_impact_report" 자동 생성 책임(기존 `quarterly_report` 확장 가능).
4. **field_feedback 삭제-집계 분리**: `field_feedback_tombstone` 엔티티 신설 + `field_feedback_event.tombstone_ref` FK + **집계 불변 원칙** 명시 (confusion 행렬·분기 리포트는 당시 수치 동결).

**[권장]**
5. §1에 "ingest 비즈니스 로직의 Python 내부 서비스 단일 구현" 원칙 추가 (admin-api/ingest-api가 공통 서비스 호출).
6. `training_run.iteration_no` 비정규화 또는 `auto_pretrain_cycle` 상위 엔티티 (§3.3 또는 §3 신설).
7. Release Gate에 `release_meta.gate_flags.device_agreement_below_threshold` 자동 블로킹 플래그 + 인증 조합별 수치 저장.

**[참고]**
8. `approval_event.evidence_hashes`를 `evidence_refs: JSON<{hash, object_key, kind}[]>`로 확장.
9. feeder 테스트 모드의 Golden 바이트 익스포저 최소화 (세션당 샘플링 subset).

## 출력물

파일로 저장: `docs/agents/phase2-아키텍처/cycle-01/03_재작성_codex.md`

문서 서두에 **"변경 로그"** 테이블 필수:

| 검토 번호 | 등급 | 처리 | 반영 섹션 | 비고 |
|---|---|---|---|---|

본문은 초안의 모든 섹션을 유지하되, 반영 결과가 드러나도록 수정. [필수] 반영 위치에 **(검토 번호: XX 반영)** 주석 가능.

## 작성 규칙

- 한국어, 전체 분량 5000~7500단어 권장 (초안 + 반영 추가분).
- 모든 신규 수치·구조에 공식 출처 또는 코드 위치 인용.
- 불확실 지점은 `[Phase 3에서 확정]` 또는 `[Cycle 2 쟁점]` 명시.
- Phase 1에서 확정된 두 최상위 전제(플랫폼 비전·Lab→Field 격차)를 어긋나게 바꾸지 않는다.
- 결과물 비평 금지, 사람 비평 금지, 사실·근거로만 서술.

## 종료 조건

- [필수] 4건 모두 채택 또는 "보류+대체안" 처리.
- [권장] 3건 중 최소 2건 채택.
- 변경 로그 테이블 존재.
- 파일 저장 성공.

파일 저장 실패 시, 디렉토리에 대한 쓰기 권한 재확인 후 재시도. 이번 실행은 `--sandbox workspace-write`로 쓰기 허용됨.
