# -*- coding: utf-8 -*-
"""收尾：做封面圖＋透明封面疊字層 → 疊在影片開頭 → 清中繼資料（video-scrub）。

用法：python finish.py cover.json raw.mp4 成品.mp4 [封面.jpg]
- cover.json 欄位同 cover.py（bg / tag / title / sub / price_pre / price / agent / title_y …），bg 用影片裡人物正面的一格。
- 封面疊字停留 cover_hold 秒（預設 0.86，跟 render.py 的 config cover_hold 要一致，第一句字幕才不會被蓋）。
"""
import json, os, shutil, subprocess, sys
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
import numpy as np
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
cfg_path, raw, out = sys.argv[1], sys.argv[2], sys.argv[3]
cover_jpg = sys.argv[4] if len(sys.argv) > 4 else out.rsplit(".", 1)[0] + "_封面.jpg"
cfg = json.load(open(cfg_path, encoding="utf-8"))
hold = float(cfg.pop("cover_hold", 0.86))
COVER = [sys.executable, os.path.join(HERE, "cover.py")]

subprocess.run(COVER + [cfg_path, cover_jpg], check=True, capture_output=True)

# 黑底／白底各做一張，差值去背 → 透明疊字層（只留字和色條，不帶背景照片）
for col, name in [((0, 0, 0), "k"), ((255, 255, 255), "w")]:
    Image.new("RGB", (1080, 1920), col).save(f"_bg_{name}.png")
    json.dump(dict(cfg, bg=f"_bg_{name}.png", ai=False), open(f"_c_{name}.json", "w", encoding="utf-8"), ensure_ascii=False)
    subprocess.run(COVER + [f"_c_{name}.json", f"_o_{name}.png"], check=True, capture_output=True)
k = np.asarray(Image.open("_o_k.png").convert("RGB")).astype(float)
w = np.asarray(Image.open("_o_w.png").convert("RGB")).astype(float)
a = np.clip(1 - (w - k).mean(axis=2) / 255, 0, 1)
rgb = np.where(a[..., None] > 0.003, k / np.maximum(a[..., None], 0.003), 0).clip(0, 255)
Image.fromarray(np.dstack([rgb, a * 255]).astype(np.uint8), "RGBA").save("_cover_overlay.png")
for f in ("_bg_k.png", "_bg_w.png", "_c_k.json", "_c_w.json", "_o_k.png", "_o_w.png"): os.remove(f)

fade_st = max(0.0, hold - 0.2)
subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", raw, "-loop", "1", "-t", "1", "-i", "_cover_overlay.png", "-filter_complex",
                f"[1:v]format=rgba,fade=t=out:st={fade_st:.2f}:d=0.2:alpha=1[c];[0:v][c]overlay=0:0:enable='lt(t,{hold:.2f})':format=auto,format=yuv420p[v]",
                "-map", "[v]", "-map", "0:a", "-c:v", "libx264", "-crf", "18", "-preset", "medium",
                "-colorspace", "bt709", "-color_primaries", "bt709", "-color_trc", "bt709", "-c:a", "copy", "-movflags", "+faststart",
                "-bsf:v", "filter_units=remove_types=6", "-map_metadata", "-1", "-fflags", "+bitexact", "_covered.mp4"], check=True)

# 清中繼資料：video-scrub skill（Codex 端在 ~/.codex/skills/video-scrub）
scrub = os.path.expanduser("~/.codex/skills/video-scrub/scripts/video-scrub.mjs")
if not os.path.exists(scrub): scrub = os.path.expanduser("~/.claude/skills/video-scrub/scripts/video-scrub.mjs")
r = subprocess.run(["node", scrub, "run", "_covered.mp4", "-o", out, "--profile", "bare"], capture_output=True, text=True, encoding="utf-8")
print(r.stdout[-400:])
if r.returncode != 0 or "12 道门全过" not in r.stdout:
    shutil.copy("_covered.mp4", out); print("⚠️ video-scrub 沒全過，請看上方訊息；已先輸出未清版")
os.remove("_covered.mp4")
print("ok", out, cover_jpg)
