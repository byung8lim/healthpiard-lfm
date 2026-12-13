"""공통 와이어프레임 헬퍼"""
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

FONT_R = "C:/Windows/Fonts/malgun.ttf"
FONT_B = "C:/Windows/Fonts/malgunbd.ttf"
DIAG   = Path(__file__).parent.parent / "docs/design/diagrams"
W, H   = 2400, 1600

STAGES_DEF = ["수집","품질·격리","스냅샷","학습","평가","릴리스","전체현황"]

def new_canvas():
    img = Image.new("RGB", (W, H), "#F1F3F6")
    return img, ImageDraw.Draw(img)

def fnt(d_unused, size, bold=False):
    try: return ImageFont.truetype(FONT_B if bold else FONT_R, size)
    except: return ImageFont.truetype(FONT_R, size)

class WF:
    def __init__(self, screen_id, title):
        self.img, self.d = new_canvas()
        self.screen_id = screen_id
        self.title = title

    def f(self, size, bold=False):
        try: return ImageFont.truetype(FONT_B if bold else FONT_R, size)
        except: return ImageFont.truetype(FONT_R, size)

    def rect(self, x, y, w, h, fill="#FFF", outline="#D1D5DB", radius=0):
        if radius:
            self.d.rounded_rectangle([x,y,x+w,y+h], radius=radius,
                                      fill=fill, outline=outline, width=1)
        else:
            self.d.rectangle([x,y,x+w,y+h], fill=fill, outline=outline, width=1)

    def txt(self, x, y, s, size=18, bold=False, color="#111827", max_w=None):
        f = self.f(size, bold)
        s = str(s)
        if max_w:
            line, lines = "", []
            for ch in s:
                if ch == "\n": lines.append(line); line = ""; continue
                if self.d.textlength(line+ch, font=f) > max_w:
                    lines.append(line); line = ch
                else: line += ch
            if line: lines.append(line)
            lh = size + 6
            for i, ln in enumerate(lines):
                self.d.text((x, y+i*lh), ln, font=f, fill=color)
            return len(lines)*lh
        self.d.text((x,y), s, font=f, fill=color)
        return size+6

    def lbl(self, bx, by, bw, bh, s, size=18, bold=False,
            color="#111827", align="center"):
        f = self.f(size, bold); s = str(s)
        tw = self.d.textlength(s, font=f)
        tx = (bx+(bw-tw)//2 if align=="center"
              else bx+bw-tw-10 if align=="right" else bx+10)
        self.d.text((tx, by+(bh-size)//2), s, font=f, fill=color)

    def topbar(self, subtitle=None):
        self.rect(0, 0, W, 70, fill="#0F172A", outline="#0F172A")
        self.txt(28, 18, "Healthpiard LFM Admin", size=24, bold=True, color="#F8FAFC")
        label = subtitle or self.title
        self.txt(W//2 - len(label)*6, 22, label, size=22, bold=True, color="#94A3B8")
        f_r = self.f(18)
        rt = "kim.qa  |  quality_owner"
        self.d.text((W-int(self.d.textlength(rt,font=f_r))-24, 25),
                    rt, font=f_r, fill="#CBD5E1")
        # screen id badge
        f_id = self.f(14)
        sid = self.screen_id
        sw = int(self.d.textlength(sid, font=f_id))+20
        self.rect(28, 48, sw, 18, fill="#1E3A5F", outline="#1E3A5F", radius=3)
        self.d.text((38, 50), sid, font=f_id, fill="#93C5FD")

    def pipeline(self, active_idx):
        self.rect(0, 70, W, 100, fill="#FFFFFF", outline="#E2E8F0")
        BW, BH = 240, 76
        total = len(STAGES_DEF)*BW+(len(STAGES_DEF)-1)*20
        bx0 = (W-total)//2
        for i, name in enumerate(STAGES_DEF):
            bx = bx0+i*(BW+20)
            fill = "#F0FDF4" if i==active_idx else "#EFF6FF" if i==6 else "#FFFFFF"
            stroke = "#16A34A" if i==active_idx else "#1D4ED8" if i==6 else "#D1D5DB"
            self.rect(bx, 78, BW, BH, fill=fill, outline=stroke, radius=6)
            self.lbl(bx, 78, BW, BH, name, size=20, bold=(i==active_idx))
            if i < len(STAGES_DEF)-1:
                self.d.text((bx+BW+6, 100), ">", font=self.f(22), fill="#9CA3AF")

    def section(self, x, y, title):
        self.txt(x, y, title, size=24, bold=True)
        return y+36

    def table(self, x, y, headers, rows, col_widths,
              rh=48, hdr_fill="#1E293B", stripe=True):
        """헤더 + 데이터 행 그리기. rows: list of (vals, badge_col_idx, badge_text, badge_fill, badge_fc) or plain list"""
        # 헤더
        hx = x
        for hdr, cw in zip(headers, col_widths):
            self.rect(hx, y, cw, rh, fill=hdr_fill, outline=hdr_fill)
            self.lbl(hx, y, cw, rh, hdr, size=16, bold=True, color="#FFFFFF", align="left")
            hx += cw
        # 행
        for ri, row in enumerate(rows):
            ry = y + rh + ri*rh
            rfill = "#FFFFFF" if ri%2==0 or not stripe else "#F9FAFB"
            vals = row[0] if isinstance(row, (list,tuple)) and isinstance(row[0],(list,tuple)) else row
            # badge info
            badge_info = row[1:] if isinstance(row, (list,tuple)) and len(row)>1 and not isinstance(row[1], str) else None
            rx2 = x
            for ci, (val, cw) in enumerate(zip(vals, col_widths)):
                self.rect(rx2, ry, cw, rh, fill=rfill, outline="#E2E8F0")
                if val:
                    self.txt(rx2+10, ry+rh//2-9, str(val), size=15, color="#374151")
                rx2 += cw
        return y + rh*(len(rows)+1)

    def badge_in_cell(self, x, y, cw, rh, text, fill, fc):
        f_b = self.f(13, bold=True)
        bw = int(self.d.textlength(text, font=f_b))+20
        bx = x+(cw-bw)//2
        self.rect(bx, y+rh//2-14, bw, 28, fill=fill, outline=fill, radius=4)
        self.d.text((bx+10, y+rh//2-11), text, font=f_b, fill=fc)

    def btn(self, x, y, w, h, label, fill="#0F172A", fc="#FFFFFF", radius=6):
        self.rect(x, y, w, h, fill=fill, outline=fill, radius=radius)
        self.lbl(x, y, w, h, label, size=16, bold=True, color=fc)

    def card(self, x, y, w, h, title, body=None, color="#1D4ED8",
             count=None, btn_label=None):
        self.rect(x, y, w, h, fill="#FFFFFF", outline="#E2E8F0", radius=8)
        self.rect(x, y, 6, h, fill=color, outline=color, radius=4)
        self.txt(x+16, y+14, title, size=20, bold=True, max_w=w-100)
        if count:
            f_cnt = self.f(52, bold=True)
            self.d.text((x+w-80, y+10), str(count), font=f_cnt, fill=color)
        if body:
            self.txt(x+16, y+56, body, size=16, color="#6B7280", max_w=w-32)
        if btn_label:
            self.btn(x+16, y+h-46, 160, 32, btn_label, fill=color)

    def save(self, name):
        out = DIAG / name
        self.img.save(out, dpi=(150,150))
        kb = out.stat().st_size//1024
        print(f"  저장: {out.name}  ({kb} KB)")
        return out
