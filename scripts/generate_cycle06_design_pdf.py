"""Cycle 6 설계서 Markdown → PDF 변환.

사용: python scripts/generate_cycle06_design_pdf.py
입력: docs/agents/phase3-리팩토링/cycle-06/01_설계서_claude.md
출력: output/pdf/Cycle06_설계서.pdf
"""
from __future__ import annotations

import re
from pathlib import Path

from reportlab.lib import colors
from reportlab.lib.enums import TA_LEFT
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.units import mm
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import (
    BaseDocTemplate,
    Frame,
    KeepTogether,
    PageBreak,
    PageTemplate,
    Paragraph,
    Preformatted,
    Spacer,
    Table,
    TableStyle,
)

ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / "docs" / "agents" / "phase3-리팩토링" / "cycle-06" / "01_설계서_claude.md"
OUTPUT = ROOT / "output" / "pdf" / "Cycle06_설계서.pdf"


def register_fonts() -> tuple[str, str, str]:
    regular_candidates = [
        Path(r"C:\Windows\Fonts\malgun.ttf"),
        Path(r"C:\Windows\Fonts\gulim.ttc"),
    ]
    bold_candidates = [
        Path(r"C:\Windows\Fonts\malgunbd.ttf"),
        Path(r"C:\Windows\Fonts\gulim.ttc"),
    ]
    mono_candidates = [
        Path(r"C:\Windows\Fonts\consola.ttf"),
        Path(r"C:\Windows\Fonts\cour.ttf"),
    ]
    regular = next(p for p in regular_candidates if p.exists())
    bold = next(p for p in bold_candidates if p.exists())
    mono = next(p for p in mono_candidates if p.exists())
    pdfmetrics.registerFont(TTFont("K", str(regular)))
    pdfmetrics.registerFont(TTFont("K-B", str(bold)))
    pdfmetrics.registerFont(TTFont("Mono", str(mono)))
    return "K", "K-B", "Mono"


def build_styles(regular: str, bold: str, mono: str) -> dict:
    return {
        "title": ParagraphStyle(
            name="Title", fontName=bold, fontSize=18, leading=24,
            textColor=colors.HexColor("#17324D"), spaceAfter=6,
        ),
        "subtitle": ParagraphStyle(
            name="Subtitle", fontName=regular, fontSize=10, leading=14,
            textColor=colors.HexColor("#4D6475"), spaceAfter=16,
        ),
        "h1": ParagraphStyle(
            name="H1", fontName=bold, fontSize=14.5, leading=20,
            textColor=colors.HexColor("#1F3A52"),
            spaceBefore=14, spaceAfter=8,
            borderPadding=4, leftIndent=0,
        ),
        "h2": ParagraphStyle(
            name="H2", fontName=bold, fontSize=12.5, leading=17,
            textColor=colors.HexColor("#2F4B63"),
            spaceBefore=10, spaceAfter=5,
        ),
        "h3": ParagraphStyle(
            name="H3", fontName=bold, fontSize=11, leading=15,
            textColor=colors.HexColor("#3F5D77"),
            spaceBefore=6, spaceAfter=3,
        ),
        "body": ParagraphStyle(
            name="Body", fontName=regular, fontSize=9.5, leading=14,
            alignment=TA_LEFT, spaceAfter=4,
        ),
        "li": ParagraphStyle(
            name="LI", fontName=regular, fontSize=9.5, leading=14,
            leftIndent=12, bulletIndent=2, spaceAfter=2,
        ),
        "quote": ParagraphStyle(
            name="Quote", fontName=regular, fontSize=9, leading=13,
            textColor=colors.HexColor("#4D6475"),
            leftIndent=8, borderPadding=6, spaceAfter=10,
            backColor=colors.HexColor("#F3F5F8"),
        ),
        "code": ParagraphStyle(
            name="Code", fontName=mono, fontSize=8.2, leading=11,
            textColor=colors.HexColor("#1F3A52"), leftIndent=4,
        ),
    }


def md_inline(text: str) -> str:
    """인라인 마크업 → reportlab Paragraph 마크업."""
    text = text.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")
    # 굵은글씨 **..**
    text = re.sub(r"\*\*(.+?)\*\*", r"<b>\1</b>", text)
    # 인라인 코드 `..`
    text = re.sub(r"`([^`]+?)`", r'<font name="Mono" size="8.5" color="#1F3A52">\1</font>', text)
    # 링크 [text](url)
    text = re.sub(r"\[([^\]]+?)\]\(([^)]+?)\)", r'<font color="#1F5FAD"><u>\1</u></font>', text)
    return text


