"""Frame-exact remake of the "pov: you use AI agents for work" reel.

Cuts between the laptop clip and the phone clip on the reference's own cut
frames (measured per frame), redraws the reference's caption (caption.html, same
size and place) in a chosen STYLE, keeps its soundtrack.
Run: ~/.venvs/demucs/bin/python -I build.py REF LAPTOP PHONE OUT [STYLE]
STYLE: glass (default) | clear | navy, see caption.html.
"""
import os, subprocess, sys, tempfile, numpy as np

ref, laptop, phone, out = sys.argv[1:5]
style = sys.argv[5] if len(sys.argv) > 5 else "glass"
W, H = 720, 1280
CAP = (60, 106, 600, 200)  # x, y, w, h of caption.html's canvas in the frame
FROSTED = style in ("glass", "navy")  # blur the footage behind the box
CHROME = "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"


def frames(path, vf, w, h):
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", path, "-vf", vf, "-f", "rawvideo",
                          "-pix_fmt", "rgb24", "-"], capture_output=True, check=True).stdout
    return np.frombuffer(raw, np.uint8).reshape(-1, h, w, 3)


# 1. cut map: each reference frame is laptop (L) or phone (P)
small = frames(ref, "scale=36:64", 36, 64).astype(float).mean(axis=3)
L0, P0 = small[0], small[8]  # frame 0 = laptop shot, frame 8 = phone shot
shots = "".join("P" if np.abs(f - P0).mean() < np.abs(f - L0).mean() else "L" for f in small)
segs, start = [], 0
for i in range(1, len(shots) + 1):
    if i == len(shots) or shots[i] != shots[start]:
        segs.append((shots[start], i - start))
        start = i
assert len(segs) == 55 and shots.count("P") == 88, (len(segs), shots)

# 2. caption: screenshot caption.html (transparent PNG) in the style, plus the box mask for the blur
x, y, w, h = CAP
here = os.path.dirname(os.path.abspath(__file__))
outdir = os.path.dirname(os.path.abspath(out))
cap_png, mask_png = f"{outdir}/caption-{style}.png", f"{outdir}/caption-mask.png"
with tempfile.TemporaryDirectory() as profile:
    for png, look in ((cap_png, style), (mask_png, "mask")):
        subprocess.run([CHROME, "--headless", "--disable-gpu", "--hide-scrollbars", f"--user-data-dir={profile}",
                        "--force-device-scale-factor=1", f"--window-size={w},{h}", "--default-background-color=00000000",
                        "--virtual-time-budget=2000", f"--screenshot={png}", f"file://{here}/caption.html#{look}"],
                       capture_output=True, check=True)

# 3. source frames, consumed in order (each clip continues where it left off)
fps = 30
# laptop take frames to never show: looks up at the camera (66-92), looks sideways (128-160)
SKIPS = [(66, 93), (128, 161)]
parts, li, pi = [], 0, 9  # phone take starts 0.3 s in
for kind, n in segs:
    if kind == "L":
        for a, b in SKIPS:
            if li < b and li + n > a:
                li = b
        parts.append((0, li, n)); li += n
    else:
        parts.append((1, pi, n)); pi += n
assert li <= 280 and pi <= 194, (li, pi)  # stay inside the 9.33 s / 6.47 s takes

fc = [f"[{src}:v]trim=start_frame={a}:end_frame={a + n},setpts=PTS-STARTPTS,"
      f"scale={W}:{H},setsar=1,fps={fps}[s{k}]" for k, (src, a, n) in enumerate(parts)]
fc.append("".join(f"[s{k}]" for k in range(len(parts))) + f"concat=n={len(parts)}:v=1:a=0[cut]")
if FROSTED:  # frosted glass: blurred copy of the footage, cut to the box shape, under the caption
    fc.append(f"[cut]split[c0][c1];[c1]crop={w}:{h}:{x}:{y},gblur=sigma=14[bl];[4:v]format=gray[m];"
              f"[bl][m]alphamerge[fr];[c0][fr]overlay={x}:{y}[bg]")
fc.append(f"[{'bg' if FROSTED else 'cut'}][3:v]overlay={x}:{y}[v]")
subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", laptop, "-i", phone, "-i", ref, "-i", cap_png, "-i", mask_png,
                "-filter_complex", ";".join(fc), "-map", "[v]", "-map", "2:a",
                "-c:v", "libx264", "-crf", "17", "-preset", "slow", "-pix_fmt", "yuv420p",
                "-c:a", "aac", "-b:a", "192k", "-shortest", "-movflags", "+faststart", out], check=True)
print("segments", len(segs), "->", out)
