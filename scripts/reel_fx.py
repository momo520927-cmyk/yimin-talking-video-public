# -*- coding: utf-8 -*-
# 太極新村 12 秒 Reel：共用繪圖（字、徽章、底條、撒金粉、印章、白光掃描）
import math, random
from PIL import Image, ImageDraw, ImageFont

W, H, FPS = 1080, 1920, 30
FONTS = r"C:\Users\User\AppData\Local\Microsoft\Windows\Fonts"
FONT_H, FONT_B = FONTS + r"\GenSenRounded2TW-H.otf", FONTS + r"\GenSenRounded2TW-B.otf"
SERIF = r"C:\Windows\Fonts\NotoSerifTC-VF.ttf"
EMOJI = r"C:\Windows\Fonts\seguiemj.ttf"
YELLOW = (255, 214, 0)

def ease(x): x = min(1, max(0, x)); return x * x * (3 - 2 * x)

def serif(size):
    f = ImageFont.truetype(SERIF, size)
    try: f.set_variation_by_axes([900])
    except Exception: pass
    return f

def gold(text, f, stroke=14, top=(255, 240, 160), bot=(255, 150, 10)):
    """金色漸層大字＋深色厚描邊＋陰影"""
    tw, th = int(f.getlength(text)), int(f.size * 1.4); pad = stroke + 24
    L = Image.new("RGBA", (tw + pad * 2, th + pad * 2), (0, 0, 0, 0)); d = ImageDraw.Draw(L)
    d.text((pad + 10, pad + 12), text, font=f, fill=(0, 0, 0, 180), stroke_width=stroke, stroke_fill=(0, 0, 0, 180))
    d.text((pad, pad), text, font=f, fill=(0, 0, 0, 0), stroke_width=stroke, stroke_fill=(50, 18, 0, 255))
    mask = Image.new("L", L.size, 0); ImageDraw.Draw(mask).text((pad, pad), text, font=f, fill=255)
    grad = Image.new("RGBA", L.size); gd = ImageDraw.Draw(grad)
    for yy in range(L.size[1]):
        r = min(1, max(0, (yy - pad) / th))
        gd.line([(0, yy), (L.size[0], yy)], fill=tuple(int(top[i] + (bot[i] - top[i]) * r) for i in range(3)) + (255,))
    L.paste(grad, (0, 0), mask)
    return L

def solid(text, f, fill, stroke=12, stroke_fill=(255, 255, 255)):
    tw, th = int(f.getlength(text)), int(f.size * 1.4); pad = stroke + 24
    L = Image.new("RGBA", (tw + pad * 2, th + pad * 2), (0, 0, 0, 0)); d = ImageDraw.Draw(L)
    d.text((pad + 10, pad + 12), text, font=f, fill=(0, 0, 0, 170), stroke_width=stroke, stroke_fill=(0, 0, 0, 170))
    d.text((pad, pad), text, font=f, fill=fill, stroke_width=stroke, stroke_fill=stroke_fill)
    return L

def parse(disp):
    segs, cur, mode = [], "", "w"
    for c in disp:
        if c == "{": segs.append((cur, mode)); cur, mode = "", "y"
        elif c == "}": segs.append((cur, mode)); cur, mode = "", "w"
        else: cur += c
    segs.append((cur, mode)); return [s for s in segs if s[0]]

def caption(disp, size=110):
    f = ImageFont.truetype(FONT_H, size); sw = max(8, int(size * 0.085)); segs = parse(disp)
    widths = [f.getlength(s) for s, _ in segs]; pad = sw + 12
    im = Image.new("RGBA", (int(sum(widths)) + pad * 2 + 8, int(size * 1.45) + pad * 2 + 8), (0, 0, 0, 0))
    d = ImageDraw.Draw(im); x = pad
    for (s, m), wd in zip(segs, widths):
        d.text((x + 6, pad + 6), s, font=f, fill=(0, 0, 0, 200), stroke_width=sw, stroke_fill=(0, 0, 0, 200))
        d.text((x, pad), s, font=f, fill=YELLOW if m == "y" else (255, 255, 255), stroke_width=sw, stroke_fill=(0, 0, 0))
        x += wd
    return im

