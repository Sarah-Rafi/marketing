"""Cut a shot list into one footage plate (H.264, 30 fps, exact frame counts per shot).

shot = dict(src="0905" | "IMG_0905", t=cut start (s, reel time), d=duration (s), at=offset into a clip (s),
            zoom=(z0, z1) slow push on a photo, focus=(fx, fy) 0..1 where the crop sits, speed=playback rate)
A name resolves to media/clips/<name>.mp4 if it exists, else media/photos/<name>.jpg.
Frame counts come from the cut times, so plate cuts land on the same frames as the reference.
"""
import os, subprocess, tempfile
import hf

FPS = 30


def path_of(name):
    n = name if name.startswith(("IMG_", "WhatsApp", "warm_", "gen_")) else f"IMG_{name}"
    for p in (f"{hf.MEDIA}/clips/{n}.mp4", f"{hf.MEDIA}/photos/{n}.jpg", f"{hf.MEDIA}/gen/{n}.jpg"):
        if os.path.exists(p):
            return p
    raise FileNotFoundError(name)


def build(shots, out, w=1080, h=1920):
    tmp = tempfile.mkdtemp(prefix="plate_")
    parts = []
    for i, s in enumerate(shots):
        a = round(s["t"] * FPS)
        b = round((s["t"] + s["d"]) * FPS)
        n = b - a
        src = path_of(s["src"])
        fx, fy = s.get("focus", (0.5, 0.5))
        seg = os.path.join(tmp, f"{i:03d}.mp4")
        cover = f"scale={w}*{{k}}:{h}*{{k}}:force_original_aspect_ratio=increase"
        if src.endswith(".mp4"):
            sp = s.get("speed", 1)
            vf = (f"setpts=PTS/{sp},fps={FPS}," + cover.format(k=1) +
                  f",crop={w}:{h}:(iw-{w})*{fx}:(ih-{h})*{fy},setsar=1,tpad=stop_mode=clone:stop=-1")
            cmd = ["ffmpeg", "-v", "error", "-y", "-ss", str(s.get("at", 0)), "-i", src, "-frames:v", str(n), "-vf", vf]
        else:
            z0, z1 = s.get("zoom", (1.0, 1.0))
            # render at 2x then zoompan down, so the slow push does not stair-step
            vf = (cover.format(k=2) + f",crop={2 * w}:{2 * h}:(iw-{2 * w})*{fx}:(ih-{2 * h})*{fy},"
                  f"zoompan=z='{z0}+({z1}-{z0})*on/{max(n - 1, 1)}':x='iw/2-(iw/zoom/2)':y='ih/2-(ih/zoom/2)':d={n}:s={w}x{h}:fps={FPS},setsar=1")
            cmd = ["ffmpeg", "-v", "error", "-y", "-loop", "1", "-i", src, "-frames:v", str(n), "-vf", vf]
        cmd += ["-an", "-c:v", "libx264", "-preset", "fast", "-crf", "17", "-pix_fmt", "yuv420p", "-r", str(FPS), seg]
        subprocess.run(cmd, check=True)
        parts.append(seg)
    lst = os.path.join(tmp, "list.txt")
    with open(lst, "w") as fh:
        fh.writelines(f"file '{p}'\n" for p in parts)
    os.makedirs(os.path.dirname(out), exist_ok=True)
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "concat", "-safe", "0", "-i", lst, "-c", "copy", out], check=True)
    got = int(subprocess.run(["ffprobe", "-v", "error", "-count_frames", "-select_streams", "v", "-show_entries", "stream=nb_read_frames",
                              "-of", "csv=p=0", out], capture_output=True, text=True).stdout.strip().strip(","))
    want = round((shots[-1]["t"] + shots[-1]["d"]) * FPS) - round(shots[0]["t"] * FPS)
    assert got == want, f"plate has {got} frames, cut list wants {want}"
    return out


def from_cuts(cuts, end, names, **kw):
    """Shot list from cut times: names[i] plays from cuts[i] to the next cut (or end). kw per name: {name: {...}}."""
    ts = list(cuts) + [end]
    out = []
    for i, n in enumerate(names[: len(cuts)]):
        s = dict(src=n, t=ts[i], d=round(ts[i + 1] - ts[i], 4))
        s.update(kw.get(n, {}))
        out.append(s)
    return out
