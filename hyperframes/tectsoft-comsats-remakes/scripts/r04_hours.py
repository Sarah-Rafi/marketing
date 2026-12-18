"""r04 -> hours/: the letterboxed "month by month" diary turned into the fair hour by hour. A wide strip on black runs
forward from the merch shoot (15 Dec, 3 PM) to the last photos (16 Dec, 4 PM), then rewinds; the left label is the hour
from each photo's capture time, the right label the date, in a hand font, with a scribble circle and small sparks like
the reference. Cuts measured from refs/r04.mp4 (audio kept). End card last."""
import math
import hf, plate

DUR, TURN, END = 8.59, 4.47, 7.50
CUTS = [0, .13, .27, .37, .73, .87, .97, 1.33, 1.73, 1.83, 1.93, 2.03, 2.17, 2.43, 2.53, 2.77, 2.90, 3.03, 3.23, 3.37, 3.50,
        3.63, 3.77, 4.00, 4.47, 4.70, 4.83, 4.97, 5.10, 5.23, 5.43, 5.57, 5.70, 5.93, 6.03, 6.30, 6.43, 6.53, 6.63, 6.73]
# (hour label, date label, [(name, clip offset or focus y)])
GROUPS = [("3PM", "15 DEC", [("1790", .5), ("0794", .45)]),
          ("6PM", "15 DEC", [("0807", .55), ("0816", .5)]),
          ("10AM", "16 DEC", [("1852", .45), ("1872", .4)]),
          ("11AM", "16 DEC", [("0824", 1.0), ("0838", .4), ("0846", .55), ("1881", 0.5)]),
          ("12PM", "16 DEC", [("0850", 2.0), ("0853", .4), ("1994", .5)]),
          ("2PM", "16 DEC", [("0862", 1.0), ("0879", 0.5), ("2062", .4), ("0870", .45)]),
          ("3PM", "16 DEC", [("0904", 1.0), ("0959", .35), ("0975", .5), ("0990", 1.5)]),
          ("4PM", "16 DEC", [("2232", .35), ("2316", .45), ("2272", .45)])]
fwd = [(n, v, h, d) for h, d, items in GROUPS for n, v in items]
back = [s for i, s in enumerate(reversed(fwd)) if i % 3 != 1][:15] + [fwd[0]]   # rewind skips every third shot
seq = fwd + back
assert len(seq) == len(CUTS), (len(seq), len(CUTS))

kw = {}
for n, v, *_ in seq:
    kw.setdefault(n, dict(at=v) if plate.path_of(n).endswith(".mp4") else dict(focus=(0.5, v)))
shots = plate.from_cuts(CUTS, END, [s[0] for s in seq], **{n: k for n, k in kw.items()})
plate.build(shots, f"{hf.MEDIA}/gen/r04_strip.mp4", w=1080, h=720)

ts = CUTS + [END]
runs = []  # contiguous runs of the same label
for i, (_, _, h, d) in enumerate(seq):
    if runs and runs[-1][0] == (h, d): runs[-1][2] = ts[i + 1]
    else: runs.append([(h, d), ts[i], ts[i + 1]])

def scribble(seed):  # hand-drawn loop around a label, deterministic
    pts = []
    for k in range(70):
        a = k / 70 * 2.3 * 2 * math.pi
        r = 1 + 0.06 * math.sin(a * 2.7 + seed) + 0.04 * math.sin(a * 5.1 + seed * 2)
        pts.append(f"{150 + 140 * r * math.cos(a):.1f},{80 + 70 * r * math.sin(a):.1f}")
    return "M" + " L".join(pts)

body = ['      <video id="strip" class="clip" src="assets/gen/r04_strip.mp4" data-start="0" data-duration="7.50" data-track-index="1" muted playsinline></video>']
js = []
for k, ((h, d), a, b) in enumerate(runs):
    body.append(f'      <div class="clip lb hr" data-start="{a}" data-duration="{b - a:.2f}" data-track-index="2">{h}</div>')
    body.append(f'      <div class="clip lb dt" data-start="{a}" data-duration="{b - a:.2f}" data-track-index="3">{d}</div>')
    if h == "12PM":
        body.append(f'      <svg id="sc{k}" class="clip sc" data-start="{a}" data-duration="{b - a:.2f}" data-track-index="4" viewBox="0 0 300 160" width="300" height="160"><path d="{scribble(k)}" /></svg>')
        js.append(f'      tl.fromTo("#sc{k}", {{ rotation: -4 }}, {{ rotation: 4, duration: {b - a:.2f}, ease: "steps(4)" }}, {a});')
    if h in ("11AM", "3PM") and d == "16 DEC":
        body.append(f'      <svg id="sp{k}" class="clip sp" data-start="{a}" data-duration="{b - a:.2f}" data-track-index="5" viewBox="0 0 10 10" width="34" height="34"><path d="M5 0 L6.2 3.8 L10 5 L6.2 6.2 L5 10 L3.8 6.2 L0 5 L3.8 3.8 Z" /></svg>')
        js.append(f'      tl.fromTo("#sp{k}", {{ scale: 0.6, rotation: 0 }}, {{ scale: 1.15, rotation: 45, duration: {b - a:.2f}, ease: "steps(3)" }}, {a});')
css = """
#strip { position: absolute; left: 0; top: 600px; width: 1080px; height: 720px; object-fit: cover; }
.lb { position: absolute; top: 918px; font: 400 76px/1 "Gochi Hand", cursive; color: #fff; text-shadow: 0 2px 10px rgba(0,0,0,.55); }
.hr { left: 56px; }
.dt { right: 56px; }
.sc { position: absolute; left: 6px; top: 880px; }
.sc path { fill: none; stroke: #fff; stroke-width: 3.2; stroke-linecap: round; stroke-linejoin: round; opacity: .9; }
.sp { position: absolute; left: 260px; top: 892px; }
.sp path { fill: #7fd0ff; }"""
hf.write_project("r04-hours", dur=DUR, body="\n".join(body), css=css, js="\n".join(js), audio="r04.wav", endcard=(END, round(DUR - END, 2)))
print("ok", len(runs), "label runs")
