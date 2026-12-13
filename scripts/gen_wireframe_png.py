#!/usr/bin/env python3
"""대시보드 와이어프레임 PNG — Pillow + Malgun Gothic"""
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

FONT = "C:/Windows/Fonts/malgun.ttf"
OUT  = Path(__file__).parent.parent / "docs/design/diagrams/wf_dashboard.png"

W, H = 2400, 1600

def fnt(size, bold=False):
    path = "C:/Windows/Fonts/malgunbd.ttf" if bold else FONT
    try:
        return ImageFont.truetype(path, size)
    except:
        return ImageFont.truetype(FONT, size)

img = Image.new("RGB", (W, H), "#F1F3F6")
d   = ImageDraw.Draw(img)

# ── 헬퍼 ──────────────────────────────────────────────────────────────────────
def rect(x, y, w, h, fill="#FFF", outline="#D1D5DB", radius=0):
    if radius:
        d.rounded_rectangle([x,y,x+w,y+h], radius=radius, fill=fill, outline=outline, width=1)
    else:
        d.rectangle([x,y,x+w,y+h], fill=fill, outline=outline, width=1)

def text(x, y, s, size=18, bold=False, color="#111827",
         align="left", max_w=None):
    f = fnt(size, bold)
    if max_w:
        # 한 줄씩 줄바꿈 처리
        words = list(s)       # 한글은 글자 단위
        lines, line = [], ""
        for ch in s:
            if ch == "\n":
                lines.append(line); line = ""
                continue
            test = line + ch
            if d.textlength(test, font=f) > max_w:
                if line: lines.append(line)
                line = ch
            else:
                line = test
        if line: lines.append(line)
        lh = size + 6
        for i, ln in enumerate(lines):
            lx = x
            if align == "center":
                lx = x + (max_w - d.textlength(ln, font=f)) // 2
            elif align == "right":
                lx = x + max_w - d.textlength(ln, font=f)
            d.text((lx, y + i*lh), ln, font=f, fill=color)
        return len(lines) * lh
    else:
        if align == "center" and max_w:
            x = x + (max_w - d.textlength(s, font=f)) // 2
        d.text((x, y), s, font=f, fill=color)
        return size + 6

def label_in_box(bx, by, bw, bh, s, size=18, bold=False, color="#111827",
                 align="center", valign="middle"):
    f = fnt(size, bold)
    tw = d.textlength(s, font=f)
    th = size
    if align == "center":
        tx = bx + (bw - tw) // 2
    elif align == "right":
        tx = bx + bw - tw - 10
    else:
        tx = bx + 10
    if valign == "middle":
        ty = by + (bh - th) // 2
    elif valign == "top":
        ty = by + 8
    else:
        ty = by + bh - th - 8
    d.text((tx, ty), s, font=f, fill=color)

