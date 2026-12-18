# -*- coding: utf-8 -*-
# 霓虹文字特效（照使用者給的兩個 HTML 範例做成 PIL 逐幀版）
#   neon()   ＝範例一：白芯＋多層色光暈、3D 左右擺、霓虹管閃爍（2 秒一輪，在 20%/24%/55% 熄滅）
#   neon3d() ＝範例二：厚度擠出的立體字＋斜角高光、Y 軸往復擺動、呼吸光＋偶發瞬暗
# 用法：im = neon("金店面", 200, t)；put(fr, im, x, y)   t＝這個特效出現後的秒數
import math
from PIL import Image, ImageDraw, ImageFilter, ImageFont

FONT_H = r"C:\Users\User\AppData\Local\Microsoft\Windows\Fonts\GenSenRounded2TW-H.otf"
PRESET = {  # 核心字色、內光、外光
    "pink":   ((255, 255, 255), (255, 0, 85), (255, 0, 85)),
    "gold":   ((255, 250, 225), (255, 196, 40), (170, 60, 255)),   # 紫金：金字＋紫外光
    "purple": ((255, 245, 255), (200, 90, 255), (120, 30, 220)),
}
_CACHE = {}

def _mask(text, size, pad):
    f = ImageFont.truetype(FONT_H, size)
    w, h = int(f.getlength(text)) + pad * 2, int(size * 1.35) + pad * 2
    m = Image.new("L", (w, h), 0); ImageDraw.Draw(m).text((pad, pad), text, font=f, fill=255)
    return m

def _tint(mask, col, a=255):
    L = Image.new("RGBA", mask.size, col + (0,)); L.putalpha(mask.point(lambda v: v * a // 255)); return L

def _glow(text, size, preset, depth=0):
    key = (text, size, preset, depth)
    if key in _CACHE: return _CACHE[key]
    core, inner, outer = PRESET[preset]
    pad = int(size * 1.1) + depth  # 光暈要有空間淡出，不然看得到方框
    m = _mask(text, size, pad)
    glow = Image.new("RGBA", m.size, (0, 0, 0, 0))
    for r, col, a in ((size * 0.45, outer, 255), (size * 0.30, outer, 255), (size * 0.18, outer, 255), (size * 0.10, inner, 255), (size * 0.04, inner, 255)):
        glow.alpha_composite(_tint(m.filter(ImageFilter.GaussianBlur(r)), col, a))
    face = Image.new("RGBA", m.size, (0, 0, 0, 0))
    if depth:  # 擠出厚度：往右下疊暗色層
        for k in range(depth, 0, -1):
            q = k / depth
            col = tuple(int(c * (0.25 + 0.35 * (1 - q))) for c in inner)
            face.alpha_composite(_tint(m, col).transform(m.size, Image.AFFINE, (1, 0, -k * 0.9, 0, 1, -k * 0.9)))
    stroke = m.filter(ImageFilter.MaxFilter(5))
    face.alpha_composite(_tint(stroke, inner))
    face.alpha_composite(_tint(m, core))
    if depth:  # 斜角高光：上緣一道亮邊
        hl = ImageChops_sub(m, m.transform(m.size, Image.AFFINE, (1, 0, 0, 0, 1, -3)))
        face.alpha_composite(_tint(hl, (255, 255, 255), 230))
    _CACHE[key] = (glow, face)
    return glow, face

def ImageChops_sub(a, b):
    from PIL import ImageChops
    return ImageChops.subtract(a, b)

def _swing(im, ang):
    """左右繞 Y 軸轉 ang 度：寬度乘 cos，近側邊放大、遠側邊縮小（QUAD 透視）"""
    w, h = im.size; c, s = math.cos(math.radians(ang)), math.sin(math.radians(ang))
    nw = max(8, int(w * (0.55 + 0.45 * abs(c)))); k = 0.10 * s
    out = Image.new("RGBA", (nw, int(h * (1 + abs(k)))), (0, 0, 0, 0))
    H2 = out.size[1]; dl, dr = (H2 - h * (1 - k)) / 2, (H2 - h * (1 + k)) / 2
    # QUAD：輸出四角對到來源四角（左上、左下、右下、右上）
    quad = im.transform(out.size, Image.QUAD, (0, -dl * h / (h * (1 - k)), 0, h + dl * h / (h * (1 - k)), w, h + dr * h / (h * (1 + k)), w, -dr * h / (h * (1 + k))), Image.BICUBIC)
    return quad

def _flicker(t):
    p = (t % 2.0) / 2.0  # 2 秒一輪，同 CSS keyframes
    return 0.12 if (0.20 <= p < 0.215 or 0.24 <= p < 0.25 or 0.55 <= p < 0.565) else 1.0

def neon(text, size, t, preset="gold", swing=18, flicker=True):
    glow, face = _glow(text, size, preset)
    a = _flicker(t) if flicker else 1.0
    im = glow.copy()
    if a < 1: im.putalpha(im.split()[3].point(lambda v: int(v * a)))
    f = face if a >= 1 else Image.blend(Image.new("RGBA", face.size, (0, 0, 0, 0)), face, 0.55)
    im.alpha_composite(f)
    return _swing(im, swing * math.sin(t * 1.4)) if swing else im

def neon3d(text, size, t, preset="gold", swing=24, depth=None, seed=0):
    depth = depth or max(6, size // 14)
    glow, face = _glow(text, size, preset, depth)
    breath = 0.78 + 0.22 * math.sin(t * 5)
    if (int(t * 24) * 7919 + seed) % 50 == 0: breath = 0.15  # 偶發瞬暗（每次算出來一樣，可重現）
    im = glow.copy(); im.putalpha(im.split()[3].point(lambda v: int(v * breath)))
    im.alpha_composite(face)
    return _swing(im, swing * math.sin(t * 0.9))
