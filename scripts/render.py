# -*- coding: utf-8 -*-
"""小明口播片後製：一支或多支口播影片（保留原聲）→ 直式 1080x1920＋110px 繁中字幕＋知識特效＋紫金名片橫幅＋片尾動態名片＋配樂。

用法：
  python render.py config.json                 # 輸出 config["out_raw"]（預設 raw.mp4，尚未疊封面、尚未清中繼資料）
  python render.py config.json 1.0,5.5,12.0    # 只出預覽畫格 pv_<秒>.jpg（存到 config 所在資料夾）

config 欄位見 SKILL.md「config.json 格式」與 examples/買賣房3件事.json。
"""
import json, math, os, subprocess, sys
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
from PIL import Image, ImageDraw, ImageFont, ImageFilter

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from reel_fx import W, H, FPS, FONT_H, ease, serif, gold, badge, put, scaled, emoji, caption, make_stamp
from neon import neon, neon3d

ASSETS = os.path.join(HERE, "..", "assets")
CFG_PATH = os.path.abspath(sys.argv[1])
CFG = json.load(open(CFG_PATH, encoding="utf-8"))
os.chdir(os.path.dirname(CFG_PATH))
PREVIEW = [float(x) for x in sys.argv[2].split(",")] if len(sys.argv) > 2 else None

