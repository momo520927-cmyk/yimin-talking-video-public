# -*- coding: utf-8 -*-
"""賞屋片封面產生器（參考同業爆款：粗明體金字主標＋白字副標壓深色底條＋紅字價格＋斜體小標）
用法：python cover.py 設定.json 輸出.jpg
設定 json：{"bg": 圖檔, "focus": [cx, cy], "zoom": 1.0, "tag": "\\15米大路/", "title": "邊間黃金店面",
           "sub": "開店收租一次滿足", "price": "3380萬", "price_pre": "只要", "ai": false, "agent": "賞屋找小明"}
"""
import json, sys
from PIL import Image, ImageDraw, ImageFont, ImageFilter, ImageOps

W, H = 1080, 1920
SERIF = r"C:\Windows\Fonts\NotoSerifTC-VF.ttf"
ROUND_H = r"C:\Users\User\AppData\Local\Microsoft\Windows\Fonts\GenSenRounded2TW-H.otf"

def serif(size, weight=900):
    f = ImageFont.truetype(SERIF, size)
    try: f.set_variation_by_axes([weight])
    except Exception: pass
    return f

def fit(text, max_w, size, weight=900):
    while size > 60:
        f = serif(size, weight)
        if f.getlength(text) <= max_w: return f
        size -= 4
    return serif(size, weight)

def gold_text(canvas, xy, text, f, stroke=12):
    x, y = xy
    tw = int(f.getlength(text)); th = int(f.size * 1.35)
    pad = stroke + 20
    L = Image.new("RGBA", (tw + pad * 2, th + pad * 2), (0, 0, 0, 0)); d = ImageDraw.Draw(L)
    d.text((pad + 8, pad + 10), text, font=f, fill=(0, 0, 0, 170), stroke_width=stroke, stroke_fill=(0, 0, 0, 170))
    d.text((pad, pad), text, font=f, fill=(0, 0, 0, 0), stroke_width=stroke, stroke_fill=(45, 20, 0, 255))
    d.text((pad, pad), text, font=f, fill=(255, 255, 255, 255), stroke_width=4, stroke_fill=(255, 250, 230, 255))
    mask = Image.new("L", L.size, 0); ImageDraw.Draw(mask).text((pad, pad), text, font=f, fill=255)
    grad = Image.new("RGBA", L.size)
    gd = ImageDraw.Draw(grad)
    for yy in range(L.size[1]):
        r = min(1, max(0, (yy - pad) / max(1, th)))
        gd.line([(0, yy), (L.size[0], yy)], fill=(255, int(238 - 75 * r), int(150 - 140 * r), 255))
    L.paste(grad, (0, 0), mask)
    canvas.alpha_composite(L, (int(x - L.width / 2), int(y - pad)))
    return th

def plain_text(canvas, xy, text, f, fill, stroke=8, stroke_fill=(0, 0, 0)):
    d = ImageDraw.Draw(canvas)
    d.text((xy[0] + 5, xy[1] + 6), text, font=f, fill=(0, 0, 0, 160), anchor="ma", stroke_width=stroke, stroke_fill=(0, 0, 0, 160))
    d.text(xy, text, font=f, fill=fill, anchor="ma", stroke_width=stroke, stroke_fill=stroke_fill)

