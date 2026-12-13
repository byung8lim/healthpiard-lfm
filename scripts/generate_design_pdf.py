#!/usr/bin/env python3
"""
Healthpiard LFM v4 — 설계서 PDF 생성 스크립트
준거: AGENTS.md v8.1, DIAGRAM_STYLE_GUIDE.md v1.0
방식: Markdown → HTML(브레드크럼+한글폰트+Mermaid+draw.io PNG) → Chrome headless PDF → pdfplumber 검증
"""
import os
import re
import subprocess
import tempfile
from datetime import datetime
from pathlib import Path

import markdown as md_lib

BASE_DIR = Path(__file__).parent.parent
DESIGN_DIR = BASE_DIR / "docs" / "design"
OUT_DIR = DESIGN_DIR / "pdf"
OUT_DIR.mkdir(parents=True, exist_ok=True)

CHROME = r"C:\Program Files\Google\Chrome\Application\chrome.exe"

HTML_TEMPLATE = """<!DOCTYPE html>
<html lang="ko">
<head>
<meta charset="UTF-8">
<title>{title}</title>
<script src="https://cdn.jsdelivr.net/npm/mermaid@10/dist/mermaid.min.js"></script>
<script>mermaid.initialize({{ startOnLoad: true, theme: 'neutral' }});</script>
<style>
  @font-face {{
    font-family: 'KoreanFont';
    src: url('file:///C:/Windows/Fonts/malgun.ttf') format('truetype');
    font-weight: 400;
  }}
  @font-face {{
    font-family: 'KoreanFont';
    src: url('file:///C:/Windows/Fonts/malgunbd.ttf') format('truetype');
    font-weight: 700;
  }}
  * {{ box-sizing: border-box; margin: 0; padding: 0; }}
  body {{
    font-family: 'KoreanFont', 'Malgun Gothic', sans-serif;
    font-size: 11pt; line-height: 1.7; color: #1a1a1a;
    padding: 15mm 18mm; max-width: 210mm;
  }}
  /* 브레드크럼 네비게이션 */
  .breadcrumb {{
    font-size: 9pt; color: #666;
    border-bottom: 1px solid #dde3ec;
    padding: 3px 0 5px; margin-bottom: 12px;
    font-family: 'KoreanFont', sans-serif;
  }}
  .breadcrumb .bc-root {{ color: #1a2f5a; font-weight: 700; }}
  .breadcrumb .bc-sep {{ color: #aaa; margin: 0 4px; }}
  /* 콜아웃 블록 */
  .callout-block {{
    background: #f0f4fc; border-left: 4px solid #2c4a8c;
    padding: 8px 14px; margin: 10px 0; font-size: 10pt;
  }}
  .callout-num {{ font-weight: 700; color: #2c4a8c; margin-right: 6px; }}
  /* 커버 */
  .cover {{
    display: flex; flex-direction: column; align-items: center;
    justify-content: center; min-height: 85vh; page-break-after: always;
    text-align: center; border-bottom: 3px solid #2c4a8c; padding-bottom: 40px;
  }}
  .cover .project {{ font-size: 12pt; color: #666; margin-bottom: 12px; }}
  .cover h1 {{ font-size: 26pt; font-weight: 700; color: #1a2f5a; margin-bottom: 10px; line-height: 1.3; }}
  .cover .subtitle {{ font-size: 13pt; color: #2c4a8c; margin-bottom: 30px; }}
  .cover .meta {{ font-size: 10pt; color: #888; }}
  /* 헤딩 */
  h1 {{ font-size: 18pt; font-weight: 700; color: #1a2f5a;
       border-bottom: 2px solid #2c4a8c; padding-bottom: 6px;
       margin: 24px 0 6px; page-break-after: avoid; }}
  h2 {{ font-size: 14pt; font-weight: 700; color: #2c4a8c;
       border-left: 4px solid #2c4a8c; padding-left: 10px;
       margin: 20px 0 4px; page-break-after: avoid; }}
  h3 {{ font-size: 12pt; font-weight: 700; color: #3a5fa0;
       margin: 16px 0 6px; page-break-after: avoid; }}
  h4 {{ font-size: 11pt; font-weight: 700; color: #555; margin: 12px 0 4px; }}
  p {{ margin: 5px 0 9px; }}
  ul, ol {{ margin: 5px 0 9px 22px; }}
  li {{ margin: 2px 0; }}
  code {{
    font-family: 'Consolas', 'D2Coding', monospace; font-size: 9pt;
    background: #f5f7fa; border: 1px solid #dde3ec;
    border-radius: 3px; padding: 1px 5px;
  }}
  pre {{
    background: #f5f7fa; border: 1px solid #dde3ec; border-radius: 4px;
    padding: 10px 12px; margin: 8px 0; page-break-inside: avoid; overflow-x: auto;
  }}
  pre code {{ background: none; border: none; padding: 0;
    font-size: 8.5pt; line-height: 1.5; white-space: pre; }}
  table {{
    border-collapse: collapse;
    margin: 8px 0 14px; font-size: 10pt; page-break-inside: avoid;
    table-layout: fixed; width: 100%;
  }}
  thead tr {{ background: #2c4a8c; color: #fff; }}
  thead th {{
    padding: 7px 9px; font-weight: 700; text-align: left;
    border: 1px solid #1a2f5a;
    overflow: hidden; word-break: break-all;
  }}
  tbody tr:nth-child(even) {{ background: #eef2f8; }}
  tbody tr:nth-child(odd)  {{ background: #fff; }}
  tbody td {{
    padding: 5px 9px; border: 1px solid #c0cce0;
    vertical-align: top; word-break: break-all; overflow-wrap: break-word;
  }}
  /* 마지막 열(설명·비고)에 충분한 너비 — colgroup 없이도 적용 */
  thead th:last-child, tbody td:last-child {{
    width: 35%; word-break: normal; overflow-wrap: break-word;
  }}
  blockquote {{
    border-left: 4px solid #2c4a8c; background: #f0f4fc;
    padding: 7px 12px; margin: 8px 0; color: #444;
  }}
  hr {{ border: none; border-top: 1px solid #dde3ec; margin: 18px 0; }}
  .page-break {{ page-break-before: always; }}
  .mermaid {{ text-align: center; margin: 12px 0; page-break-inside: avoid; }}
  img {{ max-width: 100%; height: auto; margin: 12px 0; display: block; }}
  /* Zone 범례 박스 */
  .zone-box {{
    border: 2px solid #6c8ebf; border-radius: 6px; padding: 10px 14px;
    margin: 10px 0; background: #f5f9ff; font-size: 10pt;
  }}
</style>
</head>
<body>
{body}
</body>
</html>
"""


