"""Cut the TECTSOFT mug out of the merch-table photo (IMG_1958.jpg) with a hand-traced outline.

The handle is partly hidden behind a neighbouring mug in the photo; that part is repainted in the handle's blue.
Run: python3 scripts/mug_cutout.py <folder with the Drive photos>   -> assets/images/mug.png (+ prints its place in f_mugs.jpg)
"""
import math
import os
import sys
from PIL import Image, ImageDraw, ImageFilter
from PIL import ImageOps

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CX, CY = 2780, 1980  # crop origin in the original photo
src = ImageOps.exif_transpose(Image.open(os.path.join(sys.argv[1], "IMG_1958.jpg"))).convert("RGB")
im = src.crop((CX, CY, CX + 700, CY + 840))
W, H = im.size
body = Image.new("L", (W, H), 0)
d = ImageDraw.Draw(body)
top = [(410 + 262 * math.cos(t), 142 + 62 * math.sin(t)) for t in [math.pi + k * math.pi / 40 for k in range(41)]]  # back half of rim
left = [(150, 150), (151, 300), (153, 420), (160, 550), (178, 650), (212, 750), (240, 793)]
bottom = [(300, 800), (410, 803), (520, 800), (585, 793)]
right = [(600, 750), (630, 650), (655, 550), (668, 450), (672, 300), (672, 150)]
d.polygon(top + [(672, 150)] + right[::-1] + bottom[::-1] + left[::-1], fill=255)
handle_pts = [(150, 160), (110, 157), (60, 162), (30, 174), (18, 195), (22, 240), (35, 300), (55, 360), (75, 405), (100, 470), (125, 540), (148, 600), (168, 645),
              (176, 600), (162, 540), (142, 480), (120, 420), (102, 380), (86, 330), (73, 280), (64, 240), (68, 218), (92, 208), (152, 212)]
handle = Image.new("L", (W, H), 0)
ImageDraw.Draw(handle).polygon(handle_pts, fill=255)
# repaint the handle where the white mug / wood hides it, from the handle's own blue
px = im.load()
hp = handle.load()
blue = (38, 52, 178)
for y in range(H):
    for x in range(0, 200):
        if hp[x, y]:
            r, g, b = px[x, y]
            if not (b > r + 50 and b > g + 40):
                shade = 0.85 + 0.15 * math.sin((x + y) / 60)
                px[x, y] = tuple(int(c * shade) for c in blue)
alpha = Image.new("L", (W, H), 0)
alpha.paste(255, mask=body)
alpha.paste(255, mask=handle)
alpha = alpha.filter(ImageFilter.GaussianBlur(1.2))
out = im.convert("RGBA")
out.putalpha(alpha)
box = out.getbbox()
out = out.crop(box)
out.save(os.path.join(ROOT, "assets/images/mug.png"))
# where it sits in assets/images/photos/f_mugs.jpg (prep.py: 9:16 crop, x0 2663.9, y0 1468.8, scale 1080/1069.2)
k = 1080 / 1069.2
print("mug in f_mugs: left %.0f top %.0f width %.0f height %.0f" % ((CX + box[0] - 2663.9) * k, (CY + box[1] - 1468.8) * k, out.width * k, out.height * k))
