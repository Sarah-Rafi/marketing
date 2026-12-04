"""Cut the TECTSOFT mug and diary out of the gallery photo (two phone shots side by side, 1145x824).

Writes assets/images/kit_mug.png, kit_diary.png (cutouts) and kit_mug_photo.jpg, kit_diary_photo.jpg
(the same crops with their desk, for the photo -> cutout transition), and prints each cutout's offset in its photo.
The mug: blue key + filled logo; the fingers hide the top of the handle, so that stretch is repainted in the handle's blue.
The diary: its fitted outline (a near-rectangle, rounded on the opening side), since its lower-left lies in shadow.
Run: python3 scripts/kit_cutout.py "<WhatsApp Image 2026-11-24 at 2.30.16 PM.jpeg>"   (needs numpy, Pillow, scipy)
"""
import os
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFilter
from scipy import ndimage as nd

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "assets/images")
src = Image.open(sys.argv[1]).convert("RGB")
assert src.size == (1145, 824), src.size
px = np.asarray(src).astype(int)
r, g, b = px[..., 0], px[..., 1], px[..., 2]
blue = (b > r + 40) & (b > g + 20) & (b > 80)
lab, _ = nd.label(blue)


def save(img, mask, box, name):
    """Crop to box, sharpen lightly, soften the matte edge, write cutout + photo."""
    x0, y0, x1, y1 = box
    photo = img.crop(box)
    sharp = photo.filter(ImageFilter.UnsharpMask(radius=2, percent=70, threshold=2))
    a = Image.fromarray((mask[y0:y1, x0:x1] * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(0.9))
    cut = sharp.convert("RGBA")
    cut.putalpha(a)
    bb = cut.getbbox()
    cut.crop(bb).save(os.path.join(OUT, f"kit_{name}.png"))
    photo.filter(ImageFilter.UnsharpMask(radius=2, percent=50, threshold=2)).save(os.path.join(OUT, f"kit_{name}_photo.jpg"), quality=92)
    print(f"{name}: photo {photo.size}, cutout {cut.crop(bb).size} at ({bb[0]}, {bb[1]}) in the photo")


# ---- mug (left shot): body + visible handle pieces, logo holes filled, hidden handle stretch repainted ----
sizes = nd.sum(blue, lab, range(1, lab.max() + 1))
boxes = nd.find_objects(lab)
keep = [i + 1 for i, (s_, bx) in enumerate(zip(sizes, boxes)) if s_ > 1000 and bx[1].stop < 525]  # body (+ handle stub) and the lower handle stroke
assert len(keep) == 2, keep
mug = np.isin(lab, keep)
mug = nd.binary_fill_holes(nd.binary_closing(mug, iterations=2))
img = src.copy()
handle = Image.new("L", src.size, 0)
ImageDraw.Draw(handle).line([(116, 178), (90, 182), (62, 198), (46, 222), (40, 250), (41, 278), (48, 292)], fill=255, width=15, joint="curve")
hm = np.asarray(handle) > 0
paint = hm & ~mug
ys, xs = np.nonzero(paint)
shade = 0.9 + 0.1 * np.sin((xs + ys) / 18.0)  # a little life in the flat repaint
arr = np.asarray(img).copy()
arr[ys, xs] = (np.array([47, 65, 128]) * shade[:, None]).astype(np.uint8)
img = Image.fromarray(arr)
mug = mug | hm
save(img, mug, (28, 40, 420, 490), "mug")

# ---- diary (right shot): fitted quad, rounded on the right, plus the elastic band ----
TL, TR, BR, BL, R = (741, 218), (1078, 215), (1078, 724), (733, 712), 16
sm = 4  # supersample the outline
poly = Image.new("L", (1145 * sm, 824 * sm), 0)
d = ImageDraw.Draw(poly)
pts = [TL, (TR[0] - R, TR[1])]
pts += [(TR[0] - R + R * np.sin(t), TR[1] + R - R * np.cos(t)) for t in np.linspace(0, np.pi / 2, 8)]
pts += [(BR[0], BR[1] - R)]
pts += [(BR[0] - R + R * np.cos(t), BR[1] - R + R * np.sin(t)) for t in np.linspace(0, np.pi / 2, 8)]
pts += [BL]
d.polygon([(x * sm, y * sm) for x, y in pts], fill=255)
diary = np.asarray(poly.resize((1145, 824), Image.LANCZOS)) > 127
bandbox = np.zeros_like(blue)
bandbox[440:510, 1074:1100] = True
diary = diary | (blue & bandbox)
save(src, diary, (690, 160, 1125, 780), "diary")
