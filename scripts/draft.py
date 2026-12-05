"""Make an editable plaintext Jianying project from the clip.py output."""
import argparse
from fractions import Fraction
import json
from pathlib import Path
import shutil
import subprocess
import tempfile

def build(source, root, name):
    import pyJianYingDraft as jy
    clean = source/"clean.mp4"
    probe = json.loads(subprocess.check_output(["ffprobe","-v","error","-show_format","-show_streams","-of","json",str(clean)]))
    video = next(s for s in probe["streams"] if s["codec_type"]=="video")
    length = round(float(video["duration"])*1e6)
    plan = json.loads((source/"clip.json").read_text(encoding="utf-8"))
    dest = root/name
    if dest.exists() or name in ("", ".", "..") or Path(name).name != name:
        raise ValueError("需要新的单层草稿名称")
    with tempfile.TemporaryDirectory(dir=root) as tmp:
        sf=jy.DraftFolder(tmp).create_draft(name,video["width"],video["height"],round(Fraction(video["avg_frame_rate"])))
        project=Path(tmp)/name
        media=project/"media"
        media.mkdir()
        for file in ["clean.mp4","cover.png","captions.srt"]:
            if (source/file).exists():
                shutil.copy2(source/file,media/file)
        if (source/"fonts").is_dir():
            shutil.copytree(source/"fonts",media/"fonts")
        sf.add_track(jy.TrackType.video,"现场原声")
        sf.add_segment(jy.VideoSegment(str(media/"clean.mp4"),jy.Timerange(0,length)), "现场原声")
        if (media/"cover.png").is_file():
            cover_us=min(length,round(plan["cover_seconds"]*1e6))
            sf.add_track(jy.TrackType.video,"片头封面",relative_index=5)
            sf.add_segment(jy.VideoSegment(str(media/"cover.png"),jy.Timerange(0,cover_us)), "片头封面")
        if (media/"captions.srt").is_file():
            sf.import_srt(str(media/"captions.srt"),"手写字幕",text_style=jy.TextStyle(size=9,align=1,color=(1,.973,.918)),
                          clip_settings=jy.ClipSettings(transform_y=-.65))
        sf.save()
        f=project/"draft_content.json"
        data=json.loads(f.read_text(encoding="utf-8"))
        fonts=list((media/"fonts").glob("*")) if (media/"fonts").exists() else []
        if fonts:
            fontpath=str(dest/"media"/"fonts"/fonts[0].name)
            for m in data["materials"]["texts"]:
                content=json.loads(m["content"])
                for st in content["styles"]:st["font"]={"id":"","path":fontpath}
                m.update(content=json.dumps(content,ensure_ascii=False),font_path=fontpath,font_name=plan["font_family"])
        # Keep text out of the opening poster, including cues that cross the cut.
        for tr in data["tracks"]:
            if tr["type"]!="text" or not (media/"cover.png").exists():continue
            kept=[]
            for seg in tr["segments"]:
                span=seg["target_timerange"]; end=span["start"]+span["duration"]
                if end<=cover_us:continue
                span["start"]=max(cover_us,span["start"]);span["duration"]=end-span["start"];kept.append(seg)
            tr["segments"]=kept
        for v in data["materials"]["videos"]:
            v["path"]=str(dest/"media"/Path(v["path"]).name)
        f.write_text(json.dumps(data,ensure_ascii=False),encoding="utf-8")
        project.rename(dest)
    return dest

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("clip_directory",type=Path)
    p.add_argument("draft_root",type=Path)
    p.add_argument("name")
    args=p.parse_args()
    try:
        root=args.draft_root.resolve();root.mkdir(parents=True,exist_ok=True)
        print(build(args.clip_directory.resolve(),root,args.name))
    except (OSError,ValueError,ImportError,subprocess.CalledProcessError) as exc:
        p.exit(1,f"草稿导出失败：{exc}\n")
