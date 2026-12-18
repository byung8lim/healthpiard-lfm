# 산출물-PDF생성

## 목적
Markdown 산출물을 한글 깨짐 없이 PDF로 변환하는 Python 스크립트 작성 규칙을 제공한다.
Mermaid 다이어그램 PNG 렌더링, 표·코드블록·이미지 삽입, 엑셀 목록 생성까지 포함한다.

## 사전 조건

```bash
# Python 의존성
pip install reportlab pillow openpyxl

# Mermaid CLI (Node.js 필요)
npm install -g @mermaid-js/mermaid-cli   # mmdc 설치
```

Windows 한글 폰트 위치:
- `C:\Windows\Fonts\malgun.ttf` (맑은 고딕 Regular)
- `C:\Windows\Fonts\malgunbd.ttf` (맑은 고딕 Bold)

---

## pdf_common.py — 공용 모듈 전체 코드

```python
"""공용 Markdown→PDF 변환 모듈"""
from pathlib import Path
import re, subprocess, shutil, tempfile, os
from reportlab.platypus import (
    SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle,
    HRFlowable, PageBreak, Image as RLImage
)
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import mm
from reportlab.lib.colors import HexColor, black, white
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from PIL import Image as PILImage

# ── 폰트 등록 ─────────────────────────────────────────────
FONT_DIR = Path("C:/Windows/Fonts")
pdfmetrics.registerFont(TTFont("MalgunGothic",      str(FONT_DIR/"malgun.ttf")))
pdfmetrics.registerFont(TTFont("MalgunGothic-Bold", str(FONT_DIR/"malgunbd.ttf")))
pdfmetrics.registerFontFamily(
    "MalgunGothic",
    normal="MalgunGothic",
    bold="MalgunGothic-Bold",
)

# ── 레이아웃 상수 ──────────────────────────────────────────
PAGE_W, PAGE_H = A4
MARGIN = 18 * mm
BODY_FONT = "MalgunGothic"
BOLD_FONT = "MalgunGothic-Bold"
MONO_FONT = BODY_FONT   # Courier 완전 제거 → 한글 깨짐 방지

# ── 색상 ──────────────────────────────────────────────────
C_H1 = HexColor("#1a237e"); C_H2 = HexColor("#283593")
C_H3 = HexColor("#303f9f"); C_H4 = HexColor("#3949ab")
C_TH = HexColor("#3f51b5"); C_TR = HexColor("#e8eaf6")
C_CODE_BG = HexColor("#f5f5f5"); C_HR = HexColor("#9fa8da")

# ── 스타일 ────────────────────────────────────────────────
def _make_styles():
    ss = getSampleStyleSheet()
    base = dict(fontName=BODY_FONT, fontSize=10, leading=15,
                wordWrap="CJK", spaceAfter=4)
    defs = {
        "Body":      {**base},
        "H1":        {**base, "fontName":BOLD_FONT, "fontSize":18, "leading":24,
                      "textColor":C_H1, "spaceBefore":10, "spaceAfter":6},
        "H2":        {**base, "fontName":BOLD_FONT, "fontSize":15, "leading":20,
                      "textColor":C_H2, "spaceBefore":8, "spaceAfter":4},
        "H3":        {**base, "fontName":BOLD_FONT, "fontSize":13, "leading":17,
                      "textColor":C_H3, "spaceBefore":6, "spaceAfter":3},
        "H4":        {**base, "fontName":BOLD_FONT, "fontSize":11, "leading":15,
                      "textColor":C_H4, "spaceBefore":4, "spaceAfter":2},
        "Code":      {**base, "fontName":MONO_FONT, "fontSize":8.5, "leading":12,
                      "backColor":C_CODE_BG, "leftIndent":6, "rightIndent":6},
        "BulletItem":{**base, "leftIndent":12, "firstLineIndent":-12,
                      "bulletIndent":6},
        "TableCell": {**base, "fontSize":9, "leading":13, "wordWrap":"CJK"},
    }
    styles = {}
    for name, kw in defs.items():
        p = ParagraphStyle(name, parent=ss["Normal"], **kw)
        styles[name] = p
    return styles

STYLES = _make_styles()

# ── Mermaid 렌더링 ────────────────────────────────────────
_mermaid_queue: list[tuple[str, str]] = []   # (mmd_text, png_path)

def _enqueue_mermaid(mmd_text: str, out_dir: Path, prefix: str, idx: int) -> str:
    out_dir.mkdir(parents=True, exist_ok=True)
    png_path = str(out_dir / f"{prefix}_{idx:03d}.png")
    _mermaid_queue.append((mmd_text, png_path))
    return png_path

def flush_mermaid():
    """큐에 쌓인 Mermaid 블록을 일괄 렌더링"""
    _mmdc = shutil.which("mmdc.cmd") or shutil.which("mmdc") or "mmdc"
    cfg = {"theme": "default", "themeVariables": {"fontSize": "14px"}}
    import json
    with tempfile.NamedTemporaryFile("w", suffix=".json",
                                     delete=False, encoding="utf-8") as f:
        json.dump(cfg, f); cfg_f = f.name
    for mmd_text, png_path in _mermaid_queue:
        with tempfile.NamedTemporaryFile("w", suffix=".mmd",
                                          delete=False, encoding="utf-8") as f:
            f.write(mmd_text); src_f = f.name
        try:
            r = subprocess.run(
                [_mmdc, "-i", src_f, "-o", png_path,
                 "-c", cfg_f, "--size", "1600", "-b", "white", "-q"],
                capture_output=True, text=True, timeout=90,
                encoding="utf-8", errors="replace",
                shell=(_mmdc.endswith(".cmd"))
            )
            if r.returncode != 0:
                print(f"[WARN] mmdc failed: {r.stderr[:200]}")
        finally:
            os.unlink(src_f)
    os.unlink(cfg_f)
    _mermaid_queue.clear()

# ── Markdown 파서 ─────────────────────────────────────────
def parse_md(text: str, mermaid_out_dir=None, mermaid_prefix="diagram"):
    """Markdown 텍스트를 Reportlab Flowable 목록으로 변환"""
    story = []
    styles = STYLES
    avail_w = PAGE_W - 2 * MARGIN
    mermaid_idx = 0
    lines = text.splitlines()
    i = 0

    def _para(s, style="Body"):
        # 인라인 마크업 간단 변환
        s = re.sub(r'\*\*(.+?)\*\*', r'<b>\1</b>', s)
        s = re.sub(r'\*(.+?)\*',   r'<i>\1</i>', s)
        s = re.sub(r'`(.+?)`',     r'<font name="{}">\1</font>'.format(MONO_FONT), s)
        return Paragraph(s, styles[style])

    while i < len(lines):
        line = lines[i]

        # Mermaid 블록
        if line.strip().startswith("```mermaid"):
            mmd_lines = []
            i += 1
            while i < len(lines) and not lines[i].strip().startswith("```"):
                mmd_lines.append(lines[i]); i += 1
            mmd_text = "\n".join(mmd_lines)
            if mermaid_out_dir:
                png_path = _enqueue_mermaid(
                    mmd_text, Path(mermaid_out_dir),
                    mermaid_prefix, mermaid_idx)
                mermaid_idx += 1
                story.append(("MERMAID_IMAGE", png_path))
            else:
                story.append(Paragraph(f"[다이어그램: {mmd_text[:40]}...]", styles["Code"]))
            i += 1; continue

        # 코드 블록
        if line.strip().startswith("```"):
            code_lines = []
            i += 1
            while i < len(lines) and not lines[i].strip().startswith("```"):
                code_lines.append(lines[i]); i += 1
            code = "\n".join(code_lines)
            story.append(Paragraph(code.replace("\n", "<br/>"), styles["Code"]))
            story.append(Spacer(1, 4))
            i += 1; continue

        # 표 (| 로 시작)
        if line.startswith("|"):
            tbl_lines = []
            while i < len(lines) and lines[i].startswith("|"):
                tbl_lines.append(lines[i]); i += 1
            # 구분선 행 제거
            rows = [r for r in tbl_lines
                    if not re.match(r'^\|[-| :]+\|$', r.strip())]
            data = []
            for row in rows:
                cells = [c.strip() for c in row.strip().strip("|").split("|")]
                data.append([_para(c, "TableCell") for c in cells])
            if data:
                col_count = max(len(r) for r in data)
                col_w = avail_w / col_count
                tbl = Table(data, colWidths=[col_w] * col_count,
                            repeatRows=1)
                tbl.setStyle(TableStyle([
                    ("BACKGROUND", (0,0), (-1,0), C_TH),
                    ("TEXTCOLOR",  (0,0), (-1,0), white),
                    ("FONTNAME",   (0,0), (-1,0), BOLD_FONT),
                    ("ROWBACKGROUNDS", (0,1), (-1,-1), [white, C_TR]),
                    ("GRID", (0,0), (-1,-1), 0.3, C_HR),
                    ("VALIGN", (0,0), (-1,-1), "TOP"),
                    ("TOPPADDING",    (0,0), (-1,-1), 4),
                    ("BOTTOMPADDING", (0,0), (-1,-1), 4),
                    ("LEFTPADDING",   (0,0), (-1,-1), 5),
                    ("RIGHTPADDING",  (0,0), (-1,-1), 5),
                ]))
                story.append(tbl)
                story.append(Spacer(1, 6))
            continue

        # 제목
        m = re.match(r'^(#{1,4})\s+(.*)', line)
        if m:
            level = len(m.group(1))
            text_h = m.group(2).strip()
            style = f"H{level}"
            if level == 1:
                story.append(HRFlowable(width="100%", thickness=2, color=C_H1))
            story.append(_para(text_h, style))
            if level == 1:
                story.append(HRFlowable(width="100%", thickness=0.5, color=C_H1))
            story.append(Spacer(1, 2))
            i += 1; continue

        # 수평선
        if re.match(r'^---+$', line.strip()):
            story.append(HRFlowable(width="100%", thickness=0.5, color=C_HR))
            story.append(Spacer(1, 4))
            i += 1; continue

        # 목록
        if re.match(r'^[\-\*]\s+', line):
            text_b = re.sub(r'^[\-\*]\s+', '• ', line)
            story.append(_para(text_b, "BulletItem"))
            i += 1; continue

        # 번호 목록
        if re.match(r'^\d+\.\s+', line):
            text_b = re.sub(r'^(\d+)\.\s+', r'\1. ', line)
            story.append(_para(text_b, "BulletItem"))
            i += 1; continue

        # 빈 줄
        if not line.strip():
            story.append(Spacer(1, 4))
            i += 1; continue

        # 일반 텍스트
        story.append(_para(line))
        i += 1

    return story

