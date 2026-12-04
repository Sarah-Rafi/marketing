"""Sharpen the mug cutout and bake the merch-scene backdrop (the sponsor table, heavily blurred and dimmed).

The table photo crossfades into this backdrop, so the mug scene reads as a focus pull instead of a cut to white.
Run: python3 scripts/backdrop.py   (after mug_cutout.py / prep.py)
"""
import os

from PIL import Image, ImageDraw, ImageEnhance, ImageFilter

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
IMG = os.path.join(ROOT, "assets/images")

mug = Image.open(os.path.join(IMG, "mug.png"))
rgb = mug.convert("RGB").filter(ImageFilter.UnsharpMask(radius=2, percent=90, threshold=2))
rgb.putalpha(mug.getchannel("A"))
rgb.save(os.path.join(IMG, "mug_sharp.png"))

bg = Image.open(os.path.join(IMG, "photos/f_mugs.jpg")).convert("RGB").filter(ImageFilter.GaussianBlur(48))
bg = ImageEnhance.Brightness(ImageEnhance.Color(bg).enhance(0.6)).enhance(0.62)
# soft warm spotlight behind the mug, dark edges
W, H = bg.size
glow = Image.new("L", (W, H), 0)
ImageDraw.Draw(glow).ellipse((W * 0.5 - 520, 960 - 620, W * 0.5 + 520, 960 + 620), fill=110)
glow = glow.filter(ImageFilter.GaussianBlur(160))
bg = Image.composite(Image.new("RGB", (W, H), (236, 222, 200)), bg, glow)
vig = Image.new("L", (W, H), 0)
ImageDraw.Draw(vig).rectangle((0, 0, W, H), fill=150)
ImageDraw.Draw(vig).ellipse((-260, 160, W + 260, H - 160), fill=0)
vig = vig.filter(ImageFilter.GaussianBlur(220))
bg = Image.composite(Image.new("RGB", (W, H), (20, 18, 16)), bg, vig)
bg.save(os.path.join(IMG, "backdrop.jpg"), quality=92)
