"""r08 -> title-build/: "COMSATS / Lahore / Job / FAIR" builds a word per cut over the first four shots (Trajan-style caps),
then quick hard cuts. Cut times measured from refs/r08.mp4 (audio kept). TECTSOFT end card at the end."""
import hf, plate

DUR, END = 8.10, 6.83
CUTS = [0, .70, 1.37, 1.90, 2.60, 2.77, 2.93, 3.10, 3.27, 3.57, 3.83, 4.23, 4.50, 4.77, 5.17, 5.43, 5.57, 5.73, 5.97, 6.20, 6.63]
SHOTS = [("0901", 2.0), ("0962", 4.0), ("1881", 0.0), ("0905", 6.0), ("0903", 2.0), ("0910", 5.0), ("2061", 0), ("0963", 1.0),
         ("2230", 0), ("0879", 1.0), ("0857", 1.0), ("0970", 1.0), ("1004", 3.0), ("0959", 0), ("0864", 10.0), ("0912", 6.0),
         ("0931", 3.0), ("0990", 6.0), ("2316", 0), ("0997", 8.0), ("0969", 1.0)]
extra = {"2061": dict(focus=(0.5, 0.35)), "2230": dict(focus=(0.5, 0.3)), "0959": dict(focus=(0.5, 0.3)), "2316": dict(focus=(0.5, 0.4))}
shots = plate.from_cuts(CUTS, END, [n for n, _ in SHOTS], **{n: dict(at=a, **extra.get(n, {})) for n, a in SHOTS})
plate.build(shots, f"{hf.MEDIA}/gen/r08_plate.mp4")

lines = [("w1", "COMSATS", 0, 460, 76), ("w2", "Lahore", .70, 575, 76), ("w3", "Job", 1.37, 690, 76), ("w4", "Fair", 1.90, 800, 136)]
body = f"""
      <video id="plate" class="clip full" src="assets/gen/r08_plate.mp4" data-start="0" data-duration="{END}" data-track-index="1" muted playsinline></video>"""
for i, (id_, word, t, top, size) in enumerate(lines):
    body += f'\n      <div id="{id_}" class="clip w" data-start="{t}" data-duration="{2.60 - t:.2f}" data-track-index="{2 + i}" style="top:{top}px;font-size:{size}px">{word}</div>'
css = """
.w { position: absolute; left: 0; right: 0; text-align: center; font-family: "Cinzel", serif; font-weight: 700; line-height: 1;
     color: #f4f8fd; letter-spacing: 0.02em; text-shadow: 0 0 22px rgba(4, 13, 28, 0.8), 0 2px 5px rgba(4, 13, 28, 0.7); }"""
hf.write_project("r08-title-build", dur=DUR, body=body, css=css, audio="r08.wav", endcard=(END, round(DUR - END, 2)))
print("ok")
