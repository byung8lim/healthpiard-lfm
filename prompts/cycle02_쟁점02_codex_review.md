# Codex 지시서 — 쟁점-02 맹검 검증 검토 (간소화)

너는 Phase 2 Cycle 2 "쟁점별 분석" 사이클의 **검토 담당**이다. Claude의 다각도 분석을 **핵심 3개 질문 중심**으로 검토하라. `--sandbox workspace-write`.

## 입력

1. 검토 대상: `docs/agents/phase2-아키텍처/cycle-02-쟁점별분석/쟁점-02-맹검검증서버집행/01_다각도분석_claude.md`
2. 필요 시 참조:
   - `docs/agents/phase2-아키텍처/cycle-01/03_재작성_codex.md` (§2.7, §3.4, §1.1, §4.9)
   - `docs/agents/phase1-기능목표/cycle-01/03_재작성_codex.md` (§1 P1)
   - `docs/agents/phase2.5-논리검증/cycle-V-1/03_모드B_보완_claude.md` (§1.3 B.5)

## 수행 범위 (간소화된 요청)

Claude가 접근 X/Y/Z 세 가지를 제시했고 **접근 X + Y의 감사 로그 결합**을 추천했다. 너는 다음을 수행:

### 질문 1 — 필드 커버리지

접근 X의 `/for-verification` 응답에서 **빠져야 할 필드가 완전한가**? 구체적으로:
- `predicted_class_version_id`, `self_label_version_id`는 명시적으로 빠짐
- 그러나 `score_vector`, `device_certification_id`, `contract_hash` 등이 **간접 힌트**가 될 수 있는가?
- 이미지 메타데이터(EXIF·장소 등)가 힌트가 되는가?
- 완전한 "가려야 할 필드 목록" 제시

### 질문 2 — 접근 Z 평가

Claude는 접근 Z(역할 기반)를 "Phase 2 범위 초과"로 배제했다. 반론 가능한가?
- 운영자 역할 체계는 **Phase 2.5 또는 Phase 3에서 어차피 필요**해지지 않는가?
- `approval_event.actor_id`가 operator를 참조한다면 operator 엔티티는 이미 Phase 2 암묵 범위 아닌가?
- Z를 **지금 도입**하는 비용 vs. **나중에 도입**하는 비용 비교

### 질문 3 — 감사 로그 설계

Claude가 제안한 `field_feedback_access_audit`:
- Phase 2 §4.9 집계 불변 원칙과 충돌하는가?
- 테이블 구조(필드·FK·인덱스)가 적절한가?
- 추가 필드(예: `access_outcome: enum('granted', 'denied')`)가 필요한가?
- 보존 기간은 어떻게?

### 추천 확인

최종: Claude의 "접근 X + Y 감사 로그 결합" 추천에 **동의/반대/부분 동의** 중 하나. 반대 또는 부분 동의면 대안.

## 출력

파일: `docs/agents/phase2-아키텍처/cycle-02-쟁점별분석/쟁점-02-맹검검증서버집행/02_검토_codex.md`

구조 (간결하게):
```markdown
# 쟁점-02 — 검토 (Codex)

## A. 전체 평가 (3-5줄)

## B. 질문 1 — 필드 커버리지
[가려야 할 완전한 필드 목록 + 각 필드 가리는 이유]

## C. 질문 2 — 접근 Z 평가
[찬반 근거 + 최종 판정 + 도입 시점 권고]

## D. 질문 3 — 감사 로그 설계
[충돌 여부 + 스키마 보강 + 보존 정책]

## E. Claude 추천 최종 판정
[동의/반대/부분 동의 + 근거]

## F. Claude 최선안 담당자에게 전달
[필수 반영·미해결 질문]
```

## 작성 규칙

- **쉬운 한국어** (어려운 용어 쓸 땐 괄호 풀이)
- 길이 **1200~1800단어** (쟁점-01의 절반 수준)
- Phase 2 원문 인용 시 `§단위` 또는 `파일:줄번호`

## 종료 조건

- 질문 1~3 모두 답변
- 최종 판정 명시
- 파일 저장 성공
