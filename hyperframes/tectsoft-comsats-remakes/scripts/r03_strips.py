"""r03 -> strips/: the reference's transition reel in 9:16. A TECTSOFT mug holds still while the places behind it swap
(the reference's camera-holder), then horizontal bands slide in, vertical strips drop one by one, horizontal slices
glitch across, and two full shots wipe in. Timing from refs/r03.mp4 (audio kept). End card last."""
import hf

DUR, END = 7.33, 6.20
P = lambda n: f"assets/photos/IMG_{n}.jpg"
body, js, z = [], [], [0]

def box(t0, t1, x, y, w, h, src, fx=50, fy=50, vid=None):
    """clip window (outer clips, inner moves); returns the inner id"""
    z[0] += 1; i = f"b{z[0]}"
    media = (f'<video id="{i}v" class="clip m" src="assets/clips/IMG_{vid[0]}.mp4" data-start="{t0}" data-duration="{t1 - t0:.2f}" data-media-start="{vid[1]}" data-track-index="{z[0]}" muted playsinline style="object-position:{fx}% {fy}%"></video>'
             if vid else f'<img class="m" src="{src}" alt="" style="object-position:{fx}% {fy}%" />')
    timed = 'class="bx"' if vid else f'class="clip bx" data-start="{t0}" data-duration="{t1 - t0:.2f}" data-track-index="{z[0]}"'
    body.append(f'      <div {timed} style="left:{x}px;top:{y}px;width:{w}px;height:{h}px;z-index:{z[0]}">'
                f'<div id="{i}" class="in">{media}</div></div>')
    return i

# 1. mug stays, places swap (cuts measured from the reference)
BG = ["0881", "0807", "0900", "0884", "2062", "0975", "0959", "2104"]
cuts = [0, .17, .30, .40, .50, .60, .70, .80]
for k, (n, t) in enumerate(zip(BG, cuts)):
    box(t, cuts[k + 1] if k + 1 < len(cuts) else 1.60, 0, 0, 1080, 1920, P(n if k + 1 < len(cuts) else BG[0]))
z[0] += 1
body.append(f'      <img id="mug" class="clip" src="assets/cutouts/IMG_0786.png" alt="TECTSOFT mug" data-start="0" data-duration="1.60" data-track-index="{z[0]}" style="z-index:{z[0]}" />')
# 2. three horizontal bands slide in
for t, y, n, fy, d in [(.85, 640, "0846", 55, 1), (1.17, 0, "0838", 45, -1), (1.50, 1280, "2272", 60, 1)]:
    i = box(t, 2.50, 0, y, 1080, 640, P(n), fy=fy)
    js.append(f'      tl.from("#{i}", {{ xPercent: {100 * d}, duration: 0.18, ease: "power3.out" }}, {t});')
# 3. vertical strips drop in one by one, then each swaps
A = [("0853", 50), ("1790", 40), ("0794", 50), ("0874", 50), ("2316", 50)]
B = [("2307", 45), ("2104", 50), ("1009", 50), ("2344", 45), ("0957", 50)]
for s, ((n1, f1), (n2, f2)) in enumerate(zip(A, B)):
    t1, t2 = 2.0 + s * 0.1, 2.9 + s * 0.08
    i = box(t1, t2 + 0.15, s * 216, 0, 216, 1920, P(n1), fx=f1)
    js.append(f'      tl.from("#{i}", {{ yPercent: -100, duration: 0.14, ease: "power3.out" }}, {t1:.2f});')
    i = box(t2, 3.95, s * 216, 0, 216, 1920, P(n2), fx=f2)
    js.append(f'      tl.from("#{i}", {{ yPercent: {100 if s % 2 else -100}, duration: 0.14, ease: "power3.out" }}, {t2:.2f});')
# 4. horizontal slices glitch across
C = ["0807", "0975", "2232", "0984", "0913", "2060"]
for s, n in enumerate(C):
    t = 3.65 + s * 0.05; d = 1 if s % 2 else -1
    i = box(t, 4.70, 0, s * 320, 1080, 320, P(n), fy=35 + s * 6)
    js.append(f'      tl.from("#{i}", {{ xPercent: {100 * d}, duration: 0.16, ease: "power3.out" }}, {t:.2f});')
    js.append(f'      tl.to("#{i}", {{ x: {-70 * d}, duration: 0.10, ease: "steps(2)", yoyo: true, repeat: 1 }}, {4.15 + s * 0.03:.2f});')
# 5. two full shots wipe in
i = box(4.55, 5.55, 0, 0, 1080, 1920, None, vid=("0904", 2.0))
js.append(f'      tl.from("#{i}", {{ yPercent: 100, duration: 0.2, ease: "power3.out" }}, 4.55);')
i = box(5.30, END, 0, 0, 1080, 1920, P("2275"), fy=40)
js.append(f'      tl.from("#{i}", {{ xPercent: -100, duration: 0.22, ease: "power3.inOut" }}, 5.30);')
js.append(f'      tl.fromTo("#{i} .m", {{ scale: 1.0 }}, {{ scale: 1.06, duration: {END - 5.30:.2f}, ease: "none" }}, 5.30);')
css = """
.bx { position: absolute; overflow: hidden; }
.in { position: absolute; inset: 0; }
.m { position: absolute; left: 0; top: 0; width: 100%; height: 100%; object-fit: cover; }
#mug { position: absolute; left: 200px; top: 600px; width: 640px; height: auto; filter: none; }"""
hf.write_project("r03-strips", dur=DUR, body="\n".join(body), css=css, js="\n".join(js), audio="r03.wav", endcard=(END, round(DUR - END, 2)))
print("ok")
