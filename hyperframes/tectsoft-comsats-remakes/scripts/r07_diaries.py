"""r07 -> diaries/: three stacked landscape strips, all switching together on the reference's cuts (1.40 s, 3.07 s, measured
from refs/r07.mp4, audio kept), a tiny "career fair diaries" caption in the middle. Short TECTSOFT end card at the end."""
import hf, plate

DUR, END = 4.80, 3.90
SEG = [0, 1.40, 3.07]
ROWS = [  # (clip, offset, vertical focus) per segment, top/middle/bottom
    [("0879", .5, .62), ("0862", 1.5, .55), ("0990", 3.0, .42)],
    [("0850", 0.3, .45), ("0864", 4.0, .5), ("0852", 6.0, .4)],
    [("1881", .0, .72), ("0904", 3.0, .55), ("0837", 30.0, .3)],
]
body = []
for r, row in enumerate(ROWS):
    shots = plate.from_cuts(SEG, END, [n for n, _, _ in row], **{n: dict(at=a, focus=(0.5, f)) for n, a, f in row})
    plate.build(shots, f"{hf.MEDIA}/gen/r07_row{r}.mp4", w=1080, h=640)
    body.append(f'      <video id="row{r}" class="clip row" src="assets/gen/r07_row{r}.mp4" data-start="0" data-duration="{END}" data-track-index="{r + 1}" muted playsinline style="top:{r * 640}px"></video>')
body.append(f'      <div id="cap" class="clip" data-start="0" data-duration="{END}" data-track-index="4">career fair diaries</div>')
css = """
.row { position: absolute; left: 0; width: 1080px; height: 640px; object-fit: cover; }
#cap { position: absolute; left: 0; right: 0; top: 944px; text-align: center; font: 600 28px/1 "Inter", sans-serif; color: #fff;
       text-shadow: 0 1px 4px rgba(0,0,0,.55); }"""
hf.write_project("r07-diaries", dur=DUR, body="\n".join(body), css=css, audio="r07.wav", endcard=(END, round(DUR - END, 2)))
print("ok")