# ── PDF 빌드 ──────────────────────────────────────────────
def build_pdf(out_path: str, title: str,
              md_path: str = None, md_text: str = None,
              mermaid_out_dir: str = None):
    """
    md_path 또는 md_text 중 하나를 받아 PDF를 생성한다.
    mermaid_out_dir: Mermaid PNG 출력 디렉토리 (None이면 텍스트로 대체)
    """
    if md_text is None and md_path:
        md_text = Path(md_path).read_text(encoding="utf-8")

    mermaid_prefix = Path(out_path).stem
    story = parse_md(md_text or "",
                     mermaid_out_dir=mermaid_out_dir,
                     mermaid_prefix=mermaid_prefix)

    # Mermaid 렌더링 실행
    if mermaid_out_dir:
        flush_mermaid()

    # MERMAID_IMAGE 플레이스홀더 → 실제 이미지
    final_story = []
    for item in story:
        if isinstance(item, tuple) and item[0] == "MERMAID_IMAGE":
            png_path = item[1]
            if Path(png_path).exists():
                try:
                    with PILImage.open(png_path) as pim:
                        iw, ih = pim.size
                    ratio = ih / iw
                    draw_w = PAGE_W - 2 * MARGIN
                    draw_h = draw_w * ratio
                    max_h  = (PAGE_H - 2 * MARGIN) * 0.72
                    if draw_h > max_h:
                        draw_h = max_h
                        draw_w = draw_h / ratio
                    final_story.append(RLImage(png_path, width=draw_w, height=draw_h))
                    final_story.append(Spacer(1, 8))
                except Exception as e:
                    final_story.append(Paragraph(f"[이미지 로드 실패: {e}]",
                                                  STYLES["Body"]))
            else:
                final_story.append(Paragraph("[Mermaid 렌더링 실패]", STYLES["Body"]))
        else:
            final_story.append(item)

    doc = SimpleDocTemplate(
        out_path,
        pagesize=A4,
        leftMargin=MARGIN, rightMargin=MARGIN,
        topMargin=MARGIN,  bottomMargin=MARGIN,
        title=title,
    )
    doc.build(final_story)
    print(f"✅ {out_path}")
