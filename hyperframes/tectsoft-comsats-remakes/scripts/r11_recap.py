"""r11 -> recap/: the society-fair recap format. A TECTSOFT mug turns on black (stop-motion from the product-shoot
angles 0786-0791) and grows until the camera flies into its blue body; then the team group photo in a rounded CRT frame
with "career fair recap" typed in outlined hand lettering; then the whole day in fast cuts, one per photo burst, in
capture order. Cuts measured from refs/r11.mp4 (audio kept); 9:16 instead of the reference's 4:3. End card last."""
import hf, plate

DUR, END = 25.38, 24.10
FAST = [5.70, 5.97, 6.17, 6.37, 6.57, 6.83, 7.07, 7.30, 7.53, 7.73, 7.97, 8.20, 8.40, 8.67, 8.90, 9.13, 9.33, 9.57, 9.83, 10.03,
        10.30, 10.47, 10.70, 10.90, 11.17, 11.37, 11.63, 11.83, 12.13, 12.30, 12.53, 12.73, 12.97, 13.20, 13.47, 13.67, 13.87,
        14.13, 14.33, 14.57, 14.80, 15.03, 15.23, 15.50, 15.70, 15.97, 16.17, 16.37, 16.63, 16.83, 17.03, 17.30, 17.50, 17.73,
        18.00, 18.20, 18.43, 18.63, 18.87, 19.10, 19.37, 19.57, 19.80, 20.03, 20.27, 20.47, 20.70, 20.93, 21.13, 21.37, 21.63,
        21.83, 22.10, 22.30, 22.53, 22.73, 23.00, 23.20, 23.40, 23.67, 23.90]
# one shot per burst, capture order (landscape frames left out), arrival first
SHOTS = ("0879 0881 0782 0785 0793 0800 1790 0805 1842 1852 0820 1860 1872 0823 1881 0824 1883 0830 1899 0832 0837 1934 1960 "
         "0838 1979 0850 0851 0853 0855 0857 0858 0862 0864 0865 0867 2052 0877 0882 0890 0901 0903 0904 0906 0910 0912 0913 "
         "0930 0931 0934 0950 0951 0953 0962 0964 0966 0968 0970 0972 0990 0991 0993 0995 2095 0997 2097 0998 1001 2104 1003 "
         "1005 1006 1009 1010 2140 2202 2230 2270 2295 2316 2344 1017").split()
assert len(SHOTS) == len(FAST), (len(SHOTS), len(FAST))
lens = {l.split("\t")[0][4:]: float(l.split("\t")[2]) for l in open(f"{hf.MEDIA}/times.tsv") if l.count("\t") == 2}
kw = {n: dict(at=round(min(1.0, lens[n] / 3), 2)) for n in SHOTS if n in lens}
shots = plate.from_cuts([t - FAST[0] for t in FAST], END - FAST[0], SHOTS, **kw)
plate.build(shots, f"{hf.MEDIA}/gen/r11_fast.mp4")

# 1. turntable: six shoot angles, 0.25 s each, then the mug grows and the camera flies into it
TT = ["0786", "0787", "0788", "0789", "0790", "0791"]
body = ['      <div id="tt">']
for k, n in enumerate(TT):
    a = k * 0.25; d = 0.25 if k < len(TT) - 1 else 2.10 - a
    body.append(f'        <img class="clip ang" src="assets/cutouts/IMG_{n}.png" alt="TECTSOFT mug" data-start="{a}" data-duration="{d:.2f}" data-track-index="{k + 1}" />')
body.append("      </div>")
body.append('      <div class="clip" id="blue" data-start="2.04" data-duration="0.23" data-track-index="8"></div>')
# 2. CRT frame with typed title
TITLE = ["career fair", "recap"]
body.append('      <div class="clip" id="crt" data-start="2.27" data-duration="3.43" data-track-index="9">'
            '<img id="crt-ph" src="assets/photos/IMG_0853.jpg" alt="TECTSOFT team with visitors" /><div id="scan"></div><div id="vig"></div>')
k = 0
for li, line in enumerate(TITLE):
    body.append(f'        <div class="tl" style="top:{820 + li * 150}px">' + "".join(
        f'<span id="ch{k + i}">{c if c != " " else "&nbsp;"}</span>' for i, c in enumerate(line)) + "</div>")
    k += len(line)
body.append("      </div>")
# 3. fast cuts
body.append(f'      <video id="fast" class="clip full" src="assets/gen/r11_fast.mp4" data-start="{FAST[0]}" data-duration="{END - FAST[0]:.2f}" data-track-index="10" muted playsinline></video>')

js = ['      tl.fromTo("#tt", { scale: 0.42, y: -260 }, { scale: 0.75, y: -120, duration: 1.45, ease: "power1.inOut" }, 0);',
      '      tl.to("#tt", { scale: 9, y: 420, duration: 0.6, ease: "power3.in" }, 1.45);',
      '      tl.fromTo("#crt-ph", { scale: 1.12 }, { scale: 1.0, duration: 0.5, ease: "power3.out" }, 2.27);']
js += [f'      tl.set("#ch{i}", {{ opacity: 1 }}, {2.60 + i * 0.065:.3f});' for i in range(k)]
css = """
#tt { position: absolute; left: 0; top: 0; width: 1080px; height: 1920px; transform-origin: 50% 52%; }
.ang { position: absolute; left: 50%; top: 50%; height: 720px; width: auto; transform: translate(-50%, -50%); }
#blue { position: absolute; inset: 0; background: #1d4fd0; }
#crt { position: absolute; inset: 0; background: #0b0906; }
#crt-ph { position: absolute; left: 40px; top: 60px; width: 1000px; height: 1800px; object-fit: cover; border-radius: 90px / 70px; }
#scan { position: absolute; left: 40px; top: 60px; width: 1000px; height: 1800px; border-radius: 90px / 70px;
        background: repeating-linear-gradient(0deg, rgba(0,0,0,.10) 0 2px, transparent 2px 5px); }
#vig { position: absolute; left: 40px; top: 60px; width: 1000px; height: 1800px; border-radius: 90px / 70px;
       box-shadow: inset 0 0 120px 40px rgba(10,8,5,.85), 0 0 0 3px #1a1510; }
.tl { position: absolute; left: 0; right: 0; text-align: center; font: 400 150px/1 "Gochi Hand", cursive; color: rgba(255,255,255,.12);
      -webkit-text-stroke: 4px #fff; text-shadow: 0 4px 18px rgba(0,0,0,.55); letter-spacing: 0.02em; }
.tl span { opacity: 0; }"""
hf.write_project("r11-recap", dur=DUR, body="\n".join(body), css=css, js="\n".join(js), audio="r11.wav", endcard=(END, round(DUR - END, 2)))
print("ok")
