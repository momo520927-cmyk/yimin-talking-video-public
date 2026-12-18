# yimin-talking-video

Codex skill：某房仲店「王小明」口播短影音後製。

一支或多支小明口播影片（保留原聲）→ 1080x1920 直式短片：接片、裁直式、蓋掉原片錯字字幕、110px 繁中大字幕、章節卡／長條圖／打勾清單／印章／金字特效、紫金名片橫幅、片尾動態名片、配樂、封面、清中繼資料。

使用方式與規則見 [SKILL.md](SKILL.md)，完整範例設定見 [examples/買賣房3件事.json](examples/買賣房3件事.json)。

## 安裝

```
git clone <本 repo> %USERPROFILE%\.codex\skills\yimin-talking-video
```

需要：Python 3（Pillow、numpy、faster-whisper）、ffmpeg、node ≥ 18、`~/.codex/skills/video-scrub`、源泉圓體／Noto Serif TC 字型。

## 快速流程

```
python scripts/transcribe.py clips/a.mp4 --prompt "預期台詞"
python scripts/render.py config.json 1.0,5.0,12.0     # 預覽畫格
python scripts/render.py config.json                  # 全片 raw.mp4
python scripts/finish.py cover.json raw.mp4 成品.mp4   # 封面＋清中繼資料
```

`assets/` 不附檔案：底部橫幅 `banner.png`、片尾自介影片 `end.mp4`、音效 `sfx/*.mp3` 請換成你自己的（音效可到 Pixabay 下載）。