```

---

## build_all_pdfs.py — 일괄 변환 스크립트 구조

```python
"""전체 산출물 MD → PDF 일괄 변환"""
from pathlib import Path
from pdf_common import build_pdf

BASE = Path("C:/dev/workspace/<프로젝트>/docs/산출물")
MERMAID_DIR = str(BASE / "phase2/mermaid_cache")

JOBS = [
    # (md 경로, pdf 출력 경로, 제목)
    (BASE/"phase0/01_현황분석.md",          BASE/"현황분석.pdf",       "현황분석"),
    (BASE/"phase1/01_기능목표.md",          BASE/"기능목표.pdf",       "기능목표 정의서"),
    (BASE/"phase2/01_아키텍처_정의서.md",   BASE/"아키텍처정의서.pdf", "아키텍처 정의서"),
    # ... 추가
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
        else:
            print(f"[SKIP] {md} 없음")

if __name__ == "__main__":
    main()
```

---

## 엑셀 산출물 목록 생성

```python
import openpyxl
from pathlib import Path

def build_excel_index(pdf_dir: Path, out_xlsx: Path):
    wb = openpyxl.Workbook()
    ws = wb.active
    ws.title = "산출물 목록"
    ws.append(["번호", "파일명", "제목", "크기(KB)", "비고"])

    pdfs = sorted(pdf_dir.glob("*.pdf"))
    for idx, p in enumerate(pdfs, 1):
        size_kb = round(p.stat().st_size / 1024, 1)
        ws.append([idx, p.name, p.stem.replace("_", " "), size_kb, ""])

    # 열 너비 자동 조정
    for col in ws.columns:
        max_len = max((len(str(c.value)) for c in col if c.value), default=10)
        ws.column_dimensions[col[0].column_letter].width = min(max_len + 4, 50)

    wb.save(out_xlsx)
    print(f"✅ {out_xlsx}")
```

---

## Mermaid 금지 패턴 (파서 오류 방지)

| 금지 | 허용 | 사유 |
|---|---|---|
| `[텍스트(괄호)]` 노드 | `[텍스트 괄호]` | `()` 가 Mermaid 파서 혼란 |
| `-w 1600` mmdc 옵션 | `--size 1600` | v12.2에서 `-w` 삭제됨 |
| `mmdc` 직접 호출 | `shutil.which("mmdc.cmd")` | Windows `.cmd` 파일 처리 |
| `shell=False` | `shell=(_mmdc.endswith(".cmd"))` | `.cmd` 실행에 shell=True 필요 |

---

## 문제 해결

| 증상 | 원인 | 해결 |
|---|---|---|
| 한글 깨짐 (`??`) | Courier 폰트 사용 | `MONO_FONT = BODY_FONT` |
| mmdc `파일을 찾을 수 없습니다` | `.cmd` 직접 실행 불가 | `shutil.which("mmdc.cmd")` + `shell=True` |
| `error: unknown option '-w'` | mmdc v12.2 옵션 변경 | `--size 1600` 사용 |
| `Parse error on line N: got 'PS'` | 노드명에 `()` 포함 | 괄호 제거 |
| `UnboundLocalError: PAGE_W` | import 전에 사용 | import 구문을 함수 상단으로 이동 |
