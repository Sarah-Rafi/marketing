"""Crop the SOFTEC orientation photos (Drive folder) into reel assets.

f_<name>.jpg: 1080x1920 full-bleed, centred on the subject.  c_<name>.jpg: polaroid card crop.
Run: python3 scripts/prep.py <folder with the Drive photos>
"""
import os
import sys

from PIL import Image, ImageOps

SRC = sys.argv[1]
OUT = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "assets/images/photos")
# name: (file, full-bleed centre x, centre y, crop height as a fraction of the photo, card aspect w/h)
PHOTOS = {
    "handover": ("image011.jpeg", 0.52, 0.5, 1.0, 3 / 4),
    "handover2": ("image0.jpeg", 0.5, 0.5, 1.0, 3 / 4),
    "mugs": ("IMG_1958.jpg", 0.617, 0.70, 0.55, 3 / 2),
    "podium": ("DSC_0104.jpg", 0.5, 0.5, 1.0, 3 / 4),
    "speaker": ("DSC_0078.jpg", 0.78, 0.5, 1.0, 3 / 2),
    "crew": ("IMG_7469.JPG", 0.5, 0.5, 1.0, 3 / 2),
    "crew2": ("IMG_7480.JPG", 0.5, 0.5, 1.0, 3 / 2),
    "clap": ("DSC_0060.jpg", 0.33, 0.5, 1.0, 3 / 2),
    "crowd": ("IMG_2236.JPG", 0.45, 0.5, 1.0, 3 / 2),
    "crowd2": ("DSC_0095.jpg", 0.5, 0.5, 1.0, 3 / 4),
    "jam": ("DSC_0913.jpg", 0.55, 0.5, 1.0, 3 / 2),
}


def crop(im, aspect, cx, cy, hfrac):
    W, H = im.size
    h = H * hfrac
    w = h * aspect
    if w > W:  # too wide for the photo: shrink to fit
        w, h = W, W / aspect
    x0 = min(max(cx * W - w / 2, 0), W - w)
    y0 = min(max(cy * H - h / 2, 0), H - h)
    return im.crop((round(x0), round(y0), round(x0 + w), round(y0 + h)))




os.makedirs(OUT, exist_ok=True)
for name, (f, cx, cy, hf, card) in PHOTOS.items():
    im = ImageOps.exif_transpose(Image.open(os.path.join(SRC, f))).convert("RGB")
    crop(im, 9 / 16, cx, cy, hf).resize((1080, 1920), Image.LANCZOS).save(f"{OUT}/f_{name}.jpg", quality=86)
    c = crop(im, card, 0.5, 0.5, 1.0)
    c.thumbnail((1400, 1400), Image.LANCZOS)
    c.save(f"{OUT}/c_{name}.jpg", quality=86)
    print(name, im.size, "->", c.size)
