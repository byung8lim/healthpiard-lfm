#!/usr/bin/env python3
"""
어드민 화면시안 HTML → 각 뷰 PNG 캡처
출력: docs/design/ui/screenshots/view_<name>.png
"""
import subprocess, time, os
from pathlib import Path

BASE   = Path(__file__).parent.parent
HTML   = BASE / "docs" / "design" / "ui" / "어드민_화면시안_템플릿.html"
OUT    = BASE / "docs" / "design" / "ui" / "screenshots"
CHROME = r"C:\Program Files\Google\Chrome\Application\chrome.exe"
OUT.mkdir(parents=True, exist_ok=True)

VIEWS = ["dashboard", "ingestion", "quality", "snapshot",
         "training", "evaluation", "release"]

def capture(view: str):
    out_png = OUT / f"view_{view}.png"
    url = f"file:///{HTML.as_posix().lstrip('/')}#{view}"
    result = subprocess.run([
        CHROME, "--headless", "--disable-gpu", "--no-sandbox",
        "--hide-scrollbars",
        "--window-size=1280,900",
        "--virtual-time-budget=3000",
        f"--screenshot={out_png}",
        url,
    ], capture_output=True, timeout=30)
    size = out_png.stat().st_size if out_png.exists() else 0
    print(f"  {'OK' if size > 5000 else 'FAIL'} view_{view}.png  ({size//1024} KB)")
    return out_png if size > 5000 else None

if __name__ == "__main__":
    print("=== 화면시안 PNG 캡처 ===")
    for v in VIEWS:
        capture(v)
    print("완료:", OUT)