def parse_table(lines: list[str], start: int) -> tuple[Table | None, int]:
    """파이프 표 블록 파싱."""
    end = start
    rows = []
    while end < len(lines) and "|" in lines[end]:
        row = [c.strip() for c in lines[end].strip().strip("|").split("|")]
        rows.append(row)
        end += 1
    if len(rows) < 2:
        return None, start
    # 2번째 줄은 구분선
    if not all(re.match(r":?-+:?", c.strip()) for c in rows[1]):
        return None, start
    header = rows[0]
    body = rows[2:]
    data = [[Paragraph(md_inline(c), ParagraphStyle(
        name="th", fontName="K-B", fontSize=8.8, leading=12,
        textColor=colors.white, alignment=TA_LEFT,
    )) for c in header]]
    for row in body:
        # 맞춤
        while len(row) < len(header):
            row.append("")
        data.append([Paragraph(md_inline(c), ParagraphStyle(
            name="td", fontName="K", fontSize=8.8, leading=12, alignment=TA_LEFT,
        )) for c in row])

    # 열 너비 계산 (단순 균등 분배)
    page_w = A4[0] - 40 * mm
    n_cols = len(header)
    col_w = [page_w / n_cols] * n_cols

    table = Table(data, colWidths=col_w, repeatRows=1)
    table.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#2F4B63")),
        ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
        ("GRID", (0, 0), (-1, -1), 0.3, colors.HexColor("#A6B5C4")),
        ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#F7F9FB")]),
        ("VALIGN", (0, 0), (-1, -1), "TOP"),
        ("LEFTPADDING", (0, 0), (-1, -1), 5),
        ("RIGHTPADDING", (0, 0), (-1, -1), 5),
        ("TOPPADDING", (0, 0), (-1, -1), 4),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
    ]))
    return table, end


def parse_markdown(md_text: str, styles: dict) -> list:
    """Markdown 텍스트 → reportlab Flowable 리스트."""
    flowables: list = []
    lines = md_text.split("\n")
    i = 0
    while i < len(lines):
        line = lines[i]
        stripped = line.rstrip()

        # 빈 줄
        if not stripped:
            i += 1
            continue

        # H1 '# '
        if stripped.startswith("# "):
            flowables.append(Paragraph(md_inline(stripped[2:]), styles["title"]))
            i += 1
            continue

        # 부제목 (인용 '> ')
        if stripped.startswith("> "):
            lines_q = []
            while i < len(lines) and lines[i].rstrip().startswith("> "):
                lines_q.append(lines[i].rstrip()[2:])
                i += 1
            body = "<br/>".join(md_inline(x) for x in lines_q)
            flowables.append(Paragraph(body, styles["quote"]))
            continue

        # 코드 블록 ```
        if stripped.startswith("```"):
            i += 1
            code_lines = []
            while i < len(lines) and not lines[i].rstrip().startswith("```"):
                code_lines.append(lines[i])
                i += 1
            i += 1  # 닫는 ``` 건너뛰기
            # Preformatted는 폰트 크기 고정, 마크업 없음
            code_block = Preformatted("\n".join(code_lines), styles["code"])
            # 배경·경계 상자로 감싸기
            t = Table([[code_block]], colWidths=[A4[0] - 40 * mm])
            t.setStyle(TableStyle([
                ("BACKGROUND", (0, 0), (-1, -1), colors.HexColor("#F3F5F8")),
                ("BOX", (0, 0), (-1, -1), 0.3, colors.HexColor("#C9D3DD")),
                ("LEFTPADDING", (0, 0), (-1, -1), 8),
                ("RIGHTPADDING", (0, 0), (-1, -1), 8),
                ("TOPPADDING", (0, 0), (-1, -1), 6),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 6),
            ]))
            flowables.append(t)
            flowables.append(Spacer(0, 6))
            continue

        # H2 '## '
        if stripped.startswith("## "):
            flowables.append(Paragraph(md_inline(stripped[3:]), styles["h1"]))
            i += 1
            continue

        # H3 '### '
        if stripped.startswith("### "):
            flowables.append(Paragraph(md_inline(stripped[4:]), styles["h2"]))
            i += 1
            continue

        # H4 '#### '
        if stripped.startswith("#### "):
            flowables.append(Paragraph(md_inline(stripped[5:]), styles["h3"]))
            i += 1
            continue

        # 표 (파이프로 시작)
        if stripped.startswith("|"):
            table, new_i = parse_table(lines, i)
            if table is not None:
                flowables.append(KeepTogether([table, Spacer(0, 6)]))
                i = new_i
                continue

        # 순서 없는 목록 '- '
        if stripped.startswith("- "):
            flowables.append(Paragraph(
                md_inline(stripped[2:]), styles["li"], bulletText="•"
            ))
            i += 1
            continue

        # 가로줄 '---'
        if stripped == "---":
            flowables.append(Spacer(0, 4))
            flowables.append(Table(
                [[""]], colWidths=[A4[0] - 40 * mm],
                style=TableStyle([("LINEABOVE", (0, 0), (-1, 0), 0.6, colors.HexColor("#C9D3DD"))]),
                rowHeights=[0.1],
            ))
            flowables.append(Spacer(0, 4))
            i += 1
            continue

        # 일반 문단
        flowables.append(Paragraph(md_inline(stripped), styles["body"]))
        i += 1

    return flowables