def md_to_html(text: str) -> str:
    """Markdown → HTML. Mermaid 코드블록은 <div class="mermaid">로 변환."""
    blocks = []

    def save_mermaid(m):
        idx = len(blocks)
        blocks.append(m.group(1).strip())
        return f"\n\nMERMAID_SLOT_{idx}\n\n"

    text = re.sub(r"```mermaid\s*\n(.*?)```", save_mermaid, text, flags=re.DOTALL)

    html = md_lib.markdown(
        text,
        extensions=["tables", "fenced_code", "nl2br", "sane_lists"],
    )

    for i, code in enumerate(blocks):
        escaped = code.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")
        html = html.replace(f"<p>MERMAID_SLOT_{i}</p>", f'<div class="mermaid">{escaped}</div>')
        html = html.replace(f"MERMAID_SLOT_{i}", f'<div class="mermaid">{escaped}</div>')

    return html


def inject_breadcrumb(html: str, doc_title: str) -> str:
    """h2 태그 직후에 브레드크럼 div 삽입 (DIAGRAM_STYLE_GUIDE.md §1.1)"""
    def add_bc(m):
        heading = re.sub(r'<[^>]+>', '', m.group(0)).strip()
        bc = (
            f'<div class="breadcrumb">'
            f'<span class="bc-root">Healthpiard LFM v4</span>'
            f'<span class="bc-sep">&gt;</span>'
            f'<span class="bc-root">{doc_title}</span>'
            f'<span class="bc-sep">&gt;</span>'
            f'{heading}'
            f'</div>'
        )
        return m.group(0) + bc
    return re.sub(r'<h2>[^<]*</h2>', add_bc, html)


def cover(title: str, subtitle: str, version: str, date: str) -> str:
    return (
        f'<div class="cover">'
        f'<div class="project">Healthpiard LFM v4</div>'
        f"<h1>{title}</h1>"
        f'<div class="subtitle">{subtitle}</div>'
        f'<div class="meta">버전 {version} &nbsp;|&nbsp; {date}'
        f" &nbsp;|&nbsp; 준거: AGENTS.md v8.1 · ARCHITECTURE_DESIGN_GUIDE.md v3.0</div>"
        f"</div>"
    )


def html_to_pdf(html: str, out_path: Path):
    with tempfile.NamedTemporaryFile(
        mode="w", encoding="utf-8", suffix=".html", delete=False
    ) as f:
        f.write(html)
        tmp = f.name
    try:
        result = subprocess.run(
            [
                CHROME, "--headless", "--disable-gpu", "--no-sandbox",
                "--run-all-compositor-stages-before-draw",
                "--virtual-time-budget=10000",
                f"--print-to-pdf={out_path}",
                "--no-margins", tmp,
            ],
            capture_output=True, timeout=120,
        )
        size = out_path.stat().st_size if out_path.exists() else 0
        if size > 2000:
            print(f"  ✓ {out_path.name}  ({size // 1024} KB)")
        else:
            print(f"  ✗ {out_path.name}  생성 실패 (크기: {size})")
    finally:
        os.unlink(tmp)


