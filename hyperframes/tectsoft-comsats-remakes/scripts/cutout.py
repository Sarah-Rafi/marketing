"""photo + Vision mask (scripts/lift.swift) -> RGBA cutout cropped to the subject.
Run: python3 scripts/cutout.py IMG_0786 [IMG_...]   -> media/cutouts/IMG_0786.png"""
import sys
from PIL import Image, ImageFilter
for n in sys.argv[1:]:
    im = Image.open(f"media/photos/{n}.jpg").convert("RGB")
    m = Image.open(f"media/masks/{n}.png").convert("L").resize(im.size)
    m = m.filter(ImageFilter.MinFilter(3)).filter(ImageFilter.GaussianBlur(1.2))  # pull the edge in a hair so no backdrop halo shows
    im.putalpha(m)
    box = m.point(lambda v: 255 if v > 24 else 0).getbbox()
    im.crop(box).save(f"media/cutouts/{n}.png")
    print(n, box)
