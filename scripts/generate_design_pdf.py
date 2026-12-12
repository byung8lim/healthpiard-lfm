"""
Design document PDF generator
Converts Markdown design docs to PDF using reportlab.
Usage: python scripts/generate_design_pdf.py
"""
import os
import re
import sys
from pathlib import Path

try:
    from reportlab.lib.pagesizes import A4
    from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
    from reportlab.lib.units import cm
    from reportlab.lib import colors
    from reportlab.platypus import (
        SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle,
        HRFlowable, PageBreak, Preformatted
    )
    from reportlab.pdfbase import pdfmetrics
    from reportlab.pdfbase.cidfonts import UnicodeCIDFont
except ImportError:
    print("reportlab not found. Install: pip install reportlab")
    sys.exit(1)

# Register CJK font for Korean
pdfmetrics.registerFont(UnicodeCIDFont('HeiseiMin-W3'))
CJK_FONT = 'HeiseiMin-W3'

BASE_DIR = Path(__file__).parent.parent
OUT_DIR = BASE_DIR / "docs" / "design" / "pdf"
OUT_DIR.mkdir(parents=True, exist_ok=True)

W, H = A4


def make_styles():
    base = getSampleStyleSheet()
    styles = {}
    styles['h1'] = ParagraphStyle(
        'h1', fontName=CJK_FONT, fontSize=18, leading=24,
        spaceAfter=12, spaceBefore=16, textColor=colors.HexColor('#1a1a2e')
    )
    styles['h2'] = ParagraphStyle(
        'h2', fontName=CJK_FONT, fontSize=14, leading=20,
        spaceAfter=8, spaceBefore=12, textColor=colors.HexColor('#16213e')
    )
    styles['h3'] = ParagraphStyle(
        'h3', fontName=CJK_FONT, fontSize=12, leading=16,
        spaceAfter=6, spaceBefore=10, textColor=colors.HexColor('#0f3460')
    )
    styles['body'] = ParagraphStyle(
        'body', fontName=CJK_FONT, fontSize=9, leading=14,
        spaceAfter=4
    )
    styles['code'] = ParagraphStyle(
        'code', fontName='Courier', fontSize=8, leading=12,
        spaceAfter=4, leftIndent=12,
        backColor=colors.HexColor('#f4f4f4'),
        borderColor=colors.HexColor('#cccccc'),
        borderWidth=0.5, borderPadding=6
    )
    styles['meta'] = ParagraphStyle(
        'meta', fontName=CJK_FONT, fontSize=8, leading=12,
        textColor=colors.grey, spaceAfter=12
    )
    return styles


def escape_xml(text):
    return (text
            .replace('&', '&amp;')
            .replace('<', '&lt;')
            .replace('>', '&gt;'))


def parse_table(lines):
    """Parse Markdown table rows into list of lists."""
    rows = []
    for line in lines:
        if re.match(r'\s*\|[-: |]+\|\s*$', line):
            continue
        cells = [c.strip() for c in line.strip().strip('|').split('|')]
        rows.append(cells)
    return rows


def build_table_flowable(rows, styles):
    if not rows:
        return []
    col_count = max(len(r) for r in rows)
    # Pad rows to same width
    padded = [r + [''] * (col_count - len(r)) for r in rows]
    tdata = []
    for i, row in enumerate(padded):
        tdata.append([
            Paragraph(escape_xml(str(cell)), styles['body'])
            for cell in row
        ])
    col_w = (W - 4 * cm) / col_count
    ts = TableStyle([
        ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#dde3f0')),
        ('FONTNAME', (0, 0), (-1, -1), CJK_FONT),
        ('FONTSIZE', (0, 0), (-1, -1), 8),
        ('GRID', (0, 0), (-1, -1), 0.3, colors.HexColor('#cccccc')),
        ('ROWBACKGROUNDS', (0, 1), (-1, -1), [colors.white, colors.HexColor('#f9f9ff')]),
        ('LEFTPADDING', (0, 0), (-1, -1), 4),
        ('RIGHTPADDING', (0, 0), (-1, -1), 4),
        ('TOPPADDING', (0, 0), (-1, -1), 3),
        ('BOTTOMPADDING', (0, 0), (-1, -1), 3),
        ('VALIGN', (0, 0), (-1, -1), 'TOP'),
    ])
    t = Table(tdata, colWidths=[col_w] * col_count, repeatRows=1)
    t.setStyle(ts)
    return [t, Spacer(1, 6)]