def on_page(canvas, doc):
    """머리말·꼬리말."""
    canvas.saveState()
    canvas.setFont("K", 8)
    canvas.setFillColor(colors.HexColor("#8A96A3"))
    # 머리말
    canvas.drawString(20 * mm, A4[1] - 12 * mm,
                      "Healthpiard LFM v4 — Phase 3 Cycle 6 설계서")
    canvas.drawRightString(A4[0] - 20 * mm, A4[1] - 12 * mm, "2026-12-09")
    canvas.setStrokeColor(colors.HexColor("#DDE3EA"))
    canvas.setLineWidth(0.4)
    canvas.line(20 * mm, A4[1] - 14 * mm, A4[0] - 20 * mm, A4[1] - 14 * mm)
    # 꼬리말 (페이지 번호)
    canvas.drawCentredString(A4[0] / 2, 12 * mm, f"- {doc.page} -")
    canvas.restoreState()


def main() -> None:
    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    md_text = SOURCE.read_text(encoding="utf-8")
    regular, bold, mono = register_fonts()
    styles = build_styles(regular, bold, mono)
    flowables = parse_markdown(md_text, styles)

    # 표지 추가
    cover = [
        Spacer(0, 60 * mm),
        Paragraph("Phase 3 Cycle 6<br/>보완 사이클 설계서", ParagraphStyle(
            name="cover", fontName=bold, fontSize=26, leading=34,
            alignment=1, textColor=colors.HexColor("#17324D"),
        )),
        Spacer(0, 20 * mm),
        Paragraph("Healthpiard LFM v4", ParagraphStyle(
            name="cs1", fontName=regular, fontSize=14, leading=20,
            alignment=1, textColor=colors.HexColor("#4D6475"),
        )),
        Spacer(0, 10 * mm),
        Paragraph("GoldenManifestReader · InferenceAdapter · Keras→TFLite Float32 변환",
                  ParagraphStyle(
            name="cs2", fontName=regular, fontSize=11, leading=16,
            alignment=1, textColor=colors.HexColor("#4D6475"),
        )),
        Spacer(0, 40 * mm),
        Paragraph("작성 · Claude 오케스트레이터", ParagraphStyle(
            name="cs3", fontName=regular, fontSize=10, leading=14,
            alignment=1, textColor=colors.HexColor("#8A96A3"),
        )),
        Paragraph("2026-12-09", ParagraphStyle(
            name="cs4", fontName=regular, fontSize=10, leading=14,
            alignment=1, textColor=colors.HexColor("#8A96A3"),
        )),
        PageBreak(),
    ]
    story = cover + flowables

    doc = BaseDocTemplate(
        str(OUTPUT), pagesize=A4,
        leftMargin=20 * mm, rightMargin=20 * mm,
        topMargin=20 * mm, bottomMargin=18 * mm,
        title="Phase 3 Cycle 6 보완 사이클 설계서",
        author="Claude Orchestrator",
    )
    frame = Frame(
        doc.leftMargin, doc.bottomMargin,
        doc.width, doc.height,
        leftPadding=0, rightPadding=0,
        topPadding=0, bottomPadding=0,
    )
    doc.addPageTemplates([PageTemplate(id="main", frames=[frame], onPage=on_page)])
    doc.build(story)
    print(f"PDF 생성 완료: {OUTPUT}")
    print(f"파일 크기: {OUTPUT.stat().st_size:,} bytes")


if __name__ == "__main__":
    main()