def badge(txt, size, fill, fg=(255, 255, 255)):
    f = ImageFont.truetype(FONT_H, size); w_ = int(f.getlength(txt))
    im = Image.new("RGBA", (w_ + 56, int(size * 1.6)), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    d.rounded_rectangle([0, 0, im.width - 1, im.height - 1], im.height // 2, fill=fill)
    d.text((28, int(size * 0.22)), txt, font=f, fill=fg); return im

def emoji(ch, size):
    E = Image.new("RGBA", (150, 150), (0, 0, 0, 0))
    ImageDraw.Draw(E).text((10, 5), ch, font=ImageFont.truetype(EMOJI, 109), embedded_color=True)
    return E.resize((size, size), Image.LANCZOS)

def scaled(im, s):
    return im if abs(s - 1) < 0.01 else im.resize((max(1, int(im.width * s)), max(1, int(im.height * s))), Image.BICUBIC)

def put(fr, im, cx, cy, alpha=1.0):
    if alpha < 1:
        im = im.copy(); im.putalpha(im.split()[3].point(lambda a: int(a * alpha)))
    fr.alpha_composite(im, (int(cx - im.width / 2), int(cy - im.height / 2)))

# ---- 底部固定：賞屋找小明＋經紀業兩行 ----
BAR_H = 118
def bottom_layer():
    im = Image.new("RGBA", (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    d.rectangle([0, H - BAR_H, W, H], fill=(0, 0, 0, 150))
    f1, f2 = ImageFont.truetype(FONT_B, 32), ImageFont.truetype(FONT_B, 27)
    for txt, f, y in [("（你的房屋品牌・店名）", f1, H - BAR_H + 14),
                      ("經紀業：（你的公司名稱）/ 經紀人（你的證照字號）", f2, H - BAR_H + 62)]:
        d.text(((W - d.textlength(txt, font=f)) / 2, y), txt, font=f, fill=(255, 255, 255))
    return im
def pill(scale=1.0):
    f3 = ImageFont.truetype(FONT_H, 54); txt = "賞屋找小明  09xx-xxx-xxx"
    w_ = ImageDraw.Draw(Image.new("RGBA", (1, 1))).textlength(txt, font=f3)
    P = Image.new("RGBA", (int(w_) + 68, 86), (0, 0, 0, 0)); d = ImageDraw.Draw(P)
    d.rounded_rectangle([0, 0, P.width - 1, 85], 40, fill=(200, 20, 30, 235))
    d.text((34, 8), txt, font=f3, fill=(255, 255, 255), stroke_width=2, stroke_fill=(120, 0, 0))
    return scaled(P, scale)
PILL_CY = H - BAR_H - 104 + 43

# ---- 撒金粉 ----
_rf = random.Random(7)
CONF = [(_rf.uniform(-1, 1) * 950, _rf.uniform(-1600, -700), _rf.choice([(255, 205, 40), (255, 230, 120), (220, 30, 40), (255, 255, 255)]),
         _rf.uniform(10, 22), _rf.uniform(0, 6.28), _rf.uniform(-9, 9)) for _ in range(160)]
def confetti(fr, age, cy=0.45):
    d = ImageDraw.Draw(fr)
    for vx, vy, col, sz, ph, spin in CONF:
        x = W / 2 + vx * age; y = H * cy + vy * age + 1500 * age * age
        if not (-40 < x < W + 40 and -40 < y < H): continue
        w2 = sz * abs(math.cos(ph + spin * age)) + 3
        d.rectangle([x - w2, y - sz / 2.5, x + w2, y + sz / 2.5], fill=col + (int(255 * max(0, 1 - age / 2.0)),))

# ---- 印章 ----
def make_stamp(text, size=108):
    S = Image.new("RGBA", (580, 300), (0, 0, 0, 0)); d = ImageDraw.Draw(S); red = (210, 25, 35, 240)
    d.rounded_rectangle([10, 10, 569, 289], 30, outline=red, width=16)
    d.rounded_rectangle([34, 34, 545, 265], 18, outline=red, width=5)
    d.text((290, 150), text, font=ImageFont.truetype(FONT_H, size), fill=red, anchor="mm")
    return S.rotate(-12, expand=True, resample=Image.BICUBIC)

def glow(fr, x):
    g = Image.new("RGBA", (60, H), (0, 0, 0, 0)); gd = ImageDraw.Draw(g)
    for k in range(30):
        a = int(230 * (1 - k / 30) ** 2)
        gd.line([(30 - k, 0), (30 - k, H)], fill=(255, 255, 255, a)); gd.line([(30 + k, 0), (30 + k, H)], fill=(255, 255, 255, a))
    fr.alpha_composite(g, (x - 30, 0))
