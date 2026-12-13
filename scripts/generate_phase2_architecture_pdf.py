from __future__ import annotations

import re
from pathlib import Path

from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER, TA_JUSTIFY, TA_LEFT
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import mm
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import (
    BaseDocTemplate,
    Flowable,
    Frame,
    KeepTogether,
    PageBreak,
    PageTemplate,
    Paragraph,
    Spacer,
    Table,
    TableStyle,
)


ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / "docs" / "산출물" / "phase2" / "01_아키텍처_정의서.md"
OUTPUT = ROOT / "output" / "pdf" / "Healthpiard_LFM_v4_Phase2_아키텍처_정의서.pdf"


def register_fonts() -> tuple[str, str]:
    regular_candidates = [
        Path(r"C:\Windows\Fonts\malgun.ttf"),
        Path(r"C:\Windows\Fonts\gulim.ttc"),
    ]
    bold_candidates = [
        Path(r"C:\Windows\Fonts\malgunbd.ttf"),
        Path(r"C:\Windows\Fonts\gulim.ttc"),
    ]
    regular = next(p for p in regular_candidates if p.exists())
    bold = next(p for p in bold_candidates if p.exists())
    pdfmetrics.registerFont(TTFont("Korean", str(regular)))
    pdfmetrics.registerFont(TTFont("Korean-Bold", str(bold)))
    return "Korean", "Korean-Bold"


class ArchitectureDiagram(Flowable):
    def __init__(self, width: float, regular: str, bold: str):
        super().__init__()
        self.width = width
        self.height = 154 * mm
        self.regular = regular
        self.bold = bold

    def _box(self, canvas, x, y, w, h, title, fill, subtitle=""):
        canvas.setFillColor(fill)
        canvas.setStrokeColor(colors.HexColor("#2F4B63"))
        canvas.roundRect(x, y, w, h, 3 * mm, fill=1, stroke=1)
        canvas.setFillColor(colors.HexColor("#17324D"))
        canvas.setFont(self.bold, 8.2)
        canvas.drawCentredString(x + w / 2, y + h / 2 + 2, title)
        if subtitle:
            canvas.setFont(self.regular, 6.3)
            canvas.setFillColor(colors.HexColor("#4D6475"))
            canvas.drawCentredString(x + w / 2, y + h / 2 - 8, subtitle)

    def _arrow(self, canvas, x1, y1, x2, y2, label=""):
        canvas.setStrokeColor(colors.HexColor("#668299"))
        canvas.setFillColor(colors.HexColor("#668299"))
        canvas.setLineWidth(0.8)
        canvas.line(x1, y1, x2, y2)
        angle = __import__("math").atan2(y2 - y1, x2 - x1)
        size = 4
        import math

        pts = [
            (x2, y2),
            (x2 - size * math.cos(angle - 0.5), y2 - size * math.sin(angle - 0.5)),
            (x2 - size * math.cos(angle + 0.5), y2 - size * math.sin(angle + 0.5)),
        ]
        path = canvas.beginPath()
        path.moveTo(*pts[0])
        path.lineTo(*pts[1])
        path.lineTo(*pts[2])
        path.close()
        canvas.drawPath(path, fill=1, stroke=0)
        if label:
            canvas.setFont(self.regular, 5.8)
            canvas.setFillColor(colors.HexColor("#465D70"))
            canvas.drawCentredString((x1 + x2) / 2, (y1 + y2) / 2 + 3, label)

    def draw(self):
        c = self.canv
        w = self.width
        c.setFillColor(colors.HexColor("#F5F8FA"))
        c.roundRect(0, 0, w, self.height, 4 * mm, fill=1, stroke=0)
        c.setFont(self.bold, 10)
        c.setFillColor(colors.HexColor("#17324D"))
        c.drawString(5 * mm, self.height - 9 * mm, "그림 1. Healthpiard LFM 논리 시스템 구성")

        bw, bh = 35 * mm, 14 * mm
        x0, x1, x2, x3 = 5 * mm, 47 * mm, 91 * mm, 135 * mm
        y_top = self.height - 34 * mm
        y_mid = self.height - 68 * mm
        y_low = self.height - 101 * mm
        y_store = 11 * mm

        self._box(c, x0, y_top, bw, bh, "feeder", colors.HexColor("#E7F1FF"), "현장 단말")
        self._box(c, x0, y_mid, bw, bh, "admin-web", colors.HexColor("#E7F1FF"), "운영자 UI")
        self._box(c, x1, y_top, bw, bh, "ingest-api", colors.HexColor("#E8F7F1"), "외부 접수")
        self._box(c, x1, y_mid, bw, bh, "admin-api", colors.HexColor("#E8F7F1"), "관리 명령/조회")
        self._box(c, x2, y_top, bw, bh, "ingest-service", colors.HexColor("#FFF4D9"), "공통 수집 규칙")
        self._box(c, x2, y_mid, bw, bh, "scheduler", colors.HexColor("#FFF4D9"), "5단계 조정")
        self._box(c, x3, y_top, bw, bh, "processing-worker", colors.HexColor("#F5EAFE"), "품질/격리 후보")
        self._box(c, x3, y_mid, bw, bh, "snapshot-service", colors.HexColor("#F5EAFE"), "불변 데이터셋")

        worker_w = 35 * mm
        self._box(c, 25 * mm, y_low, worker_w, bh, "trainer", colors.HexColor("#FCEBE7"), "학습/정화 반복")
        self._box(c, 72 * mm, y_low, worker_w, bh, "evaluation-engine", colors.HexColor("#FCEBE7"), "Golden/PTQ/Bleed")
        self._box(c, 119 * mm, y_low, worker_w, bh, "release-builder", colors.HexColor("#FCEBE7"), "후보/활성화/롤백")

        store_w, store_h = 29 * mm, 13 * mm
        stores = [
            (3, "relational-db"),
            (34, "object-storage"),
            (65, "isolation-repo"),
            (96, "config/approval"),
            (127, "run/audit/field"),
        ]
        for sx, label in stores:
            self._box(c, sx * mm, y_store, store_w, store_h, label, colors.HexColor("#E9EEF2"))

        self._arrow(c, x0 + bw, y_top + bh / 2, x1, y_top + bh / 2, "TLS")
        self._arrow(c, x0 + bw, y_mid + bh / 2, x1, y_mid + bh / 2, "TLS")
        self._arrow(c, x1 + bw, y_top + bh / 2, x2, y_top + bh / 2)
        self._arrow(c, x1 + bw, y_mid + bh / 2, x2, y_mid + bh / 2)
        self._arrow(c, x2 + bw, y_top + bh / 2, x3, y_top + bh / 2)
        self._arrow(c, x2 + bw, y_mid + bh / 2, x3, y_mid + bh / 2)
        self._arrow(c, x2 + bw / 2, y_mid, 42 * mm, y_low + bh)
        self._arrow(c, x2 + bw / 2, y_mid, 89 * mm, y_low + bh)
        self._arrow(c, x2 + bw / 2, y_mid, 136 * mm, y_low + bh)
        self._arrow(c, 42 * mm, y_low, 42 * mm, y_store + store_h)
        self._arrow(c, 89 * mm, y_low, 89 * mm, y_store + store_h)
        self._arrow(c, 136 * mm, y_low, 141 * mm, y_store + store_h)

        c.setFont(self.regular, 6.5)
        c.setFillColor(colors.HexColor("#587083"))
        c.drawRightString(w - 5 * mm, 4 * mm, "논리 경계 - 물리 배포 단위와 제품 선택은 Phase 3에서 확정")


