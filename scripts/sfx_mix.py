# -*- coding: utf-8 -*-
"""音效：依 config.json 的 "sfx" 清單排成一軌 sfx.wav，疊到 raw.mp4 的人聲＋配樂上 → raw_sfx.mp4（再交給 finish.py）。

用法：python sfx_mix.py config.json raw.mp4 raw_sfx.mp4
config：
  "sfx": [[秒, "音效名", 音量dB], ...]
  "sfx_drum_end": 鼓聲要滾到的秒數（通常＝價錢砸下那一刻）
音效名：whoosh 咻（轉場）、pop 啵（字卡跳出）、ding 叮（重點）、cash 收銀機（價格）、shutter 快門（名片出現）、
        sparkle 閃閃（前後對比揭曉、亮點）、drumroll 鼓聲（揭曉前）、applause 掌聲（結尾）、click 點擊（打勾、按鈕）
"""
import json, os, subprocess, sys, wave
import numpy as np
sys.stdout.reconfigure(encoding="utf-8", errors="replace")

LIB = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "assets", "sfx")
NAMES = ("whoosh", "pop", "ding", "cash", "shutter", "sparkle", "drumroll", "applause", "click")
MAXLEN = {"sparkle": 1.2, "applause": 2.6, "ding": 1.6, "cash": 1.8}  # 長音效只取開頭一段，尾巴淡出
SR = 48000

cfg_path, src, out = sys.argv[1], sys.argv[2], sys.argv[3]
cfg = json.load(open(cfg_path, encoding="utf-8"))
cues = sorted(cfg.get("sfx", []))
drum_end = cfg.get("sfx_drum_end", 0)
dur = float(subprocess.check_output(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", src]))

def load(name):
    x = np.frombuffer(subprocess.check_output(["ffmpeg", "-v", "error", "-i", os.path.join(LIB, name + ".mp3"),
                                               "-f", "s16le", "-ac", "1", "-ar", str(SR), "-"]), np.int16).astype(np.float32)
    nz = np.nonzero(np.abs(x) > 400)[0]
    if len(nz): x = x[max(0, nz[0] - 240):]  # 去掉開頭靜音，音效才會準時響
    return x / (np.abs(x).max() + 1e-6) * (32767 * 0.5)  # 峰值統一 -6 dBFS
LIBS = {k: load(k) for k in NAMES}

track = np.zeros(int((dur + 1) * SR), np.float32)
for t, name, gain in cues:
    if name not in LIBS: print(f"⚠️ 沒有這個音效：{name}"); continue
    x = LIBS[name].copy()
    ln = MAXLEN.get(name)
    if name == "drumroll": ln = max(0.4, drum_end - t + 0.05) if drum_end > t else 1.5
    if ln and len(x) > ln * SR:
        x = x[: int(ln * SR)]; fo = int(min(0.4, ln / 3) * SR); x[-fo:] *= np.linspace(1, 0, fo)
    k = int(t * SR); x = x[: max(0, len(track) - k)] * 10 ** (gain / 20)
    track[k:k + len(x)] += x
with wave.open("sfx.wav", "wb") as w:
    w.setnchannels(1); w.setsampwidth(2); w.setframerate(SR)
    w.writeframes(np.clip(track, -32767, 32767).astype(np.int16).tobytes())

subprocess.run(["ffmpeg", "-y", "-v", "error", "-i", src, "-i", "sfx.wav", "-filter_complex",
                "[1:a]volume=0.85[s];[0:a][s]amix=inputs=2:duration=first:normalize=0,alimiter=limit=0.89[a]",
                "-map", "0:v", "-map", "[a]", "-c:v", "copy", "-c:a", "aac", "-b:a", "192k", "-movflags", "+faststart", out], check=True)
os.remove("sfx.wav")
print("ok", out, len(cues), "個音效")
