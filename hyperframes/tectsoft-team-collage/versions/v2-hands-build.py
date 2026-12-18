"""Team whiteboard collage, 6 photos, in the overlapping-tile style of the Pinterest reference.
Run: ~/.venvs/faceswap/bin/python build.py  -> collage-4x5 and collage-9x16, each .png (2160 wide) + .jpg (1080 wide)
"""
import cv2, numpy as np

# tile box in 1080-wide px (x0, y0, x1, y1) | photo | crop left, top, width in thousandths of the photo width | B&W
# later tiles sit on top of earlier ones; crops stay below the board's top line ("How advance is AI really?", a typo)
LAYOUTS = {
    "4x5": (1350, [
        (0, 0, 500, 740, "0695", 58, 325, 680, 0),
        (500, 0, 1080, 400, "0719", 60, 160, 875, 0),
        (500, 400, 1080, 740, "0677", 110, 545, 450, 1),
        (360, 740, 720, 1350, "0726", 225, 290, 590, 1),
        (0, 740, 360, 1350, "0653", 0, 275, 620, 0),
        (720, 740, 1080, 1350, "0700", 120, 270, 620, 0),
    ]),
    "9x16": (1920, [
        (0, 0, 560, 760, "0695", 62, 365, 690, 0),
        (560, 0, 1080, 620, "0719", 108, 145, 800, 0),
        (560, 620, 1080, 1110, "0677", 140, 500, 410, 1),
        (500, 1110, 1080, 1920, "0700", 110, 200, 760, 0),
        (0, 760, 560, 1340, "0726", 190, 290, 680, 1),
        (0, 1340, 500, 1920, "0653", 0, 285, 900, 0),
    ]),
}

for size, (h, tiles) in LAYOUTS.items():
    out = np.zeros((h * 2, 2160, 3), "uint8"); covered = np.zeros(out.shape[:2], bool)
    for x0, y0, x1, y1, name, l, t, w, bw in tiles:
        X0, Y0, X1, Y1 = x0 * 2, y0 * 2, x1 * 2, y1 * 2
        im = cv2.imread(f"photos/IMG_{name}.jpg"); k = im.shape[1] / 1000
        cw = round(w * k); ch = round(cw * (Y1 - Y0) / (X1 - X0)); cx, cy = round(l * k), round(t * k)
        assert cx + cw <= im.shape[1] and cy + ch <= im.shape[0], f"{size} {name}: crop leaves the photo ({cx+cw},{cy+ch})"
        assert cw >= X1 - X0, f"{size} {name}: crop would be upscaled"
        tile = cv2.resize(im[cy:cy + ch, cx:cx + cw], (X1 - X0, Y1 - Y0), interpolation=cv2.INTER_AREA)
        if bw:
            g = cv2.cvtColor(tile, cv2.COLOR_BGR2GRAY).astype("float32")
            lo, hi = np.percentile(g, (1, 99)); g = np.clip((g - lo) / (hi - lo), 0, 1)
            tile = cv2.cvtColor((g * 255).astype("uint8"), cv2.COLOR_GRAY2BGR)
        out[Y0:Y1, X0:X1] = tile; covered[Y0:Y1, X0:X1] = True
    assert covered.all(), f"{size}: gap between tiles"
    cv2.imwrite(f"collage-{size}.png", out)
    cv2.imwrite(f"collage-{size}.jpg", cv2.resize(out, (1080, h), interpolation=cv2.INTER_AREA), [cv2.IMWRITE_JPEG_QUALITY, 95])
