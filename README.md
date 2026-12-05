# 直播连麦切片 · 大兵的小屋

把有起承转合的直播对话剪成一条可独立观看的短片。默认 30 秒，可配中文手写字幕和一秒黑金唱片封面。导出 MP4 和可继续编辑的素材。

## 安装

在 Releases 下载技能 ZIP。在 WorkBuddy 打开「专家·技能·连接器 → 技能 → 添加技能 → 上传技能」，选择 ZIP。Codex 用户可将包中的技能目录放进个人 skills 目录。打开新对话，附上视频并说「用直播连麦切片 · 大兵的小屋，把最精彩的 30 秒剪出来，先在这里给我看」。

## 本地使用

需要 Python 3.9+ 和带 libass、libx264 的 FFmpeg；ffmpeg 和 ffprobe 应能从命令行启动。宿主负责理解对话、校对字幕及制作封面。脚本处理已选好的时间段。SRT 从切片零秒开始计时，封面图片以视频画幅制作为佳。

```sh
python3 scripts/font.py fonts
python3 scripts/clip.py input.mp4 output --start 125.5 --duration 30 \
  --srt captions.srt --cover cover.png --font fonts/MaShanZheng-Regular.ttf
```

渲染得到 output/preview.mp4。output/clean.mp4 含现场原声，SRT 与封面独立保存。省略 --cover 可直接从现场画面开场；省略 --srt 可导出纯现场切片。默认字体来自 Google Fonts 的 Ma Shan Zheng，下载时校验固定版本，许可证在 assets 中。

## 剪映

支持明文草稿的剪映版本可用以下可选命令。项目包含干净主视频、逐句文本和片头图片轨，素材保存在新草稿的 media 中。导出目录应使用实际的本机草稿位置。

```sh
python3 -m pip install pyJianYingDraft==0.2.7
python3 scripts/draft.py output "/path/to/draft-library" "我的连麦切片"
```

使用原生加密草稿的剪映版本，可在宿主的原生草稿工具中使用相同素材，或将 clean.mp4 放在主轨，从「文本 → 本地字幕」导入 captions.srt，将 cover.png 放在开头的独立画面轨，持续一秒。首秒对白从主轨直接播放。将字幕放在封面退场后出现的位置，选用对应字体，再保存草稿。

[字体项目](https://github.com/googlefonts/mashanzheng) · [可选草稿依赖](https://github.com/GuanYixuan/pyJianYingDraft)
