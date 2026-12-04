"""Crop the six collage photos (same set as ~/Downloads/Collage.png, from the Drive originals) to their exact boxes.
Run: python3 scripts/prep.py <folder with the Drive photos>
Hero and mugs are cropped tighter so the TECTSOFT mug leads the frame.
"""
import os
import sys

from PIL import Image, ImageOps

SRC = sys.argv[1]
OUT = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "assets/images")
# name: (file, box w, box h, centre x, centre y, crop height fraction, mug position in the original or None)
BOXES = {
    "hero": ("image011.jpeg", 855, 1140, 0.52, 0.62, 0.82, (0.52, 0.73)),
    "crew": ("IMG_7469.JPG", 1095, 555, 0.5, 0.55, 1.0, None),
    "mugs": ("IMG_1958.jpg", 1095, 555, 0.617, 0.66, 0.3, (0.617, 0.70)),
    "clap": ("DSC_0060.jpg", 975, 620, 0.42, 0.5, 1.0, None),
    "jam": ("DSC_0913.jpg", 975, 620, 0.5, 0.6, 1.0, None),
}


for name, (f, bw, bh, cx, cy, hf, mug) in BOXES.items():
    im = ImageOps.exif_transpose(Image.open(os.path.join(SRC, f))).convert("RGB")
    W, H = im.size
    h = H * hf
    w = h * bw / bh
    if w > W:
        w, h = W, W * bh / bw
    x0 = min(max(cx * W - w / 2, 0), W - w)
    y0 = min(max(cy * H - h / 2, 0), H - h)
    im.crop((round(x0), round(y0), round(x0 + w), round(y0 + h))).resize((bw * 2 // 2, bh), Image.LANCZOS).save(f"{OUT}/{name}.jpg", quality=90)
    if mug:
        print(name, "mug at", round((mug[0] * W - x0) / w * bw), round((mug[1] * H - y0) / h * bh))
