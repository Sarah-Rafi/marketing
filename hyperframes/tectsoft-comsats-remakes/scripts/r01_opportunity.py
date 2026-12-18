"""r01 -> opportunity/: quadrant build-up opening, "Career Fair AT COMSATS" title, three stacked lines that land on the cuts,
"This is what opportunity looks like AT TECTSOFT" and the logo on black. Cut and text times measured from refs/r01.mp4 (audio kept)."""
import hf, plate

DUR = 14.6
CUTS = [2.57, 3.93, 4.43, 4.93, 5.40, 5.90, 6.37, 7.30, 7.80, 9.23, 9.73, 10.70, 11.17, 11.63, 12.13, 12.60]
BLACK = 13.10
SHOTS = [("2063", 0, dict(zoom=(1.0, 1.06), focus=(0.5, 0.4))), ("0901", 1.0, {}), ("0910", 3.0, {}), ("0969", 2.0, {}), ("0912", 3.0, {}),
         ("0952", 1.0, {}), ("0930", 8.0, {}), ("0966", 4.0, {}), ("0998", 4.0, {}), ("0963", 2.0, {}), ("0905", 5.0, {}),
         ("0851", 3.0, {}), ("0995", 4.0, {}), ("1002", 6.0, {}), ("0991", 3.0, {}), ("0837", 20.0, {})]
shots = plate.from_cuts(CUTS, BLACK, [n for n, _, _ in SHOTS], **{n: dict(at=a, **o) for n, a, o in SHOTS})
for s in shots: s["t"] -= CUTS[0]  # plate starts at 0; the <video> is placed at 2.57
plate.build(shots, f"{hf.MEDIA}/gen/r01_plate.mp4")

P0 = CUTS[0]
body = f"""
      <video id="qa" class="clip q" src="assets/clips/IMG_0850.mp4" data-start="0.13" data-duration="{P0 - 0.13:.2f}" data-media-start="1.2" data-track-index="1" muted playsinline style="left:0;top:0"></video>
      <video id="qb" class="clip q" src="assets/clips/IMG_0904.mp4" data-start="0.67" data-duration="0.4" data-media-start="2.0" data-track-index="2" muted playsinline style="left:540px;top:960px"></video>
      <video id="qb2" class="clip q wide" src="assets/clips/IMG_0904.mp4" data-start="1.07" data-duration="{P0 - 1.07:.2f}" data-media-start="2.4" data-track-index="3" muted playsinline style="left:0;top:960px"></video>
      <video id="qc" class="clip q" src="assets/clips/IMG_0864.mp4" data-start="1.87" data-duration="{P0 - 1.87:.2f}" data-media-start="6.0" data-track-index="4" muted playsinline style="left:540px;top:0"></video>
      <video id="plate" class="clip full" src="assets/gen/r01_plate.mp4" data-start="{P0}" data-duration="{BLACK - P0:.2f}" data-track-index="5" muted playsinline></video>
      <div id="scrim" class="clip" data-start="0" data-duration="{BLACK}" data-track-index="6"></div>
      <div id="title" class="clip t" data-start="2.0" data-duration="{3.93 - 2.0:.2f}" data-track-index="7"><div class="big">Career Fair</div><div class="small">AT COMSATS</div></div>
      <div id="l1" class="clip t line" data-start="4.43" data-duration="{10.70 - 4.43:.2f}" data-track-index="8" style="top:500px">One Booth</div>
      <div id="l2" class="clip t line" data-start="5.40" data-duration="{10.70 - 5.40:.2f}" data-track-index="9" style="top:915px">Bright Minds</div>
      <div id="l3" class="clip t line" data-start="6.37" data-duration="{10.70 - 6.37:.2f}" data-track-index="10" style="top:1360px">Real Opportunities</div>
      <div id="close" class="clip t" data-start="11.17" data-duration="{DUR - 11.17:.2f}" data-track-index="11"><div id="close-in">This is what<br />opportunity looks<br />like AT TECTSOFT</div></div>
      <div id="logo" class="clip" data-start="{BLACK}" data-duration="{DUR - BLACK:.2f}" data-track-index="12">
        <img id="lg-mark" src="assets/brand/tectsoft-mark.png" alt="TECTSOFT logo mark" />
        <img id="lg-word" src="assets/brand/tectsoft-wordmark.png" alt="TECTSOFT" />
        <div id="lg-url">tectsoft.com  ·  hello@tectsoft.com</div>
      </div>"""
css = """
.q { position: absolute; width: 540px; height: 960px; object-fit: cover; }
.q.wide { width: 1080px; }
#scrim { position: absolute; inset: 0; background: rgba(0, 0, 0, 0.3); }
.t { position: absolute; left: 0; right: 0; text-align: center; color: #fff; font-family: "Fraunces", serif;
     font-variation-settings: "SOFT" 100, "WONK" 0, "opsz" 72; text-shadow: 0 2px 10px rgba(0,0,0,.35); }
#title { top: 860px; }
#title .big { font-size: 84px; font-weight: 640; line-height: 1; }
#title .small { font-size: 40px; font-weight: 560; margin-top: 6px; letter-spacing: 0.02em; }
.line { font-size: 66px; font-weight: 620; line-height: 1; }
#close { top: 560px; font-size: 64px; font-weight: 620; line-height: 1.12; }
#logo { position: absolute; left: 0; right: 0; top: 1500px; display: flex; flex-direction: column; align-items: center; }
#lg-mark { width: 120px; }
#lg-word { width: 380px; margin-top: 18px; }
#lg-url { margin-top: 26px; font: 400 30px/1 "Inter", sans-serif; color: #d5e2f1; letter-spacing: 0.02em; white-space: pre; }"""
js = f"""
      tl.fromTo("#title", {{ opacity: 0 }}, {{ opacity: 1, duration: 0.25 }}, 2.0);
      ["#l1", "#l2", "#l3"].forEach((id, i) => tl.fromTo(id, {{ opacity: 0, y: 14 }}, {{ opacity: 1, y: 0, duration: 0.22, ease: "power2.out" }}, [4.43, 5.40, 6.37][i]));
      tl.fromTo("#close-in", {{ opacity: 0 }}, {{ opacity: 1, duration: 0.45 }}, 11.17);
      tl.to("#close-in", {{ opacity: 0, duration: 0.4 }}, 13.6);
      tl.fromTo("#logo", {{ opacity: 0 }}, {{ opacity: 1, duration: 0.35 }}, {BLACK});"""
hf.write_project("r01-opportunity", dur=DUR, body=body, css=css, js=js, audio="r01.wav")
print("ok")
