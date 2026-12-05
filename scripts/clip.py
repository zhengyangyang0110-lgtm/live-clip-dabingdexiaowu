"""Render a continuous live clip with optional SRT captions and a cover."""
import argparse
import json
import math
import os
from pathlib import Path
import shutil
import subprocess
import tempfile


def run(args, cwd=None):
    subprocess.run([str(x) for x in args], cwd=cwd, check=True)


def probe(path):
    data = subprocess.check_output(["ffprobe", "-v", "error", "-show_format", "-show_streams", "-of", "json", str(path)])
    return json.loads(data)


def render(args, work):
    source = args.source.resolve(strict=True)
    meta = probe(source)
    if not any(s["codec_type"] == "audio" for s in meta["streams"]):
        raise ValueError("没有可用的现场音轨")
    if not (math.isfinite(args.start) and math.isfinite(args.duration) and args.start >= 0 and args.duration > 0):
        raise ValueError("入点及长度必须是有效的秒数")
    if args.start + args.duration > float(meta["format"]["duration"]) + 0.001:
        raise ValueError("所选区间超过视频时长")
    ff = ["ffmpeg", "-nostdin", "-hide_banner", "-loglevel", "error", "-y"]
    run(ff + ["-ss", str(args.start), "-i", source, "-t", str(args.duration), "-map", "0:v:0", "-map", "0:a:0",
              "-vf", "scale=trunc(ih*dar/2)*2:trunc(ih/2)*2,setsar=1", "-c:v", "libx264", "-crf", "17", "-preset", "fast",
              "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "192k", "-movflags", "+faststart", "clean.mp4"], work)
    vid = next(s for s in probe(work/"clean.mp4")["streams"] if s["codec_type"] == "video")
    width, height = vid["width"], vid["height"]
    inputs = []
    filters = []
    last = "0:v"
    if args.srt:
        txt = args.srt.read_text(encoding="utf-8-sig")
        (work/"captions.srt").write_text(txt, encoding="utf-8")
        if args.font:
            (work/"fonts").mkdir()
            shutil.copy2(args.font, work/"fonts"/args.font.name)
        if any(c in args.family for c in "'\\,;:="):
            raise ValueError("请使用不含滤镜分隔符的字体家族名")
        style = f"Fontname={args.family},Fontsize=16,PrimaryColour=&H00EAF8FF,OutlineColour=&H00222222,BorderStyle=1,Outline=1,Shadow=0.5,Alignment=2,MarginV=46"
        fontdir = ":fontsdir=fonts" if args.font else ""
        filters.append(f"[{last}]subtitles=captions.srt{fontdir}:force_style='{style}'[sub]")
        last = "sub"
    if args.cover:
        if not 0 < args.cover_seconds <= args.duration:
            raise ValueError("封面时长须在切片范围内")
        run(ff + ["-i", args.cover.resolve(strict=True), "-vf",
                  f"scale={width}:{height}:force_original_aspect_ratio=decrease,pad={width}:{height}:(ow-iw)/2:(oh-ih)/2,setsar=1",
                  "-frames:v", "1", "cover.png"], work)
        inputs = ["-i", "cover.png"]
        filters.append(f"[{last}][1:v]overlay=eof_action=repeat:enable='lt(t,{args.cover_seconds})'[composite]")
        last = "composite"
    if filters:
        run(ff + ["-i", "clean.mp4", *inputs, "-filter_complex", ";".join(filters), "-map", f"[{last}]", "-map", "0:a:0",
                  "-c:a", "copy", "-c:v", "libx264", "-crf", "17", "-pix_fmt", "yuv420p", "-movflags", "+faststart", "preview.mp4"], work)
    else:
        shutil.copy2(work/"clean.mp4", work/"preview.mp4")
    (work/"clip.json").write_text(json.dumps({"start":args.start,"duration":args.duration,"cover_seconds":args.cover_seconds if args.cover else 0,
          "font_family":args.family,"width":width,"height":height},ensure_ascii=False, indent=2),encoding="utf-8")


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("source", type=Path)
    p.add_argument("output", type=Path, help="新的输出目录")
    p.add_argument("--start", required=True, type=float)
    p.add_argument("--duration", type=float, default=30)
    p.add_argument("--srt", type=Path, help="切片相对时间的 UTF-8 SRT")
    p.add_argument("--cover", type=Path)
    p.add_argument("--cover-seconds", type=float, default=1)
    p.add_argument("--font", type=Path, help="嵌入的本地字体文件")
    p.add_argument("--family", default="Ma Shan Zheng")
    args = p.parse_args()
    out = args.output.resolve()
    if out.exists():
        p.error("输出目录已存在，请另选名称")
    out.parent.mkdir(parents=True, exist_ok=True)
    try:
        with tempfile.TemporaryDirectory(dir=out.parent) as tmp:
            work = Path(tmp)/"clip"
            work.mkdir()
            render(args, work)
            os.rename(work, out)
    except (OSError, ValueError, subprocess.CalledProcessError) as exc:
        p.exit(1, f"导出失败：{exc}\n")
    print(out/"preview.mp4")
