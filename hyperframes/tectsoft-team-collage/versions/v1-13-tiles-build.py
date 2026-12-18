"""Team whiteboard collage, 9:16, laid out on the 13 tiles of the Pinterest reference (736 x 1308).
Run: ~/.venvs/faceswap/bin/python build.py  -> collage.png (2160x3840) + collage.jpg (1080x1920)
"""
import cv2, numpy as np

W, H, RW, RH = 2160, 3840, 736, 1308
# tile box in reference px (x0, y0, x1, y1) | photo | crop left, top, width in thousandths of the photo width | B&W
TILES = [  # later tiles sit on top of earlier ones
    (0, 0, 233, 302, "0699", 20, 290, 790, 0),
    (233, 0, 461, 342, "0726", 215, 280, 620, 1),
    (461, 0, 736, 273, "0653", 0, 335, 990, 0),
    (0, 302, 233, 604, "0688", 0, 30, 1000, 0),
    (233, 342, 489, 716, "0695", 62, 322, 690, 0),
    (461, 273, 736, 547, "0677", 140, 500, 410, 1),
    (0, 604, 233, 950, "0700", 430, 300, 420, 1),
    (489, 547, 736, 950, "0688", 550, 255, 450, 1),
    (233, 716, 381, 950, "0726", 465, 710, 290, 0),
    (381, 716, 572, 950, "0699", 443, 180, 510, 1),
    (0, 950, 214, 1308, "0719", 110, 0, 790, 0),
    (214, 950, 498, 1308, "0700", 90, 290, 800, 0),
    (498, 950, 736, 1308, "0677", 60, 0, 880, 0),
]

out = np.zeros((H, W, 3), "uint8"); covered = np.zeros((H, W), bool)
for x0, y0, x1, y1, name, l, t, w, bw in TILES:
    X0, X1 = round(x0 * W / RW), round(x1 * W / RW); Y0, Y1 = round(y0 * H / RH), round(y1 * H / RH)
    im = cv2.imread(f"photos/IMG_{name}.jpg"); k = im.shape[1] / 1000
    cw = round(w * k); ch = round(cw * (Y1 - Y0) / (X1 - X0)); cx, cy = round(l * k), round(t * k)
    assert cx + cw <= im.shape[1] and cy + ch <= im.shape[0], f"{name}: crop leaves the photo ({cx+cw},{cy+ch})"
    assert cw >= X1 - X0, f"{name}: crop would be upscaled"
    tile = cv2.resize(im[cy:cy + ch, cx:cx + cw], (X1 - X0, Y1 - Y0), interpolation=cv2.INTER_AREA)
    if bw:
        g = cv2.cvtColor(tile, cv2.COLOR_BGR2GRAY).astype("float32")
        lo, hi = np.percentile(g, (1, 99)); g = np.clip((g - lo) / (hi - lo), 0, 1)
        tile = cv2.cvtColor((g * 255).astype("uint8"), cv2.COLOR_GRAY2BGR)
    out[Y0:Y1, X0:X1] = tile; covered[Y0:Y1, X0:X1] = True
assert covered.all(), "gap between tiles"
cv2.imwrite("collage.png", out)
cv2.imwrite("collage.jpg", cv2.resize(out, (1080, 1920), interpolation=cv2.INTER_AREA), [cv2.IMWRITE_JPEG_QUALITY, 95])