def md_to_flowables(md_text, styles):
    flowables = []
    lines = md_text.splitlines()
    i = 0
    in_code = False
    code_buf = []
    table_buf = []

    def flush_table():
        nonlocal table_buf
        if table_buf:
            flowables.extend(build_table_flowable(parse_table(table_buf), styles))
            table_buf = []

    while i < len(lines):
        line = lines[i]

        # Code block
        if line.strip().startswith('```'):
            flush_table()
            if not in_code:
                in_code = True
                code_buf = []
            else:
                in_code = False
                raw = '\n'.join(code_buf)
                # Split long lines
                display_lines = []
                for cl in code_buf:
                    if len(cl) > 90:
                        display_lines.append(cl[:90] + '…')
                    else:
                        display_lines.append(cl)
                pre = Preformatted('\n'.join(display_lines), styles['code'])
                flowables.append(pre)
                flowables.append(Spacer(1, 4))
                code_buf = []
            i += 1
            continue

        if in_code:
            code_buf.append(line)
            i += 1
            continue

        # Headings
        if line.startswith('# '):
            flush_table()
            text = escape_xml(line[2:].strip())
            flowables.append(Paragraph(text, styles['h1']))
            flowables.append(HRFlowable(width='100%', thickness=1,
                                        color=colors.HexColor('#16213e')))
            flowables.append(Spacer(1, 4))
            i += 1
            continue
        if line.startswith('## '):
            flush_table()
            text = escape_xml(line[3:].strip())
            flowables.append(Paragraph(text, styles['h2']))
            i += 1
            continue
        if line.startswith('### '):
            flush_table()
            text = escape_xml(line[4:].strip())
            flowables.append(Paragraph(text, styles['h3']))
            i += 1
            continue

        # Blockquote (metadata line)
        if line.startswith('> '):
            flush_table()
            text = escape_xml(line[2:].strip())
            flowables.append(Paragraph(text, styles['meta']))
            i += 1
            continue

        # Table row
        if line.strip().startswith('|'):
            table_buf.append(line)
            i += 1
            continue
        else:
            flush_table()

        # HR
        if re.match(r'^\s*[-*]{3,}\s*$', line):
            flowables.append(HRFlowable(width='100%', thickness=0.5,
                                        color=colors.lightgrey))
            flowables.append(Spacer(1, 4))
            i += 1
            continue

        # Blank line
        if not line.strip():
            flowables.append(Spacer(1, 4))
            i += 1
            continue

        # Normal paragraph (handle inline code, bold)
        text = escape_xml(line.strip())
        # Bold **text**
        text = re.sub(r'\*\*(.+?)\*\*', r'<b>\1</b>', text)
        # Inline code `text`
        text = re.sub(r'`([^`]+)`', r'<font name="Courier">\1</font>', text)
        flowables.append(Paragraph(text, styles['body']))
        i += 1

    flush_table()
    return flowables


def convert_md_to_pdf(md_path: Path, pdf_path: Path):
    styles = make_styles()
    text = md_path.read_text(encoding='utf-8')
    doc = SimpleDocTemplate(
        str(pdf_path),
        pagesize=A4,
        leftMargin=2 * cm, rightMargin=2 * cm,
        topMargin=2 * cm, bottomMargin=2 * cm,
        title=md_path.stem
    )
    flowables = md_to_flowables(text, styles)
    if not flowables:
        flowables = [Paragraph("(내용 없음)", styles['body'])]
    doc.build(flowables)
    print(f"  생성: {pdf_path.name}")


def main():
    targets = []

    # 아키텍처정의서, 상세설계서
    for md_rel in [
        "docs/design/architecture/아키텍처정의서.md",
        "docs/design/detail/상세설계서.md",
    ]:
        p = BASE_DIR / md_rel
        if p.exists():
            targets.append(p)
        else:
            print(f"  [건너뜀] 없음: {md_rel}")

    # 화면 명세 전체
    screens_dir = BASE_DIR / "docs" / "design" / "ui" / "screens"
    if screens_dir.exists():
        for md_file in sorted(screens_dir.glob("LFM.*.md")):
            targets.append(md_file)

    print(f"\n변환 대상: {len(targets)}개 파일")
    errors = []
    for md_path in targets:
        rel = md_path.relative_to(BASE_DIR)
        pdf_name = md_path.stem + ".pdf"
        pdf_path = OUT_DIR / pdf_name
        try:
            convert_md_to_pdf(md_path, pdf_path)
        except Exception as e:
            print(f"  [오류] {rel}: {e}")
            errors.append((rel, str(e)))

    print(f"\n완료: {len(targets) - len(errors)}개 성공, {len(errors)}개 실패")
    if errors:
        print("실패 목록:")
        for rel, err in errors:
            print(f"  {rel}: {err}")
    print(f"출력 경로: {OUT_DIR}")


if __name__ == "__main__":
    main()
