"""r10 -> framed-photos/: one photo at a time in a centred frame on black, warm film look, a cut every 0.2 s
(cut times measured from refs/r10.mp4; its audio kept). TECTSOFT end card over the last 1.4 s."""
import os
from PIL import Image, ImageEnhance
import hf

CUTS = [0, .2, .4, .6, .8, 1.2, 1.4, 1.8, 2.0, 2.2, 2.4, 2.6, 2.8, 3.0, 3.2, 3.4, 3.6, 3.8, 4.0, 4.2, 4.4, 4.6, 4.8, 5.0, 5.4, 5.6, 5.8, 6.0, 6.2, 6.4]
DUR, END = 7.87, 6.45
PHOTOS = """1993 0959 2061 0914 0846 2230 0874 0831 2063 2141 0960 2316 0838 2052 1009 0853 2104 2236 0885 2203
0958 0841 2272 0898 2057 0989 1865 0956 2346 2282""".split()


def warm(n):
    """Warm, slightly punchy print look like the reference (baked into the file, not a CSS filter)."""
    out = os.path.join(hf.MEDIA, "gen", f"warm_{n}.jpg")
    if os.path.exists(out): return
    im = Image.open(os.path.join(hf.MEDIA, "photos", f"IMG_{n}.jpg")).convert("RGB")
    im.thumbnail((1100, 1100))
    im = ImageEnhance.Contrast(im).enhance(1.12)
    r, g, b = im.split()
    r = r.point(lambda v: min(255, int(v * 1.08 + 10)))
    g = g.point(lambda v: min(255, int(v * 1.0 + 4)))
    b = b.point(lambda v: int(v * 0.84))
    im = ImageEnhance.Color(Image.merge("RGB", (r, g, b))).enhance(0.9)
    im.save(out, quality=90)


body, js = [], []
ends = CUTS[1:] + [END]
for i, (n, a, b) in enumerate(zip(PHOTOS, CUTS, ends)):
    warm(n)
    w, h = Image.open(os.path.join(hf.MEDIA, "gen", f"warm_{n}.jpg")).size
    fw = 842; fh = round(fw * h / w)
    body.append(f'      <img id="p{i}" class="clip ph" src="assets/gen/warm_{n}.jpg" alt="" data-start="{a}" data-duration="{round(b - a, 3)}" data-track-index="1"'
                f' style="width:{fw}px;height:{fh}px;left:{(1080 - fw) // 2}px;top:{(1920 - fh) // 2}px" />')
css = ".ph { position: absolute; object-fit: cover; }"
hf.write_project("r10-framed", dur=DUR, body="\n".join(body), css=css, js="\n".join(js), audio="r10.wav", endcard=(END, round(DUR - END, 2)))
print("ok")