def clean_inline(text: str) -> str:
    text = re.sub(r"\[([^\]]+)\]\(([^)]+)\)", r'<link href="\2">\1</link>', text)
    text = re.sub(r"`([^`]+)`", r'<font name="Korean-Bold">\1</font>', text)
    text = re.sub(r"\*\*([^*]+)\*\*", r"<b>\1</b>", text)
    return text


def make_table(rows: list[list[str]], styles, width: float):
    cols = max(len(r) for r in rows)
    normalized = [r + [""] * (cols - len(r)) for r in rows]
    lengths = [max(6, min(35, max(len(r[i]) for r in normalized))) for i in range(cols)]
    total = sum(lengths)
    col_widths = [width * n / total for n in lengths]
    data = []
    for ridx, row in enumerate(normalized):
        style = styles["table_head"] if ridx == 0 else styles["table_cell"]
        data.append([Paragraph(clean_inline(cell), style) for cell in row])
    table = Table(data, colWidths=col_widths, repeatRows=1, hAlign="LEFT")
    table.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#17324D")),
                ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
                ("FONTNAME", (0, 0), (-1, 0), "Korean-Bold"),
                ("BACKGROUND", (0, 1), (-1, -1), colors.white),
                ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#F4F7F9")]),
                ("GRID", (0, 0), (-1, -1), 0.35, colors.HexColor("#B7C5CF")),
                ("VALIGN", (0, 0), (-1, -1), "TOP"),
                ("LEFTPADDING", (0, 0), (-1, -1), 4),
                ("RIGHTPADDING", (0, 0), (-1, -1), 4),
                ("TOPPADDING", (0, 0), (-1, -1), 4),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
            ]
        )
    )
    return table


