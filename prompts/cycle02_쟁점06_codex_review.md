# Codex 지시서 — 쟁점-06 Golden 콜드 스타트 검토 (간소)

쟁점별 사이클 **검토 담당**. 핵심 3개 질문. `--sandbox workspace-write`.

## 입력

1. 검토 대상: `docs/agents/phase2-아키텍처/cycle-02-쟁점별분석/쟁점-06-Golden콜드스타트/01_다각도분석_claude.md`
2. 참조:
   - Phase 2 §2.4, §3.2 `golden_set_version`, §4.9 집계 불변, §6.1
   - Phase 1 §1 P1·P2
   - 쟁점-02 결정 (feedback_verifier·quality_owner 역할)
   - 쟁점-04 결정 (cycle 상태 머신)

## 질문 3개

### 질문 1 — Y 접근과 §4.9 원칙 충돌 여부

Claude 분석: Y(스냅샷 TEST 복사)가 §4.9 "스냅샷 TEST와 Golden 혼합 금지"와 **실제 충돌 아님** — 복사 시점에 완전 분리되면.
- 맞는 해석인가?
- 복사 후 Golden은 불변, 원본 스냅샷 TEST는 스냅샷 생애주기 따름 — 두 자료가 **같은 이미지 ID를 참조**하는 것 자체는 §4.9 위반 아닌가?
- 집계 시 "같은 이미지가 Golden 평가와 TEST 평가에 둘 다 쓰임"이 §4.9 집계 재현성에 문제 없는가?

### 질문 2 — 최소 표본 기준 10장

Claude 제안: config `golden_set.min_items_per_class=10`
- 통계적으로 신뢰 가능한 평가에 10장 충분한가?
- Phase 1 P2의 "클래스별 학습 이미지 30장"과의 관계 — **평가와 학습 분모가 다르다**는 명시가 필요한가?
- scikit-learn 혼동 행렬 통계에서 최소 표본 권고가 있는가?

### 질문 3 — golden_set_curator 역할 중복

Claude 제안: 신규 역할 `golden_set_curator`
- 쟁점-02에서 설계한 `feedback_verifier`·`quality_owner`와 **중복·충돌**인가?
- 또는 **별도 역할이 맞는가** (Golden 큐레이션은 field 검증과 다른 전문성)?
- 운영자 역할 체계 전체를 지금 확정할지, Phase 2.5/3에서 통합 설계할지

## 추가 확인

Claude 최종 추천: **X 기본 + Y 빠른 시작 보조, Z Phase 3 이관**.
- 동의/반대/부분 동의
- 누락된 필수 필드·플로우

## 출력

파일: `docs/agents/phase2-아키텍처/cycle-02-쟁점별분석/쟁점-06-Golden콜드스타트/02_검토_codex.md`

구조:
```markdown
# 쟁점-06 — 검토 (Codex)

## A. 전체 평가
## B. 질문 1 — Y와 §4.9 충돌
## C. 질문 2 — 최소 표본 기준
## D. 질문 3 — curator 역할 중복
## E. Claude 추천 최종 판정
## F. 전달 사항
```

## 규칙

- **쉬운 한국어** (전문 용어 괄호 풀이)
- 1200~1800 단어
- Phase 2 §단위 또는 코드 인용

## 종료

- 질문 3개 답변
- 최종 판정 명시
- 파일 저장 성공
