# -*- coding: utf-8 -*-
"""口播影片聽打：逐字時間戳（faster-whisper medium）→ 印出來給人校對，並存成 <影片>.words.json。

用法：python transcribe.py 影片1.mp4 [影片2.mp4 ...] [--prompt "預期台詞或專有名詞"]
- 原聲是 AI 生成（Gemini / Seedance）時，給 --prompt 放預期台詞，專有名詞（小明、房地合一稅）會準很多。
- 「小明」常被聽成「一鳴／易敏」、「某房屋」常被聽成「派批票房屋」：字幕一律照正確寫法，不照聽打。
"""
import json, sys
sys.stdout.reconfigure(encoding="utf-8", errors="replace")

args, prompt = [], "以下是繁體中文。小明，某房屋。"
i = 1
while i < len(sys.argv):
    if sys.argv[i] == "--prompt": prompt = sys.argv[i + 1]; i += 2
    else: args.append(sys.argv[i]); i += 1

from faster_whisper import WhisperModel
m = WhisperModel("medium", device="cpu", compute_type="int8")
for path in args:
    segs, _ = m.transcribe(path, language="zh", word_timestamps=True, initial_prompt=prompt)
    out = []
    print("##", path)
    for s in segs:
        ws = [[round(w.start, 2), round(w.end, 2), w.word] for w in s.words]
        out.append({"start": round(s.start, 2), "end": round(s.end, 2), "text": s.text, "words": ws})
        print(f"{s.start:6.2f}-{s.end:6.2f} {s.text}")
        print("        " + " ".join(f"{w}@{a:.2f}" for a, _, w in ws))
    json.dump(out, open(path.rsplit(".", 1)[0] + ".words.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
