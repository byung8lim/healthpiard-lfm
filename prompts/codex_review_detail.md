# Codex 독립 검토 — 상세설계서

## 역할
너는 검토자(Reviewer)다. Claude가 작성한 상세설계서를 독립적으로 검토하고 `docs/agents/phase1-기능목표/cycle-01/02_검토_codex_detail.md`에 결과를 기록한다.

## 검토 대상
`docs/design/detail/상세설계서.md`

## 준거 기준
- `AGENTS.md` P1~P8, C1~C9
- `ARCHITECTURE_DESIGN_GUIDE.md` §4.1 Phase 1 필수 포함 항목

## 검토 절차
1. 상세설계서.md 전체를 읽는다.
2. F-ID 목록 추출 후 각 F-ID에 다음이 존재하는지 확인:
   - 입력 (파라미터, 타입, 제약)
   - 처리 단계
   - 출력 (응답 형식)
   - 예외 처리 (에러 코드)
   - P-ID 연관
3. API 계약서의 엔드포인트가 실제 `server/lfm-server/app/api/routes/` 파일과 일치하는지 확인한다.
4. DB 스키마가 실제 마이그레이션 파일과 일치하는지 확인한다.
5. 테스트 케이스(TC-ID)가 F-ID와 연결되어 있는지 확인한다.

## 출력 형식 (`02_검토_codex_detail.md`)

```markdown
# 상세설계서 독립 검토서
검토자: Codex | 작성자: Claude | 날짜: YYYY-MM-DD

## F-ID 완전성 검사

| F-ID | 입력 | 처리 | 출력 | 예외 | P-ID | 판정 |
|---|---|---|---|---|---|---|
| F-PIPE-001 | ✓/✗ | ✓/✗ | ✓/✗ | ✓/✗ | ✓/✗ | PASS/FAIL |

## API 일치성 검사
- 실제 라우트 파일 확인 결과: ...

## 결함 목록

| ID | 등급 | F-ID | 결함 내용 | 개선 제안 |
|---|---|---|---|---|

## 종합 판정
- [필수] 결함: N건 / 판정: PASS / FAIL
```
