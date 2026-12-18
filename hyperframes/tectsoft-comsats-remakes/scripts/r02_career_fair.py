"""r02 -> career-fair/: booth shot tilts down and freezes in black-and-white, colour cutouts of the TECTSOFT merch pop on as
stickers, then "COMSATS / Career Fair" title over hard cuts. Cut times measured from refs/r02.mp4 (audio kept). End card last."""
from PIL import Image, ImageOps, ImageEnhance
import hf, plate

DUR, END = 26.93, 25.40
CUTS = [1.96, 2.68, 3.36, 4.28, 4.80, 5.36, 5.88, 6.48, 7.00, 7.52, 8.04, 8.68, 9.24, 9.72, 10.40, 11.00, 11.48, 11.84, 12.36, 13.28,
        13.76, 14.36, 14.80, 15.52, 16.08, 16.56, 17.12, 18.04, 18.64, 19.44, 20.04, 20.52, 20.92, 21.36, 21.84, 22.28, 22.76, 23.20,
        23.64, 24.36, 24.96]
SHOTS = [("0959", 0), ("0850", 3), ("0962", 1), ("0824", .5), ("0838", 0), ("0912", 1), ("2063", 0), ("0864", 12), ("0951", 5),
         ("0852", 6), ("2230", 0), ("0929", 2), ("0997", 2), ("1790", 0), ("0966", 6), ("2140", 0), ("0855", 3), ("1881", .3),
         ("0846", 0), ("0990", 9), ("0865", 8), ("2057", 0), ("0904", 6), ("1852", 0), ("0963", 3), ("0857", 3), ("2269", 0),
         ("1002", 2), ("0911", 4), ("0958", 0), ("0995", 7), ("0851", 5), ("2104", 0), ("0969", 3), ("1005", 8), ("0914", 0),
         ("0930", 12), ("2348", 0), ("0837", 40), ("1994", 0), ("0905", 8)]
photo = lambda n: not n.startswith(("08", "09", "10", "18")) or n in ("0959", "0838", "0846", "0958", "0914", "1790", "1852", "1994")
kw = {n: (dict(zoom=(1.0, 1.05), focus=(0.5, 0.35)) if photo(n) else dict(at=a)) for n, a in SHOTS}
shots = plate.from_cuts(CUTS, END, [n for n, _ in SHOTS], **kw)
for s in shots: s["t"] -= CUTS[0]
plate.build(shots, f"{hf.MEDIA}/gen/r02_plate.mp4")

# opening: the booth photo (colour), and the same frame in black-and-white for the freeze
im = Image.open(f"{hf.MEDIA}/photos/IMG_0807.jpg").convert("RGB")
im.save(f"{hf.MEDIA}/gen/r02_booth.jpg", quality=92)
ImageEnhance.Contrast(ImageOps.grayscale(im)).enhance(1.1).convert("RGB").save(f"{hf.MEDIA}/gen/r02_booth_bw.jpg", quality=92)

STICK = [("s1", "IMG_0786", 0.33, 30, 120, 500, -6), ("s2", "IMG_0794", 0.80, 640, 70, 360, 7),
         ("s3", "IMG_0782", 1.25, 60, 880, 330, -4), ("s4", "IMG_0791", 1.60, 580, 1020, 450, 5)]
body = f"""
      <div id="tilt" class="clip" data-start="0" data-duration="0.33" data-track-index="1"><img id="tilt-img" class="cover" src="assets/gen/r02_booth.jpg" alt="TECTSOFT booth" /></div>
      <img id="bw" class="clip full" src="assets/gen/r02_booth_bw.jpg" alt="TECTSOFT booth" data-start="0.33" data-duration="{CUTS[0] - 0.33:.2f}" data-track-index="2" />"""
for i, (id_, n, t, x, y, w, r) in enumerate(STICK):
    body += (f'\n      <div id="{id_}" class="clip st" data-start="{t}" data-duration="{CUTS[0] - t:.2f}" data-track-index="{3 + i}" style="left:{x}px;top:{y}px;width:{w}px">'
             f'<img id="{id_}-i" src="assets/cutouts/{n}.png" alt="TECTSOFT merch" style="transform:rotate({r}deg)" /></div>')
body += f"""
      <video id="plate" class="clip full" src="assets/gen/r02_plate.mp4" data-start="{CUTS[0]}" data-duration="{END - CUTS[0]:.2f}" data-track-index="8" muted playsinline></video>
      <div id="title" class="clip" data-start="{CUTS[0]}" data-duration="{4.28 - CUTS[0]:.2f}" data-track-index="9">
        <div id="t-big">COMSATS</div>
        <div id="t-tag">Career Fair</div>
      </div>"""
css = """
#tilt { position: absolute; inset: 0; overflow: hidden; }
#tilt-img { position: absolute; left: 0; top: 0; width: 1080px; height: 1920px; object-fit: cover; }
.cover { object-fit: cover; }
.st { position: absolute; }
.st img { width: 100%; height: auto; filter: drop-shadow(0 10px 18px rgba(0,0,0,.35)); }
#title { position: absolute; left: 0; right: 0; top: 150px; text-align: center; }
#t-big { display: inline-block; font: 700 205px/0.95 "Oswald", sans-serif; color: #0a6fce; letter-spacing: -0.01em;
         text-shadow: 6px 6px 0 #ffffff; }
#t-tag { position: absolute; left: 470px; top: 196px; padding: 6px 26px 12px; background: #3c94dd; color: #fff;
         font: italic 700 70px/1 "Playfair Display", serif; border-radius: 8px; }"""
js = f"""
      tl.fromTo("#tilt-img", {{ y: 150, scale: 1.16 }}, {{ y: 0, scale: 1, duration: 0.33, ease: "power1.out" }}, 0);"""
for id_, n, t, x, y, w, r in STICK:
    js += f'\n      tl.fromTo("#{id_}-i", {{ scale: 0.6, opacity: 0 }}, {{ scale: 1, opacity: 1, duration: 0.16, ease: "back.out(2)" }}, {t});'
js += f"""
      tl.fromTo("#t-big", {{ scale: 0.92, opacity: 0 }}, {{ scale: 1, opacity: 1, duration: 0.18, ease: "power3.out" }}, {CUTS[0]});
      tl.fromTo("#t-tag", {{ clipPath: "inset(0 100% 0 0)" }}, {{ clipPath: "inset(0 0% 0 0)", duration: 0.25, ease: "power2.out" }}, 2.45);"""
hf.write_project("r02-career-fair", dur=DUR, body=body, css=css, js=js, audio="r02.wav", endcard=(END, round(DUR - END, 2)))
print("ok")
