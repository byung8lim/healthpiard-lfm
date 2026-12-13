# Codex 독립 검토 — 아키텍처정의서

## 역할
너는 검토자(Reviewer)다. Claude가 작성한 아키텍처정의서를 독립적으로 검토하고 `docs/agents/phase1-기능목표/cycle-01/02_검토_codex_arch.md`에 결과를 기록한다.

## 검토 대상
`docs/design/architecture/아키텍처정의서.md`

## 준거 기준
- `AGENTS.md` (v8.1) — P1~P8 요건, C1~C9 완료 기준
- `ARCHITECTURE_DESIGN_GUIDE.md` — 필수 포함 항목
- `DIAGRAM_STYLE_GUIDE.md` — Zone 기반 도식, 브레드크럼, 콜아웃 ①②③

## 검토 절차
1. 아키텍처정의서.md 전체를 읽는다.
2. AGENTS.md P1~P8 각각에 대응하는 내용이 실제로 존재하는지 확인한다.
3. 다음 항목을 실제 소스코드(`server/lfm-server/app/`)와 대조하여 일치 여부를 검증한다:
   - API 라우트 목록
   - 모듈 역할 설명
   - Bleed-Class 수식
   - Dynamic Config 스키마
4. DIAGRAM_STYLE_GUIDE.md 기준으로 도식 요건 충족 여부 확인:
   - Zone 구분 존재 여부
   - 번호 콜아웃 ①②③ 존재 여부
   - 화살표 레이블 존재 여부
   - 브레드크럼 존재 여부

## 출력 형식 (`02_검토_codex_arch.md`)

```markdown
# 아키텍처정의서 독립 검토서
검토자: Codex | 작성자: Claude | 날짜: YYYY-MM-DD

## 잘된 점
- ...

## 결함 목록

| ID | 등급 | 위치 | 결함 내용 | 근거 | 개선 제안 |
|---|---|---|---|---|---|
| R-001 | [필수] | 2.3절 | ... | P1 요건 미충족 | ... |

## 종합 판정
- [필수] 결함: N건
- [권장] 결함: N건
- 판정: PASS / FAIL
```

결함 등급: `[필수]` (P1~P8 또는 C1~C9 미충족) / `[권장]` (품질 개선) / `[참고]` (확장성)