# ══════════════════════════════════════════════════════════════════════════════
# 1. TOP BAR
# ══════════════════════════════════════════════════════════════════════════════
rect(0, 0, W, 70, fill="#0F172A", outline="#0F172A")
text(28, 18, "Healthpiard LFM Admin", size=24, bold=True, color="#F8FAFC")
rect(285, 24, 60, 24, fill="#1E3A5F", outline="#1E3A5F", radius=4)
text(290, 28, "v4", size=16, bold=True, color="#93C5FD")
text(W//2 - 60, 22, "대시보드", size=22, bold=True, color="#94A3B8")
f_right = fnt(18)
rtext = "kim.qa  |  quality_owner"
rx = W - int(d.textlength(rtext, font=f_right)) - 24
d.text((rx, 25), rtext, font=f_right, fill="#CBD5E1")

# ══════════════════════════════════════════════════════════════════════════════
# 2. PIPELINE BAR
# ══════════════════════════════════════════════════════════════════════════════
rect(0, 70, W, 100, fill="#FFFFFF", outline="#E2E8F0")

STAGES = [
    ("수집",      "#F0FDF4","#16A34A","완료",   "#DCFCE7","#15803D"),
    ("품질·격리", "#FFFFFF","#D1D5DB","3건",    "#FEF9C3","#92400E"),
    ("스냅샷",    "#FFFFFF","#D1D5DB","준비",   "#DCFCE7","#15803D"),
    ("학습",      "#FFFFFF","#D1D5DB","실행중", "#DBEAFE","#1D4ED8"),
    ("평가",      "#FFF1F2","#F43F5E","블리클","#FEE2E2","#B91C1C"),
    ("릴리스",    "#FFFBEB","#D97706","승인대기","#FEF9C3","#92400E"),
    ("전체현황",  "#EFF6FF","#1D4ED8","",       "",""),
]
BW, BH = 240, 76
total_bw = len(STAGES)*BW + (len(STAGES)-1)*20
bx0 = (W - total_bw) // 2
for i, (name, fill, stroke, badge, bfill, bfc) in enumerate(STAGES):
    bx = bx0 + i*(BW+20)
    rect(bx, 78, BW, BH, fill=fill, outline=stroke, radius=6)
    label_in_box(bx, 78, BW, BH, name, size=20, bold=True)
    if badge:
        f_b = fnt(14)
        bw2 = int(d.textlength(badge, font=f_b)) + 20
        rect(bx+BW-bw2-6, 84, bw2, 22, fill=bfill, outline=bfill, radius=4)
        d.text((bx+BW-bw2-6+10, 87), badge, font=f_b, fill=bfc)
    if i < len(STAGES)-1:
        ax = bx + BW + 6
        d.text((ax, 100), ">", font=fnt(22), fill="#9CA3AF")

# ══════════════════════════════════════════════════════════════════════════════
# 3. 섹션: 지금 해야 할 일
# ══════════════════════════════════════════════════════════════════════════════
CY = 190
PX = 36
text(PX, CY, "지금 해야 할 일", size=24, bold=True)
text(PX, CY+34, "파이프라인 각 단계 중 처리가 필요한 항목입니다.", size=16, color="#6B7280")
f_ts = fnt(14)
ts = "2026-12-13 09:30 기준"
tw_ts = int(d.textlength(ts, font=f_ts))
rect(W-PX-tw_ts-24, CY+10, tw_ts+20, 26, fill="#DBEAFE", outline="#DBEAFE", radius=4)
d.text((W-PX-tw_ts-14, CY+14), ts, font=f_ts, fill="#1D4ED8")

# Action Cards
CW, CH = (W - PX*2 - 3*20) // 4, 220
AY = CY + 76
CARDS = [
    ("#B91C1C","블리-클래스 격리","2",   "삼겹살 클래스가\n다른 클래스 정확도\n20%p 이상 하락"),
    ("#D97706","품질 판정 대기",  "3",   "의심 이미지 직접\n확인 후 격리/승인\n필요합니다"),
    ("#D97706","릴리스 승인 대기","1",   "v4.1.0 Gate 통과\n최종 승인 또는\n반려 필요"),
    ("#1D4ED8","학습 진행 중",    "1",   "TRN-20241213-001\nepoch 18/30\n완료까지 ~40분"),
]
for i, (color, title, cnt, desc) in enumerate(CARDS):
    cx = PX + i*(CW+20)
    rect(cx, AY, CW, CH, fill="#FFFFFF", outline="#E2E8F0", radius=8)
    # 왼쪽 색상 바
    rect(cx, AY, 6, CH, fill=color, outline=color, radius=4)
    # 제목
    text(cx+16, AY+14, title, size=20, bold=True, max_w=CW-110)
    # 카운트 숫자
    f_cnt = fnt(52, bold=True)
    d.text((cx+CW-80, AY+10), cnt, font=f_cnt, fill=color)
    # 설명
    text(cx+16, AY+54, desc, size=16, color="#6B7280", max_w=CW-28)
    # 버튼
    btn_y = AY + CH - 46
    rect(cx+16, btn_y, 140, 32, fill=color, outline=color, radius=4)
    label_in_box(cx+16, btn_y, 140, 32, "처리하기 >", size=16, bold=True, color="#FFFFFF")

# ══════════════════════════════════════════════════════════════════════════════
# 4. KPI 타일
# ══════════════════════════════════════════════════════════════════════════════
KY = AY + CH + 36
text(PX, KY, "파이프라인 현황", size=24, bold=True)
KPIS = [
    ("총 클래스",   "48",      "이번 달 +2",    "#15803D"),
    ("수집 이미지", "12,340",  "+820 신규",      "#15803D"),
    ("격리 이미지", "247",     "+12 신규",        "#B91C1C"),
    ("활성 릴리스", "v4.0.3",  "평균 82.1%",    "#6B7280"),
    ("TFLite 하락", "1.8%p",   "목표 3%p 이내", "#15803D"),
    ("블리-클래스", "2개",     "처리 필요",       "#B91C1C"),
]
KTW = (W - PX*2 - 5*16) // 6
KTH = 140
for i, (lbl, val, delta, dc) in enumerate(KPIS):
    kx = PX + i*(KTW+16)
    ky = KY + 36
    rect(kx, ky, KTW, KTH, fill="#FFFFFF", outline="#E2E8F0", radius=6)
    text(kx+14, ky+12, lbl,   size=15, color="#9CA3AF")
    text(kx+14, ky+36, val,   size=38, bold=True, color="#111827")
    text(kx+14, ky+100, delta, size=14, color=dc)

# ══════════════════════════════════════════════════════════════════════════════
# 5. 최근 작업 이력
# ══════════════════════════════════════════════════════════════════════════════
TY = KY + KTH + 56
text(PX, TY, "최근 작업 이력", size=24, bold=True)
CCOLS = [100, 100, W-PX*2-100-100-180-170, 180, 170]
CHDRS = ["시각","단계","내용","처리자","결과"]
RH = 48
hx = PX
for ci, (cw, hdr) in enumerate(zip(CCOLS, CHDRS)):
    rect(hx, TY+36, cw, RH, fill="#F9FAFB", outline="#E2E8F0")
    label_in_box(hx, TY+36, cw, RH, hdr, size=16, bold=True, color="#6B7280",
                 align="left")
    hx += cw

ROWS = [
    ("09:21","평가",  "TRN-20241213-001 블리-클래스 탐지 완료",  "system","조치필요","#FEE2E2","#B91C1C"),
    ("08:55","학습",  "스냅샷 SNP-089 기반 학습 시작",           "kim.qa","진행중",  "#DBEAFE","#1D4ED8"),
    ("08:30","스냅샷","SNP-089 생성 완료 (클래스 46개)",          "system","완료",    "#DCFCE7","#15803D"),
    ("08:15","품질",  "이미지 3건 품질 판정 대기 등록",           "system","대기",    "#FEF9C3","#92400E"),
    ("07:40","수집",  "배치 접수 완료 820건",                    "system","완료",    "#DCFCE7","#15803D"),
]
for ri, (t, stage, content, actor, result, rfill, rfc) in enumerate(ROWS):
    ry = TY + 36 + RH + ri*RH
    rfill_row = "#FFFFFF" if ri%2==0 else "#F9FAFB"
    vals = [t, stage, content, actor]
    rx = PX
    for ci, (cw, v) in enumerate(zip(CCOLS[:-1], vals)):
        rect(rx, ry, cw, RH, fill=rfill_row, outline="#E2E8F0")
        text(rx+10, ry+RH//2-9, v, size=16, color="#374151",
             max_w=cw-20)
        rx += cw
    # 결과 뱃지 열
    rect(rx, ry, CCOLS[-1], RH, fill=rfill_row, outline="#E2E8F0")
    f_b2 = fnt(14, bold=True)
    bw3 = int(d.textlength(result, font=f_b2)) + 24
    bx3 = rx + (CCOLS[-1]-bw3)//2
    rect(bx3, ry+10, bw3, 28, fill=rfill, outline=rfill, radius=4)
    d.text((bx3+12, ry+14), result, font=f_b2, fill=rfc)

img.save(OUT, dpi=(150, 150))
print(f"저장: {OUT}  ({OUT.stat().st_size//1024} KB)")
