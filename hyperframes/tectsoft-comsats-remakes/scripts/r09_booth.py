"""r09 -> booth-montage/: straight hard-cut montage of booth clips, cut times measured from refs/r09.mp4 (its audio kept),
small two-line serif caption over the first two shots like the reference; TECTSOFT end card at the end."""
import hf, plate

CUTS = [0, .13, .27, .37, .50, .77, .90, 1.03, 1.13, 1.27, 1.37, 1.50, 1.67, 2.50, 3.10, 3.57, 4.10, 4.57, 5.07, 5.50, 6.00, 6.47, 7.00, 7.37, 7.90]
DUR, END = 9.56, 8.2
SHOTS = [("0879", .6), ("0880", .2), ("0862", 1.0), ("0861", .2), ("0857", .5), ("0824", .5), ("0850", 1.0), ("0851", 2.0),
         ("0855", 1.0), ("0912", 2.0), ("0864", 5.0), ("0865", 3.0), ("0904", 2.0), ("0951", 3.0), ("0962", 2.0), ("0990", 2.0),
         ("0997", 4.0), ("1001", 3.0), ("0966", 2.0), ("0852", 3.0), ("0930", 5.0), ("1003", 2.0), ("0970", 2.0), ("0837", 10.0), ("0905", 3.0)]
shots = plate.from_cuts(CUTS, END, [n for n, _ in SHOTS], **{n: {"at": a} for n, a in SHOTS})
plate.build(shots, f"{hf.MEDIA}/gen/r09_plate.mp4")

body = f"""
      <video id="plate" class="clip full" src="assets/gen/r09_plate.mp4" data-start="0" data-duration="{END}" data-track-index="1" muted playsinline></video>
      <div id="cap" class="clip" data-start="0" data-duration="0.27" data-track-index="2">COMSATS Lahore<br />Job Fair</div>"""
css = """
#cap { position: absolute; left: 36px; top: 1530px; width: 520px; text-align: center; font: 500 40px/1.25 "EB Garamond", serif;
       color: #d5e2f1; text-shadow: 0 1px 3px rgba(0,0,0,.45); }"""
hf.write_project("r09-booth", dur=DUR, body=body, css=css, audio="r09.wav", endcard=(END, round(DUR - END, 2)))
print("ok")
