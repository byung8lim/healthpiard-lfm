from pathlib import Path

import pdfplumber
import pypdfium2 as pdfium
from PIL import Image, ImageDraw


root = Path(__file__).resolve().parents[1]
pdf_path = root / "output" / "pdf" / "Healthpiard_LFM_v4_Phase2_아키텍처_정의서.pdf"
render_dir = root / "tmp" / "pdfs" / "phase2_architecture"
render_dir.mkdir(parents=True, exist_ok=True)

pdf = pdfium.PdfDocument(str(pdf_path))
pages = []
for idx in range(len(pdf)):
    image = pdf[idx].render(scale=1.35).to_pil().convert("RGB")
    path = render_dir / f"page-{idx + 1:02d}.png"
    image.save(path)
    thumb = image.copy()
    thumb.thumbnail((520, 735))
    pages.append(thumb)

for start in range(0, len(pages), 4):
    batch = pages[start : start + 4]
    sheet = Image.new("RGB", (1100, 1540), "#d9e1e7")
    draw = ImageDraw.Draw(sheet)
    for j, image in enumerate(batch):
        x = 20 + (j % 2) * 540
        y = 35 + (j // 2) * 750
        sheet.paste(image, (x, y))
        draw.text((x, 12 + (j // 2) * 750), f"Page {start + j + 1}", fill="#17324d")
    sheet.save(render_dir / f"contact-{start + 1:02d}.png")

with pdfplumber.open(pdf_path) as check:
    text = "\n".join(page.extract_text() or "" for page in check.pages)
    required = ["아키텍처 정의서", "시스템 구성", "evaluation-engine", "요구사항 추적 매트릭스", "P8"]
    missing = [term for term in required if term not in text]
    print(f"pages={len(check.pages)} chars={len(text)} missing={missing}")
    print(f"render_dir={render_dir}")

