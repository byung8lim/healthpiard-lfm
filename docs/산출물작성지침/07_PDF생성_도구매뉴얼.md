# PDF 생성 도구 매뉴얼

> Markdown 산출물을 한글 깨짐 없이 PDF로 변환하는 방법을 설명한다.

---

## 1. 사전 준비

### Python 의존성 설치

```bash
pip install reportlab pillow openpyxl
```

### Mermaid CLI 설치 (Node.js 필요)

```bash
npm install -g @mermaid-js/mermaid-cli
```

### 한글 폰트 위치 확인 (Windows)

```
C:\Windows\Fonts\malgun.ttf    ← 맑은 고딕 Regular
C:\Windows\Fonts\malgunbd.ttf  ← 맑은 고딕 Bold
```

---

## 2. 핵심 설계 원칙

### 한글 깨짐 완전 방지

Courier 폰트를 절대 사용하지 않는다.
코드 블록 포함 모든 텍스트에 맑은 고딕 적용:

```python
BODY_FONT = "MalgunGothic"
MONO_FONT = BODY_FONT   # Courier 사용 금지
```

### Mermaid PNG 렌더링 흐름

```
Markdown 파일
  → parse_md() 호출 (Mermaid 블록 큐에 추가)
  → flush_mermaid() 호출 (mmdc로 PNG 생성)
  → MERMAID_IMAGE 플레이스홀더 → RLImage 삽입
  → PDF 빌드
```

---

## 3. pdf_common.py 핵심 함수

| 함수 | 역할 |
|---|---|
| `_make_styles()` | ParagraphStyle 정의 (H1~H4, Body, Code, BulletItem, TableCell) |
| `_enqueue_mermaid()` | Mermaid 블록을 렌더링 큐에 추가 |
| `flush_mermaid()` | 큐의 모든 Mermaid 블록을 mmdc로 PNG 렌더링 |
| `parse_md()` | Markdown → Reportlab Flowable 변환 |
| `build_pdf()` | 최종 PDF 생성 (md_path 또는 md_text 입력) |

---

## 4. build_all_pdfs.py 작성 방법

```python
from pathlib import Path
from pdf_common import build_pdf

BASE = Path("docs/산출물")
MERMAID_DIR = str(BASE / "phase2/mermaid_cache")

JOBS = [
    # (md 경로, pdf 출력 경로, 제목)
    (BASE/"phase0/01_현황분석.md", BASE/"현황분석.pdf", "현황분석"),
]

def main():
    for md, pdf, title in JOBS:
        if md.exists():
            build_pdf(
                out_path=str(pdf),
                title=title,
                md_path=str(md),
                mermaid_out_dir=MERMAID_DIR,
            )

if __name__ == "__main__":
    main()
```

---

## 5. 실행 방법

```bash
# 스크립트가 있는 디렉토리에서 실행
cd C:/dev/workspace/<프로젝트>
python build_all_pdfs.py
```

---

## 6. 엑셀 목록 생성

```python
import openpyxl
from pathlib import Path

def build_excel_index(pdf_dir: Path, out_xlsx: Path):
    wb = openpyxl.Workbook()
    ws = wb.active
    ws.title = "산출물 목록"
    ws.append(["번호", "파일명", "제목", "크기(KB)", "비고"])
    for idx, p in enumerate(sorted(pdf_dir.glob("*.pdf")), 1):
        ws.append([idx, p.name, p.stem.replace("_", " "),
                   round(p.stat().st_size / 1024, 1), ""])
    wb.save(out_xlsx)
```

---

## 7. 문제 해결 가이드

| 증상 | 원인 | 해결 방법 |
|---|---|---|
| 한글이 `??`로 출력 | Courier 폰트 사용 | `MONO_FONT = BODY_FONT` 설정 |
| `[WinError 2] 파일을 찾을 수 없습니다` | mmdc `.cmd` 직접 실행 불가 | `shutil.which("mmdc.cmd")` + `shell=True` |
| `error: unknown option '-w'` | mmdc v12.2 옵션 변경 | `-w 1600` → `--size 1600` |
| `Parse error on line N: got 'PS'` | 노드명에 `()` 포함 | 괄호 제거 |
| `UnboundLocalError: PAGE_W` | import 전에 변수 사용 | import 구문을 함수 상단으로 이동 |
| Mermaid PNG 비율 왜곡 | 이미지 크기 무시 | PIL로 원본 크기 읽어 비율 계산 후 삽입 |

---

## 8. PDF 평탄화 (하위 폴더 제거)

여러 phase 하위 폴더에 있는 PDF를 단일 경로로 모을 때:

```python
import shutil
from pathlib import Path

src_base = Path("docs/산출물")
dst_base = Path("docs/산출물")

for pdf in src_base.rglob("*.pdf"):
    if pdf.parent != dst_base:
        shutil.copy2(pdf, dst_base / pdf.name)
```
