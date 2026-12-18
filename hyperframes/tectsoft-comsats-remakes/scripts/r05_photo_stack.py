"""r05 -> photo-stack/: "we took a lot of pictures" — prints land on a pile in the centre every 0.3 s between < > arrows and
small stars, change times measured from refs/r05.mp4 (audio kept). Navy ground instead of the reference's wood. End card last."""
import math
from PIL import Image
import hf

DUR, END = 5.66, 4.40
T = [0, .33, .63, .93, 1.20, 1.50, 1.80, 2.07, 2.37, 2.67, 2.93, 3.23, 3.53, 3.80, 4.10]
PH = "1790 0786 2232 0846 2061 0881 0838 2270 0794 0959 2316 0885 0808 2346 1994".split()
jit = lambda i, k: math.sin(i * 12.9898 + k * 78.233) * 0.5 + math.sin(i * 4.1 + k * 1.7) * 0.5  # deterministic -1..1

body = ['      <div id="ground"></div>']
for i, (n, t) in enumerate(zip(PH, T)):
    w, h = Image.open(f"{hf.MEDIA}/photos/IMG_{n}.jpg").size
    fw = 560 if h >= w else 640
    fh = round(fw * h / w)
    x, y = 540 - fw / 2 + jit(i, 1) * 18, 960 - fh / 2 + jit(i, 2) * 14
    body.append(f'      <img id="p{i}" class="clip pr" src="assets/photos/IMG_{n}.jpg" alt="" data-start="{t}" data-duration="{END - t:.2f}" data-track-index="{i + 1}"'
                f' style="left:{x:.0f}px;top:{y:.0f}px;width:{fw}px;height:{fh}px;z-index:{i + 1};transform:rotate({jit(i, 3) * 5:.1f}deg)" />')
words = [("we took", 300, 470), ("a lot", 640, 470), ("of", 300, 1430), ("pictures", 640, 1430)]
body += [f'      <div class="wd" style="left:{x}px;top:{y}px">{t}</div>' for t, x, y in words]
body += ['      <div class="ar" style="left:90px">&lt;</div>', '      <div class="ar" style="left:930px">&gt;</div>']
stars = [(120, 300, 26, "#afc3da"), (840, 420, 22, "#7fd0ff"), (150, 760, 18, "#afc3da"), (930, 1160, 26, "#7fd0ff"), (170, 1560, 22, "#afc3da"),
         (720, 1590, 18, "#afc3da"), (930, 1790, 26, "#7fd0ff"), (420, 1760, 16, "#afc3da"), (980, 680, 16, "#afc3da")]
for i, (x, y, s, c) in enumerate(stars):
    body.append(f'      <svg class="star" style="left:{x}px;top:{y}px" width="{s}" height="{s}" viewBox="0 0 10 10"><path d="M5 0 L6.2 3.8 L10 5 L6.2 6.2 L5 10 L3.8 6.2 L0 5 L3.8 3.8 Z" fill="{c}" /></svg>')
css = """
#ground { position: absolute; inset: 0; background: radial-gradient(120% 80% at 50% 45%, #0b2547 0%, #06162b 60%, #040d1c 100%); }
.pr { position: absolute; object-fit: cover; box-shadow: 0 10px 28px rgba(0,0,0,.45); outline: 1px solid rgba(255,255,255,.08); }
.wd { position: absolute; font: 400 34px/1 "Inter", sans-serif; color: #fff; letter-spacing: 0.01em; }
.ar { position: absolute; top: 925px; font: 300 64px/1 "Inter", sans-serif; color: #fff; }
.star { position: absolute; opacity: .9; }"""
js = "\n".join(f'      tl.fromTo("#p{i}", {{ scale: 1.06 }}, {{ scale: 1, duration: 0.08, ease: "power2.out" }}, {t});' for i, t in enumerate(T))
hf.write_project("r05-photo-stack", dur=DUR, body="\n".join(body), css=css, js=js, audio="r05.wav", endcard=(END, round(DUR - END, 2)))
print("ok")
