# Renders the "Aren't you scared..." caption as a 720x1280 transparent PNG (Optima Bold, curly quotes from Marion Bold).
# usage: caption.py out.png [size x base1 base2] [ref.png -> also writes out_cmp.png overlay check]
from PIL import Image, ImageDraw, ImageFont, ImageFilter
import sys
out = sys.argv[1]
size, x, b1, b2 = (float(v) for v in (sys.argv[2:6] if len(sys.argv) > 5 else (36, 156, 326, 365)))  # reference sits at baselines 463/502; raised 137 px so it clears our presenter's head
def face(path, style, sz):
    for i in range(20):
        f = ImageFont.truetype(path, sz, index=i)
        if f.getname()[1] == style:
            return f
    raise SystemExit(f"no {style} in {path}")
body = face("/System/Library/Fonts/Optima.ttc", "Bold", int(round(size)))
quote = face("/System/Library/Fonts/Supplemental/Marion.ttc", "Bold", int(round(size)))
lines = [(b1, "“Aren’t you scared that"), (b2, "AI will replace your job?”")]
W, H = 720, 1280
txt = Image.new("L", (W, H), 0)
d = ImageDraw.Draw(txt)
for base, s in lines:
    cx = x
    for ch in s:
        f = quote if ch in "“”’" else body
        d.text((cx, base), ch, font=f, fill=255, anchor="ls")
        cx += f.getlength(ch)
shadow = txt.filter(ImageFilter.GaussianBlur(2.5)).point(lambda v: int(v * 0.55))
img = Image.new("RGBA", (W, H), (0, 0, 0, 0))
img.paste((0, 0, 0, 255), (0, 1), shadow)
img.paste((255, 255, 255, 255), (0, 0), txt)
img.save(out)
if len(sys.argv) > 6:
    ref = Image.open(sys.argv[6]).convert("RGB")
    red = Image.new("RGBA", (W, H), (255, 0, 0, 0)); red.putalpha(txt.point(lambda v: v // 2))
    ref = ref.convert("RGBA"); ref.alpha_composite(red)
    ref.crop((140, 420, 570, 520)).resize((1290, 300)).save(out.replace(".png", "_cmp.png"))
