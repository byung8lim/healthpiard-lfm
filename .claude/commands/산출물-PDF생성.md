산출물 PDF 일괄 변환을 시작합니다.

다음 스킬 파일을 읽으세요:
- `.claude/skills/산출물-PDF생성.md`

로드 후 아래를 수행하세요:

1. **환경 확인**
   - Python: `python --version`
   - 필수 패키지: `pip install reportlab pillow openpyxl`
   - mermaid-cli: `mmdc --version` (없으면 `npm install -g @mermaid-js/mermaid-cli`)

2. **변환 대상 파악**
   - `docs/산출물/` 하위 모든 `.md` 파일 목록 출력

3. **변환 실행**
   - 스킬 파일의 `pdf_common.py` 코드를 스크래치패드에 저장
   - 각 MD 파일을 PDF로 변환 (Mermaid → PNG 임베드 포함)
   - 완료 후 `docs/산출물/산출물_목록.xlsx` 생성

4. **결과 보고**
   - 성공/실패 파일 수
   - 렌더링된 Mermaid PNG 개수
   - 엑셀 경로