def parse_markdown(text: str, styles, width: float):
    story = []
    lines = text.splitlines()
    i = 0
    first_title = True
    while i < len(lines):
        line = lines[i].rstrip()
        if line.startswith("```mermaid"):
            while i < len(lines) and not (i > 0 and lines[i].strip() == "```"):
                i += 1
            story.extend([Spacer(1, 3 * mm), ArchitectureDiagram(width, "Korean", "Korean-Bold"), Spacer(1, 5 * mm)])
        elif line.startswith("```"):
            code = []
            i += 1
            while i < len(lines) and not lines[i].startswith("```"):
                code.append(lines[i])
                i += 1
            story.append(Paragraph("<br/>".join(clean_inline(x) for x in code), styles["code"]))
        elif line.startswith("# "):
            if first_title:
                story.extend([Spacer(1, 15 * mm), Paragraph(clean_inline(line[2:]), styles["title"]), Spacer(1, 7 * mm)])
                first_title = False
            else:
                story.extend([PageBreak(), Paragraph(clean_inline(line[2:]), styles["h1"])])
        elif line.startswith("## "):
            story.extend([Spacer(1, 3 * mm), Paragraph(clean_inline(line[3:]), styles["h1"]), Spacer(1, 1 * mm)])
        elif line.startswith("### "):
            story.extend([Spacer(1, 2 * mm), Paragraph(clean_inline(line[4:]), styles["h2"])])
        elif line.startswith("| "):
            block = []
            while i < len(lines) and lines[i].startswith("|"):
                block.append([c.strip() for c in lines[i].strip().strip("|").split("|")])
                i += 1
            i -= 1
            if len(block) > 1 and all(re.fullmatch(r":?-{2,}:?", c) for c in block[1]):
                block.pop(1)
            story.extend([make_table(block, styles, width), Spacer(1, 3 * mm)])
        elif re.match(r"^\d+\. ", line):
            story.append(Paragraph(clean_inline(line), styles["bullet"]))
        elif line.startswith("- "):
            story.append(Paragraph("• " + clean_inline(line[2:]), styles["bullet"]))
        elif line.strip():
            story.append(Paragraph(clean_inline(line), styles["body"]))
        i += 1
    return story


def build_pdf():
    regular, bold = register_fonts()
    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    page_w, page_h = A4
    left = right = 17 * mm
    top, bottom = 18 * mm, 16 * mm
    frame = Frame(left, bottom, page_w - left - right, page_h - top - bottom, id="normal")

    def decorate(canvas, doc):
        canvas.saveState()
        canvas.setStrokeColor(colors.HexColor("#C8D3DB"))
        canvas.line(left, page_h - 12 * mm, page_w - right, page_h - 12 * mm)
        canvas.setFont(regular, 7.5)
        canvas.setFillColor(colors.HexColor("#526A7B"))
        canvas.drawString(left, page_h - 9 * mm, "Healthpiard LFM v4 | Phase 2 아키텍처 정의서")
        canvas.drawRightString(page_w - right, 9 * mm, f"{doc.page}")
        canvas.restoreState()

    doc = BaseDocTemplate(
        str(OUTPUT),
        pagesize=A4,
        leftMargin=left,
        rightMargin=right,
        topMargin=top,
        bottomMargin=bottom,
        title="Healthpiard LFM v4 Phase 2 아키텍처 정의서",
        author="Codex",
        subject="시스템 구성도 포함 Phase 2 아키텍처 정의서",
    )
    doc.addPageTemplates([PageTemplate(id="main", frames=[frame], onPage=decorate)])

    base = getSampleStyleSheet()
    styles = {
        "title": ParagraphStyle("TitleKR", parent=base["Title"], fontName=bold, fontSize=23, leading=31, textColor=colors.HexColor("#17324D"), alignment=TA_CENTER, spaceAfter=8),
        "h1": ParagraphStyle("H1KR", parent=base["Heading1"], fontName=bold, fontSize=15, leading=20, textColor=colors.HexColor("#17324D"), spaceBefore=8, spaceAfter=6, keepWithNext=True),
        "h2": ParagraphStyle("H2KR", parent=base["Heading2"], fontName=bold, fontSize=11.5, leading=16, textColor=colors.HexColor("#285B7A"), spaceBefore=6, spaceAfter=4, keepWithNext=True),
        "body": ParagraphStyle("BodyKR", parent=base["BodyText"], fontName=regular, fontSize=9, leading=14, textColor=colors.HexColor("#263744"), alignment=TA_JUSTIFY, spaceAfter=4),
        "bullet": ParagraphStyle("BulletKR", parent=base["BodyText"], fontName=regular, fontSize=8.8, leading=13.5, leftIndent=5 * mm, firstLineIndent=-3 * mm, spaceAfter=2),
        "code": ParagraphStyle("CodeKR", parent=base["Code"], fontName=regular, fontSize=8, leading=12, backColor=colors.HexColor("#EEF3F6"), borderPadding=6, spaceAfter=6),
        "table_head": ParagraphStyle("TableHeadKR", fontName=bold, fontSize=6.5, leading=9, textColor=colors.white, alignment=TA_CENTER),
        "table_cell": ParagraphStyle("TableCellKR", fontName=regular, fontSize=6.4, leading=9, textColor=colors.HexColor("#263744"), alignment=TA_LEFT),
    }

    text = SOURCE.read_text(encoding="utf-8-sig")
    story = parse_markdown(text, styles, page_w - left - right)
    doc.build(story)
    return OUTPUT


if __name__ == "__main__":
    print(build_pdf())