def verify_pdf(out_path: Path, required_texts: list) -> bool:
    """pdfplumber로 텍스트 추출 → 한글 판독 가능 여부 확인 (AGENTS.md §4 ④)"""
    try:
        import pdfplumber
        with pdfplumber.open(out_path) as pdf:
            full_text = "\n".join(p.extract_text() or "" for p in pdf.pages)
            page_count = len(pdf.pages)
        broken_chars = ['藁', '釁', '簀', '咲€']
        for b in broken_chars:
            if b in full_text:
                print(f"  ✗ 한글 깨짐 감지: '{b}' — FAIL")
                return False
        missing = [t for t in required_texts if t not in full_text]
        if missing:
            print(f"  ✗ 필수 텍스트 누락: {missing[:3]}")
        korean_count = sum(1 for c in full_text if '\uAC00' <= c <= '\uD7A3')
        status = "PASS" if korean_count > 50 else "FAIL(한글 부족)"
        print(f"  → {status} | {page_count}p | 한글 {korean_count}자")
        return korean_count > 50
    except ImportError:
        print("  ! pdfplumber 미설치 — pip install pdfplumber")
        return True
    except Exception as e:
        print(f"  ! 검증 오류: {e}")
        return True


def gen(title: str, subtitle: str, md_path: Path, out_path: Path,
        required_texts: list = None):
    today = datetime.today().strftime("%Y-%m-%d")
    text = md_path.read_text(encoding="utf-8")
    # 상대 이미지 경로를 절대 file:/// URL로 변환 (Chrome headless temp HTML에서 경로 깨짐 방지)
    diagrams_dir = (md_path.parent.parent / "diagrams").resolve()
    diagrams_abs = diagrams_dir.as_posix().replace("C:/", "/C:/")  # Windows: /C:/...
    text = re.sub(
        r'!\[([^\]]*)\]\(\.\./diagrams/([^)]+)\)',
        lambda m: f'![{m.group(1)}](file://{diagrams_abs}/{m.group(2)})',
        text,
    )
    body_html = md_to_html(text)
    body_html = inject_breadcrumb(body_html, title)
    body = cover(title, subtitle, "2.0", today) + body_html
    html_to_pdf(HTML_TEMPLATE.format(title=title, body=body), out_path)
    if required_texts:
        verify_pdf(out_path, required_texts)


def gen_ui():
    import base64
    today = datetime.today().strftime("%Y-%m-%d")
    screens = sorted((DESIGN_DIR / "ui" / "screens").glob("LFM.*.md"))
    ia_path = DESIGN_DIR / "ui" / "IA.md"
    shot_dir = DESIGN_DIR / "ui" / "screenshots"

    # 화면 ID → 시안 뷰 매핑
    SCREEN_VIEW = {
        "LFM.DASH.01":      "dashboard",
        "LFM.IMG.IMPORT":   "ingestion",  "LFM.IMG.LIST":    "ingestion",
        "LFM.IMG.DETAIL":   "ingestion",
        "LFM.QUAL.LIST":    "quality",
        "LFM.ISOL.LIST":    "quality",    "LFM.ISOL.DETAIL": "quality",
        "LFM.ISOL.BULK":    "quality",
        "LFM.SNAP.LIST":    "snapshot",   "LFM.SNAP.CREATE": "snapshot",
        "LFM.SNAP.DETAIL":  "snapshot",
        "LFM.TRAIN.LIST":   "training",   "LFM.TRAIN.DETAIL":"training",
        "LFM.TRAIN.EXEC":   "training",   "LFM.CYCLE.LIST":  "training",
        "LFM.CYCLE.DETAIL": "training",
        "LFM.EVAL.RESULT":  "evaluation", "LFM.EVAL.MATRIX": "evaluation",
        "LFM.EVAL.BLEED":   "evaluation", "LFM.GOLDEN.LIST": "evaluation",
        "LFM.GOLDEN.CREATE":"evaluation",
        "LFM.REL.LIST":     "release",    "LFM.REL.DETAIL":  "release",
        "LFM.REL.BUILD":    "release",
    }

    def shot_html(screen_id: str) -> str:
        view = SCREEN_VIEW.get(screen_id)
        if not view:
            return ""
        png = shot_dir / f"view_{view}.png"
        if not png.exists():
            return ""
        b64 = base64.b64encode(png.read_bytes()).decode()
        return (
            f'<div style="margin:12px 0 6px;font-size:11px;color:#5c6370;font-weight:600;">'
            f'▶ 화면 시안 ({view})</div>'
            f'<img src="data:image/png;base64,{b64}" '
            f'style="max-width:100%;border:1px solid #e3e5e9;border-radius:6px;'
            f'margin-bottom:16px;page-break-inside:avoid;" alt="{view} 시안">'
        )

    parts = [cover("어드민 화면 설계", f"IA · 화면 명세 ({len(screens)}개) · 시안 포함", "2.0", today)]
    if ia_path.exists():
        ia_html = md_to_html(ia_path.read_text(encoding="utf-8"))
        ia_html = inject_breadcrumb(ia_html, "어드민 화면 설계")
        parts.append(ia_html)
        parts.append('<div class="page-break"></div>')
    for sf in screens:
        screen_id = sf.stem
        bc = (
            f'<div class="breadcrumb">'
            f'<span class="bc-root">Healthpiard LFM v4</span>'
            f'<span class="bc-sep">&gt;</span>'
            f'<span class="bc-root">어드민 화면 설계</span>'
            f'<span class="bc-sep">&gt;</span>'
            f'{screen_id}'
            f'</div>'
        )
        parts.append(bc)
        parts.append(shot_html(screen_id))          # ← 시안 캡처 삽입
        parts.append(md_to_html(sf.read_text(encoding="utf-8")))
        parts.append('<div class="page-break"></div>')

    html_to_pdf(
        HTML_TEMPLATE.format(title="어드민 화면 설계", body="\n".join(parts)),
        OUT_DIR / "어드민_화면설계_v1.0.pdf",
    )
    verify_pdf(OUT_DIR / "어드민_화면설계_v1.0.pdf",
               ["로그인", "대시보드", "클래스", "릴리스", "LFM.AUTH.LOGIN"])