def probe(path):
    return float(subprocess.check_output(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", path]))

# ---------- 1. 主軌：多段口播接成一條（畫面裁直式、聲音原樣保留） ----------
CLIPS = CFG["clips"]  # [{"path", "in", "out", "cx"}]
MAIN = "_main.mp4"
if not os.path.exists(MAIN) or os.path.getmtime(MAIN) < os.path.getmtime(CFG_PATH):
    ins, fc, cat = [], [], ""
    for i, c in enumerate(CLIPS):
        a, b = c.get("in", 0.0), c.get("out") or probe(c["path"])
        cx = c.get("cx", 0.5)  # 橫式素材裁直式時，人物中心在畫面寬度的比例
        ins += ["-i", c["path"]]
        fc.append(f"[{i}:v]trim={a}:{b},setpts=PTS-STARTPTS,fps={FPS},scale=-2:{H},"
                  f"crop={W}:{H}:'max(0,min(iw-{W},iw*{cx}-{W // 2}))':0,setsar=1[v{i}]")
        fc.append(f"[{i}:a]atrim={a}:{b},asetpts=PTS-STARTPTS,aresample=48000[a{i}]")
        cat += f"[v{i}][a{i}]"
    fc.append(f"{cat}concat=n={len(CLIPS)}:v=1:a=1[v][a]")
    subprocess.run(["ffmpeg", "-y", "-v", "error", *ins, "-filter_complex", ";".join(fc), "-map", "[v]", "-map", "[a]",
                    "-c:v", "libx264", "-crf", "14", "-preset", "veryfast", "-c:a", "aac", "-b:a", "256k", MAIN], check=True)
MAIN_D = probe(MAIN)

END = os.path.join(ASSETS, "end.mp4")
USE_END = CFG.get("end_card", True)
END_D = min(probe(END), CFG.get("end_card_max", 99)) if USE_END else 0.0
CARD_T, T_END = MAIN_D, MAIN_D + END_D

# ---------- 2. 字幕 ----------
SUBS = [(s, e, d) for s, e, d in CFG["subs"]]
END_SUBS = [(1.14, 2.25, "大家好，我是"), (2.25, 3.35, "某房屋{王小明}"), (3.82, 5.05, "秉持{用心服務}"),
            (5.05, 6.27, "{貼近}您的需求"), (6.77, 8.05, "讓買賣房屋"), (8.05, 9.41, "成為{安心}的事")]
if USE_END:
    SUBS += [(CARD_T + s, min(CARD_T + e, T_END), d) for s, e, d in END_SUBS if s < END_D]
SUB_IMG = [caption(d, CFG.get("sub_size", 110)) for _, _, d in SUBS]
for (s, e, d), im in zip(SUBS, SUB_IMG):
    if im.width > 1040: print(f"⚠️ 字幕太寬要拆句（不准縮字）：{d}  寬 {im.width}px")
COVER_HOLD = CFG.get("cover_hold", 0.86)  # 封面疊字停留秒數：第一句字幕不能比它早出
SUBS = [(max(s, COVER_HOLD) if k == 0 else s, e, d) for k, (s, e, d) in enumerate(SUBS)]
SUB_CY = CFG.get("sub_cy", 1420)
BAND = CFG.get("cover_band")  # 原片燒進去的錯字字幕位置 [y0, y1]：模糊＋深色條蓋掉

# ---------- 3. 特效元件 ----------
def chapter(n, txt):
    f = ImageFont.truetype(FONT_H, 66); w_ = int(f.getlength(txt))
    P = Image.new("RGBA", (w_ + 250, 130), (0, 0, 0, 0)); d = ImageDraw.Draw(P)
    d.rounded_rectangle([0, 0, P.width - 1, 129], 30, fill=(40, 20, 80, 235), outline=(255, 205, 60), width=5)
    d.ellipse([18, 15, 118, 115], fill=(255, 205, 60)); d.text((68, 64), str(n), font=ImageFont.truetype(FONT_H, 76), fill=(40, 20, 80), anchor="mm")
    d.text((140, 22), txt, font=f, fill=(255, 255, 255)); return P

def bars_card(title, rows, age):
    vmax = max(v for _, v in rows)
    P = Image.new("RGBA", (940, 120 + 105 * len(rows)), (0, 0, 0, 0)); d = ImageDraw.Draw(P)
    d.rounded_rectangle([0, 0, 939, P.height - 1], 36, fill=(255, 255, 255, 238))
    ft, fl, fn = ImageFont.truetype(FONT_H, 52), ImageFont.truetype(FONT_H, 46), ImageFont.truetype(FONT_H, 56)
    d.text((40, 22), title, font=ft, fill=(200, 20, 30))
    for k, (lab, v) in enumerate(rows):
        y = 120 + k * 105; q = ease((age - 0.25 * k) / 0.45)
        d.text((40, y + 14), lab, font=fl, fill=(40, 40, 40))
        x0, x1 = 330, 330 + int(470 * v / vmax * q)
        d.rounded_rectangle([x0, y + 10, max(x0 + 8, x1), y + 74], 16, fill=(230, 60, 40) if v >= vmax * 0.75 else (255, 160, 30))
        if q > 0.05: d.text((max(x0 + 8, x1) + 16, y + 10), f"{round(v * q)}%", font=fn, fill=(40, 40, 40))
    return P

def check_card(items, t):  # items: [[文字, 打勾秒數], ...]
    P = Image.new("RGBA", (760, len(items) * 115 + 40), (0, 0, 0, 0)); d = ImageDraw.Draw(P)
    d.rounded_rectangle([0, 0, 759, P.height - 1], 36, fill=(255, 255, 255, 238))
    f = ImageFont.truetype(FONT_H, 66)
    for k, (txt, s) in enumerate(items):
        y = 25 + k * 115; on = t >= s; cx, cy = 660, y + 55
        d.text((60, y + 12), txt, font=f, fill=(30, 30, 30) if on else (190, 190, 190))
        if on:
            sc = 0.5 + 0.5 * ease((t - s) / 0.15)
            d.ellipse([cx - 42 * sc, cy - 42 * sc, cx + 42 * sc, cy + 42 * sc], fill=(46, 170, 90))
            if sc > 0.9: d.line([(cx - 19, cy + 2), (cx - 5, cy + 17), (cx + 22, cy - 15)], fill=(255, 255, 255), width=12, joint="curve")
        else:
            d.ellipse([cx - 42, cy - 42, cx + 42, cy + 42], outline=(200, 200, 200), width=6)
    return P

CACHE = {}
def asset(key, fn):
    if key not in CACHE: CACHE[key] = fn()
    return CACHE[key]

def pop(age, d=0.2): return 0.4 + 0.6 * ease(age / d)
def slam(age, d=0.18): return 1.9 - 0.9 * ease(age / d)

def draw_fx(fr, t):
    for c in CFG.get("flash_at", []):  # 換章白閃
        if 0 <= t - c < 0.12: fr.alpha_composite(Image.new("RGBA", (W, H), (255, 255, 255, int(200 * (1 - (t - c) / 0.12)))))
    for k, f in enumerate(CFG.get("fx", [])):
        t0, t1 = f["t0"], f["t1"]
        if not (t0 <= t < t1): continue
        a, typ = t - t0, f["type"]
        x, y = f.get("x", W / 2), f.get("y", 600)
        if typ == "chapter":
            put(fr, asset(k, lambda: chapter(f["n"], f["text"])), W / 2, 190 - 150 * (1 - ease(a / 0.25)))
        elif typ == "title":   # 金字砸下
            put(fr, scaled(asset(k, lambda: gold(f["text"], serif(f.get("size", 120)), stroke=12)), slam(a)), x, y)
        elif typ == "gold_pop":  # 金字彈跳
            put(fr, scaled(asset(k, lambda: gold(f["text"], serif(f.get("size", 150)), stroke=12)), 1 + 0.25 * math.sin(a * 14) * math.exp(-a * 3)), x, y)
        elif typ == "counter":   # 1→2→3 數字跳
            n = min(f.get("to", 3), 1 + int(a / f.get("step", 0.4)))
            put(fr, scaled(gold(str(n), serif(230), stroke=14), 1 + 0.2 * math.exp(-((a % f.get("step", 0.4)) * 8))), x, y)
        elif typ == "emoji":
            put(fr, scaled(asset(k, lambda: emoji(f["char"], f.get("size", 200))), pop(a)), x, y + f.get("bob", 0) * math.sin(a * 8))
        elif typ == "badge":
            col = tuple(f.get("color", [200, 20, 30, 245]))
            put(fr, scaled(asset(k, lambda: badge(f["text"], f.get("size", 70), col)), pop(a)), x, y)
        elif typ == "stamp":     # 紅框印章蓋下
            put(fr, scaled(asset(k, lambda: make_stamp(f["text"], f.get("size", 120))), (2.4 - 1.4 * ease(a / 0.14)) * f.get("scale", 0.8)), x, y)
        elif typ == "bars":      # 長條圖依序長出
            put(fr, bars_card(f["title"], f["rows"], a), W / 2, y)
        elif typ == "checklist":  # 跟著口播逐項打勾
            put(fr, check_card(f["items"], t), W / 2, y)
        elif typ == "neon":      # 霓虹字：白芯＋光暈、3D 左右擺、霓虹管閃爍（preset: gold 紫金 / pink / purple）
            put(fr, scaled(neon(f["text"], f.get("size", 160), a, f.get("preset", "gold")), slam(a) if f.get("slam") else 1), x, y)
        elif typ == "neon3d":    # 立體霓虹字：厚度擠出＋斜角高光、Y 軸擺動、呼吸光
            put(fr, scaled(neon3d(f["text"], f.get("size", 200), a, f.get("preset", "gold")), slam(a) if f.get("slam", True) else 1), x, y)

# ---------- 4. 畫面 ----------
class Clip:
    def __init__(self, path, vf, size):
        self.size = size
        self.p = subprocess.Popen(["ffmpeg", "-v", "error", "-i", path, "-vf", f"fps={FPS},{vf}", "-f", "rawvideo", "-pix_fmt", "rgb24", "-"], stdout=subprocess.PIPE, stderr=subprocess.DEVNULL)  # 讀到一半關掉會噴 Broken pipe，無害
        self.i, self.cur = -1, None
    def get(self, i):
        while self.i < i:
            b = self.p.stdout.read(self.size[0] * self.size[1] * 3)
            if len(b) < self.size[0] * self.size[1] * 3: break
            self.cur = Image.frombytes("RGB", self.size, b); self.i += 1
        return self.cur
MAINR = Clip(MAIN, "null", (W, H))
ENDR = None

def banner_layer():
    bn = Image.open(os.path.join(ASSETS, "banner.png")).convert("RGBA"); bn = bn.resize((W, int(bn.height * W / bn.width)), Image.LANCZOS)
    im = Image.new("RGBA", (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(im); top = H - bn.height
    d.rectangle([0, top + int(bn.height * 0.905), W, H], fill=(255, 255, 255, 240)); im.alpha_composite(bn, (0, top)); return im
BOTTOM = banner_layer()

def frame(t):
    global ENDR
    if t >= CARD_T:
        if ENDR is None: ENDR = Clip(END, "scale=1080:608", (1080, 608))
        fg = ENDR.get(int((t - CARD_T) * FPS))
        bg = fg.resize((341, 192)).crop((100, 0, 208, 192)).resize((W, H), Image.BICUBIC).filter(ImageFilter.GaussianBlur(14))
        fr = Image.blend(bg, Image.new("RGB", (W, H), (10, 20, 45)), 0.45).convert("RGBA"); fr.paste(fg, (0, 380))
    else:
        fr = MAINR.get(int(t * FPS)).convert("RGBA")
        if BAND:
            band = fr.crop((0, BAND[0], W, BAND[1])).filter(ImageFilter.GaussianBlur(28))
            fr.paste(band, (0, BAND[0])); fr.alpha_composite(Image.new("RGBA", (W, BAND[1] - BAND[0]), (10, 10, 30, 175)), (0, BAND[0]))
        draw_fx(fr, t)
    for (s, e, d), im in zip(SUBS, SUB_IMG):
        if s <= t < e: put(fr, scaled(im, 0.86 + 0.14 * ease((t - s) / 0.12)), W / 2, SUB_CY if t < CARD_T else int(H * 0.60))
    fr.alpha_composite(BOTTOM)
    return fr.convert("RGB")

if PREVIEW:
    ts = sorted(PREVIEW)
    for k in range(int(ts[-1] * FPS) + 1):
        tt = k / FPS
        if any(abs(tt - x) < 0.5 / FPS for x in ts): frame(tt).save(f"pv_{tt:.1f}.jpg", quality=85)
        elif tt < CARD_T: MAINR.get(k)
    print("preview ok", ts); sys.exit()

# ---------- 5. 聲音：原聲（＋片尾名片原聲）＋配樂墊底 ----------
af = [f"[0:a]atrim=0:{MAIN_D},apad=whole_dur={MAIN_D},aresample=48000[a0]"]
ins = ["-i", MAIN]
if USE_END:
    ins += ["-i", END]; af += [f"[1:a]atrim=0:{END_D},aresample=48000[a1]", "[a0][a1]concat=n=2:v=0:a=1[a]"]
else:
    af += ["[a0]anull[a]"]
subprocess.run(["ffmpeg", "-y", "-v", "error", *ins, "-filter_complex", ";".join(af), "-map", "[a]", "-ac", "1", "_vo.wav"], check=True)
BGM = CFG.get("bgm")
cmd = ["ffmpeg", "-y", "-v", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-", "-i", "_vo.wav"]
if BGM:
    cmd += ["-stream_loop", "-1", "-i", BGM, "-filter_complex",
            f"[1:a]loudnorm=I=-15:TP=-1.5[vo];[2:a]atrim=0:{T_END:.2f},loudnorm=I=-28:TP=-2,afade=t=out:st={T_END - 1.5:.2f}:d=1.5[bg];[vo][bg]amix=inputs=2:duration=first:normalize=0[a]"]
else:
    cmd += ["-filter_complex", "[1:a]loudnorm=I=-15:TP=-1.5[a]"]
cmd += ["-map", "0:v", "-map", "[a]", "-c:v", "libx264", "-preset", "medium", "-crf", "18", "-pix_fmt", "yuv420p",
        "-colorspace", "bt709", "-color_primaries", "bt709", "-color_trc", "bt709", "-c:a", "aac", "-b:a", "192k",
        "-movflags", "+faststart", CFG.get("out_raw", "raw.mp4")]
wr = subprocess.Popen(cmd, stdin=subprocess.PIPE)
for k in range(int(T_END * FPS)): wr.stdin.write(frame(k / FPS).tobytes())
wr.stdin.close(); wr.wait()
print("ok", CFG.get("out_raw", "raw.mp4"), round(T_END, 2), "秒")
