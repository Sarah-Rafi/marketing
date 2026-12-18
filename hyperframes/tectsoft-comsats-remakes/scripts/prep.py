"""Prepare the Drive dump (HEIC photos, MOV clips) for editing.
photos -> media/photos/IMG_xxxx.jpg, upright, short edge 1440 px; clips -> media/clips/IMG_xxxx.mp4, H.264 30 fps, short edge 1080, no audio.
Also writes media/times.tsv (file, capture time) so edits can follow the day in order.
Run: python3 scripts/prep.py <drive download dir>
"""
import os, subprocess, sys, json
from PIL import Image, ImageOps

src = sys.argv[1]
here = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
P, C = os.path.join(here, "media/photos"), os.path.join(here, "media/clips")
times = {}
tsv = os.path.join(here, "media/times.tsv")
if os.path.exists(tsv):
    times = dict(l.rstrip("\n").split("\t", 1) for l in open(tsv) if "\t" in l)

for f in sorted(os.listdir(src)):
    base, ext = os.path.splitext(f); ext = ext.lower(); path = os.path.join(src, f)
    if ext == ".part": continue
    name = base.replace(" ", "_").replace("(", "").replace(")", "")
    if ext in (".heic", ".jpg", ".jpeg"):
        out = os.path.join(P, name + ".jpg")
        if not os.path.exists(out):
            tmp = out + ".tmp.jpg"
            subprocess.run(["sips", "-s", "format", "jpeg", "-s", "formatOptions", "92", path, "--out", tmp], capture_output=True, check=True)
            im = ImageOps.exif_transpose(Image.open(tmp)).convert("RGB")
            k = 1440 / min(im.size)
            if k < 1: im = im.resize((round(im.width * k), round(im.height * k)), Image.LANCZOS)
            im.save(out, quality=90); os.remove(tmp)
        if name not in times:
            r = subprocess.run(["sips", "-g", "creation", path], capture_output=True, text=True).stdout
            times[name] = r.split("creation:")[-1].strip() if "creation:" in r else ""
    elif ext in (".mov", ".mp4"):
        out = os.path.join(C, name + ".mp4")
        if not os.path.exists(out):
            subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", path, "-an", "-vf", "scale='if(lt(iw,ih),1080,-2)':'if(lt(iw,ih),-2,1080)',fps=30,format=yuv420p",
                            "-c:v", "libx264", "-preset", "fast", "-crf", "18", out + ".tmp.mp4"], check=True)
            os.rename(out + ".tmp.mp4", out)
        if name not in times:
            r = json.loads(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format_tags:format=duration", "-of", "json", path], capture_output=True, text=True).stdout)
            tags = r["format"].get("tags", {})
            times[name] = (tags.get("com.apple.quicktime.creationdate") or tags.get("creation_time", "")) + f"\t{float(r['format']['duration']):.2f}"

with open(tsv, "w") as fh:
    for k in sorted(times): fh.write(f"{k}\t{times[k]}\n")
print(len(os.listdir(P)), "photos,", len(os.listdir(C)), "clips")