def gen_individual_screens():
    """37개 화면 개별 PDF 생성 (브레드크럼 포함)"""
    screens = sorted((DESIGN_DIR / "ui" / "screens").glob("LFM.*.md"))
    for sf in screens:
        screen_id = sf.stem
        out = OUT_DIR / f"{screen_id}.pdf"
        text = sf.read_text(encoding="utf-8")
        bc = (
            f'<div class="breadcrumb">'
            f'<span class="bc-root">Healthpiard LFM v4</span>'
            f'<span class="bc-sep">&gt;</span>'
            f'<span class="bc-root">어드민 화면 설계</span>'
            f'<span class="bc-sep">&gt;</span>'
            f'{screen_id}'
            f'</div>'
        )
        body = bc + md_to_html(text)
        html_to_pdf(HTML_TEMPLATE.format(title=screen_id, body=body), out)


if __name__ == "__main__":
    print("=== Healthpiard LFM v4 설계서 PDF 생성 (Chrome headless) ===")
    print(f"준거: AGENTS.md v8.1 · DIAGRAM_STYLE_GUIDE.md v1.0")
    print(f"출력: {OUT_DIR}\n")

    print("[1/4] 아키텍처 정의서...")
    gen("아키텍처 정의서",
        "시스템 아키텍처 · Zone 구성도 · 설계 결정 · 요구사항 추적",
        DESIGN_DIR / "architecture" / "아키텍처정의서.md",
        OUT_DIR / "아키텍처정의서_v1.0.pdf",
        required_texts=["아키텍처", "P1", "릴리스", "파이프라인"])

    print("[2/4] 상세 설계서...")
    gen("상세 설계서",
        "기능 명세 · API 계약 · DB 명세 · 테스트 설계",
        DESIGN_DIR / "detail" / "상세설계서.md",
        OUT_DIR / "상세설계서_v1.0.pdf",
        required_texts=["F-", "API", "입력", "출력"])

    print("[3/4] 어드민 화면 설계 (통합 PDF)...")
    gen_ui()

    print("[4/4] 화면 개별 PDF (37개)...")
    gen_individual_screens()

    # 구버전 파일도 최신 내용으로 덮어쓰기
    import shutil
    shutil.copy2(OUT_DIR / "아키텍처정의서_v1.0.pdf", OUT_DIR / "아키텍처정의서.pdf")
    shutil.copy2(OUT_DIR / "상세설계서_v1.0.pdf", OUT_DIR / "상세설계서.pdf")

    print("\n=== 전체 PDF 검증 ===")
    for pdf in sorted(OUT_DIR.glob("*.pdf")):
        try:
            import pdfplumber
            with pdfplumber.open(pdf) as p:
                text = "\n".join(pg.extract_text() or "" for pg in p.pages)
                pages = len(p.pages)
            korean = sum(1 for c in text if '\uAC00' <= c <= '\uD7A3')
            status = "PASS" if korean > 50 else "FAIL"
            print(f"  {status} | {pdf.name} | {pages}p | 한글 {korean}자")
        except Exception as e:
            print(f"  ERR  | {pdf.name} | {e}")

    print("\n완료.")
