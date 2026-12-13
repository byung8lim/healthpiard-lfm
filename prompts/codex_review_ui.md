# Codex 독립 검토 — 어드민 화면 명세

## 역할
너는 검토자(Reviewer)다. 37개 화면 명세 MD 파일을 독립 검토하고 `docs/agents/phase1-기능목표/cycle-01/02_검토_codex_ui.md`에 결과를 기록한다.

## 검토 대상
`docs/design/ui/screens/LFM.*.md` (37개 전체)

## 준거 기준
- `UI_DESIGN_GUIDE.md` — 화면 명세 필수 항목
- `DIAGRAM_STYLE_GUIDE.md` — 브레드크럼, 콜아웃
- `AGENTS.md` P7 (간섭 시각화 UI), P2 (런타임 설정 UI)

## 검토 절차
1. 37개 화면 MD를 순서대로 읽는다.
2. 각 화면에 다음이 존재하는지 확인:
   - 화면 ID (LFM.XXX.YYY 형식)
   - 접근 권한 (역할별)
   - 주요 기능 목록
   - API 연동 명세 (엔드포인트, 메서드)
   - 오류 처리 (빈 목록, 권한 없음 등)
3. P7 요건(간섭 행렬 시각화, 문제 이미지 조회)이 LFM.EVAL.MATRIX.md, LFM.EVAL.BLEED.md에 실제로 명세되었는지 확인한다.
4. P2 요건(런타임 설정)이 LFM.CFG.OPS.md에 명세되었는지 확인한다.

## 출력 형식 (`02_검토_codex_ui.md`)

```markdown
# 어드민 화면 명세 독립 검토서
검토자: Codex | 날짜: YYYY-MM-DD

## 화면별 완전성 검사 (37개)

| 화면 ID | 권한 | 기능목록 | API명세 | 오류처리 | 판정 |
|---|---|---|---|---|---|
| LFM.AUTH.LOGIN | ✓/✗ | ✓/✗ | ✓/✗ | ✓/✗ | PASS/FAIL |
...

## P7/P2 요건 충족 검사
- LFM.EVAL.MATRIX: ...
- LFM.EVAL.BLEED: ...
- LFM.CFG.OPS: ...

## 결함 목록

| ID | 등급 | 화면 | 결함 | 제안 |
|---|---|---|---|---|

## 종합 판정
- FAIL 화면: N개 / 전체: 37개 / 판정: PASS / FAIL
```