def make(cfg, out):
    bg = ImageOps.exif_transpose(Image.open(cfg["bg"])).convert("RGB")
    cx, cy = cfg.get("focus", [0.5, 0.5]); z = cfg.get("zoom", 1.0)
    s = max(W / bg.width, H / bg.height) * z
    hw, hh = W / 2 / s, H / 2 / s
    x0 = min(max(bg.width * cx - hw, 0), bg.width - 2 * hw); y0 = min(max(bg.height * cy - hh, 0), bg.height - 2 * hh)
    im = bg.transform((W, H), Image.AFFINE, (1 / s, 0, x0, 0, 1 / s, y0), Image.BICUBIC).convert("RGBA")
    # 微調：加一點對比與暖色，上下壓暗讓字跳出來
    vign = Image.new("RGBA", (W, H), (0, 0, 0, 0)); vd = ImageDraw.Draw(vign)
    for yy in range(H):
        a = int(110 * max(0, (yy - H * 0.72) / (H * 0.28)) ** 1.4)
        vd.line([(0, yy), (W, yy)], fill=(0, 0, 0, a))
    im.alpha_composite(vign)

    ty = int(H * cfg.get("title_y", 0.30))
    # 斜體小標  \有夠扯/
    if cfg.get("tag"):
        ft = serif(64, 800)
        T = Image.new("RGBA", (int(ft.getlength(cfg["tag"])) + 60, 120), (0, 0, 0, 0)); td = ImageDraw.Draw(T)
        td.text((30, 18), cfg["tag"], font=ft, fill=(255, 255, 255), stroke_width=7, stroke_fill=(0, 0, 0))
        T = T.rotate(8, expand=True, resample=Image.BICUBIC)
        im.alpha_composite(T, (W // 2 - T.width // 2 + 140, ty - 150))
    # 主標：金色漸層大字
    ftitle = fit(cfg["title"], W - 70, cfg.get("title_size", 150))
    th = gold_text(im, (W / 2, ty), cfg["title"], ftitle)
    # 副標：深色半透明底條＋白字
    sy = ty + th + 18
    band = Image.new("RGBA", (W, 0))
    if cfg.get("sub"):
        fsub = fit(cfg["sub"], W - 120, cfg.get("sub_size", 96), 800)
        band = Image.new("RGBA", (W, int(fsub.size * 1.55)), (0, 0, 0, 150))
        im.alpha_composite(band, (0, sy))
        plain_text(im, (W // 2, sy + int(fsub.size * 0.18)), cfg["sub"], fsub, (255, 255, 255), stroke=6)
    # 價格：紅字白邊
    if cfg.get("price"):
        py = sy + band.height + 26
        fp = serif(cfg.get("price_size", 170), 900); fpre = serif(80, 900)
        pre = cfg.get("price_pre", "")
        wpre = fpre.getlength(pre) if pre else 0; wp = fp.getlength(cfg["price"])
        x = W / 2 - (wpre + 14 + wp) / 2
        d = ImageDraw.Draw(im)
        if pre:
            d.text((x, py + fp.size - fpre.size - 10), pre, font=fpre, fill=(255, 255, 255), stroke_width=8, stroke_fill=(0, 0, 0))
        xp = x + wpre + 14
        d.text((xp + 7, py + 8), cfg["price"], font=fp, fill=(0, 0, 0, 170), stroke_width=12, stroke_fill=(0, 0, 0, 170))
        d.text((xp, py), cfg["price"], font=fp, fill=(232, 26, 36), stroke_width=12, stroke_fill=(255, 255, 255))
    # 右上 AI 示意標
    if cfg.get("ai"):
        fa = ImageFont.truetype(ROUND_H, 44); d = ImageDraw.Draw(im)
        lab = cfg.get("ai_text", "AI示意圖"); tw = d.textlength(lab, font=fa)
        ay = cfg.get("ai_y", 60)  # 標題頂到上緣時改放下方
        d.rounded_rectangle([W - 70 - tw, ay, W - 30, ay + 76], 38, fill=(0, 0, 0, 170))
        d.text((W - 50 - tw, ay + 10), lab, font=fa, fill=(255, 255, 255))
    # 底部小字經紀人（FB 觀看數會蓋最下面，放 80% 高）
    if cfg.get("agent"):
        fa = ImageFont.truetype(ROUND_H, 58); d = ImageDraw.Draw(im)
        tw = d.textlength(cfg["agent"], font=fa); y = int(H * 0.80)
        d.rounded_rectangle([(W - tw) / 2 - 36, y - 10, (W + tw) / 2 + 36, y + 84], 46, fill=(200, 20, 30, 235))
        d.text(((W - tw) / 2, y), cfg["agent"], font=fa, fill=(255, 255, 255))
    im.convert("RGB").save(out, quality=94)

if __name__ == "__main__":
    make(json.load(open(sys.argv[1], encoding="utf8")), sys.argv[2])
    print("ok", sys.argv[2])
