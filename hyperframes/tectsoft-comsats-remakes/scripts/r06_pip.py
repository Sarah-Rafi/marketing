"""r06 -> pip-zoom/: the picture-in-picture zoom-out trend. Each full-frame photo shrinks into an inset of the next photo
(scaled about the fixed point of its inset rect, so it lands exactly in place); transition times measured from refs/r06.mp4
(audio kept). The reference's editor-app frame is left out: this is the trend itself, full screen. End card last."""
import hf

DUR, S, TR = 9.63, 0.32, 0.40
ENDS = [0.67, 1.97, 3.07, 4.23, 5.27, 6.30, 7.30, 8.37]     # each shrink ends here (starts TR earlier)
END = ENDS[-1]
# [Z, Y] seed the first frame's nested insets; then one photo per step
PH = ["0786", "1790", "0808", "0884", "0838", "2062", "0846", "2233", "0959", "2316", "1852"]
W, H = 1080, 1920
w, h = round(S * W), round(S * H)
SPOTS = [(680, 250), (60, 1060), (676, 1190), (70, 240), (690, 660), (64, 700), (676, 230), (70, 1150), (680, 1100), (80, 300), (660, 640)]

def rect(i):  # inset rect of photo i (index into PH) inside photo i+1
    return SPOTS[i % len(SPOTS)]

body, js = [], []
steps = range(2, len(PH))                # photo index of each full-frame step
starts = [0] + [e - TR for e in ENDS]    # step k clip window: starts[k] .. ENDS[k]
for k, i in enumerate(steps):
    a = starts[k]; b = ENDS[k] if k < len(ENDS) else END
    if k >= len(ENDS): break
    x1, y1 = rect(i - 1)                  # where photo i-1 sits inside photo i
    x2, y2 = rect(i - 2)                  # where photo i-2 sits inside photo i-1 (scaled again)
    body.append(f"""      <div id="c{k}" class="clip lv" data-start="{a:.2f}" data-duration="{b - a:.2f}" data-track-index="1" style="z-index:{100 - k}">
        <div id="c{k}-cam" class="cam">
          <img class="bg" src="assets/photos/IMG_{PH[i]}.jpg" alt="" />
          <div class="in" style="left:{x1}px;top:{y1}px;width:{w}px;height:{h}px">
            <img class="bg" src="assets/photos/IMG_{PH[i - 1]}.jpg" alt="" />
            <div class="in" style="left:{x2 * S:.1f}px;top:{y2 * S:.1f}px;width:{w * S:.1f}px;height:{h * S:.1f}px"><img class="bg" src="assets/photos/IMG_{PH[i - 2]}.jpg" alt="" /></div>
          </div>
        </div>
      </div>""")
    if k < len(ENDS):
        nx, ny = rect(i)                  # this photo's slot inside the next one
        ox, oy = nx / (1 - S), ny / (1 - S)  # fixed point of the shrink
        js.append(f'      tl.fromTo("#c{k}-cam", {{ scale: 1 }}, {{ scale: {S}, duration: {TR}, ease: "power2.inOut", transformOrigin: "{ox:.1f}px {oy:.1f}px" }}, {b - TR:.2f});')
css = """
.lv { position: absolute; inset: 0; overflow: hidden; }
.cam { position: absolute; inset: 0; }
.bg { position: absolute; left: 0; top: 0; width: 100%; height: 100%; object-fit: cover; }
.in { position: absolute; overflow: hidden; box-shadow: 0 6px 22px rgba(0,0,0,.4); }"""
hf.write_project("r06-pip-zoom", dur=DUR, body="\n".join(body), css=css, js="\n".join(js), audio="r06.wav", endcard=(END, round(DUR - END, 2)))
print("ok")
