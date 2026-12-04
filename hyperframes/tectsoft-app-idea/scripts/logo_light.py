"""Light-background logo: recolour the white parts of the TECTSOFT logo to ink, keep the blue.

Run: python scripts/logo_light.py   (writes assets/images/*-light.png)
"""
import os
import numpy as np
from PIL import Image

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
INK = np.array([30, 34, 48], float)  # #1E2230

for name in ("tectsoft-mark", "tectsoft-wordmark"):
    im = np.asarray(Image.open(os.path.join(ROOT, f"assets/images/{name}.png")).convert("RGBA")).astype(float)
    rgb = im[..., :3]
    sat = rgb.max(-1) - rgb.min(-1)
    w = np.clip(1 - sat / 90, 0, 1)[..., None]  # 1 = white/grey part, 0 = blue part
    im[..., :3] = rgb * (1 - w) + INK * w
    out = os.path.join(ROOT, f"assets/images/{name}-light.png")
    Image.fromarray(im.astype(np.uint8)).save(out)
    assert Image.open(out).size == Image.open(os.path.join(ROOT, f"assets/images/{name}.png")).size
    print("wrote", out)
