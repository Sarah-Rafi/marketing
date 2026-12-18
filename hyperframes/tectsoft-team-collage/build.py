"""Team whiteboard collages (6 photos in two sizes, plus the 13-tile one), all in natural colour, in the overlapping-tile style of the Pinterest reference.
Run: ~/.venvs/faceswap/bin/python build.py  -> collage-<layout>, each .png (2160 wide) + .jpg (1080 wide)
"""
import cv2, numpy as np

# tile box in 1080-wide px (x0, y0, x1, y1) | photo | crop left, top, width in thousandths of the photo width
# later tiles sit on top of earlier ones; the 6-photo crops stay below the board's top line ("How advance is AI really?", a typo)
LAYOUTS = {
    "4x5": (1350, [
        (0, 0, 500, 740, "0695", 58, 325, 680),
        (500, 0, 1080, 385, "0719", 60, 160, 875),
        (500, 385, 1080, 912, "0699", 442, 182, 515),
        (0, 740, 500, 1350, "0653", 0, 283, 860),
        (500, 912, 790, 1350, "0726", 225, 300, 590),
        (790, 912, 1080, 1350, "0700", 120, 290, 620),
    ]),
    "9x16": (1920, [
        (0, 0, 560, 760, "0695", 62, 365, 690),
        (560, 0, 1080, 600, "0719", 108, 145, 800),
        (500, 1128, 1080, 1920, "0700", 110, 200, 760),
        (560, 600, 1080, 1128, "0699", 442, 182, 515),
        (0, 760, 560, 1340, "0726", 190, 290, 680),
        (0, 1340, 500, 1920, "0653", 0, 285, 900),
    ]),
    "13-tiles-9x16": (1920, [  # same boxes as the Pinterest reference
        (0, 0, 342, 443, "0699", 20, 290, 790),
        (342, 0, 676, 502, "0726", 215, 280, 620),
        (676, 0, 1080, 401, "0653", 0, 335, 990),
        (0, 443, 342, 886, "0688", 0, 30, 1000),
        (342, 502, 718, 1051, "0695", 62, 322, 690),
        (676, 401, 1080, 803, "0677", 140, 500, 410),
        (0, 886, 342, 1394, "0700", 430, 300, 420),
        (718, 803, 1080, 1394, "0688", 550, 255, 450),
        (342, 1051, 559, 1394, "0726", 465, 710, 290),
        (559, 1051, 839, 1394, "0699", 443, 180, 510),
        (0, 1394, 314, 1920, "0719", 110, 0, 790),
        (314, 1394, 731, 1920, "0700", 90, 290, 800),
        (731, 1394, 1080, 1920, "0677", 60, 0, 880),
    ]),
}

for size, (h, tiles) in LAYOUTS.items():
    out = np.zeros((h * 2, 2160, 3), "uint8"); covered = np.zeros(out.shape[:2], bool)
    for x0, y0, x1, y1, name, l, t, w in tiles:
        X0, Y0, X1, Y1 = x0 * 2, y0 * 2, x1 * 2, y1 * 2
        im = cv2.imread(f"photos/IMG_{name}.jpg"); k = im.shape[1] / 1000
        cw = round(w * k); ch = round(cw * (Y1 - Y0) / (X1 - X0)); cx, cy = round(l * k), round(t * k)
        assert cx + cw <= im.shape[1] and cy + ch <= im.shape[0], f"{size} {name}: crop leaves the photo ({cx+cw},{cy+ch})"
        assert cw >= X1 - X0, f"{size} {name}: crop would be upscaled"
        tile = cv2.resize(im[cy:cy + ch, cx:cx + cw], (X1 - X0, Y1 - Y0), interpolation=cv2.INTER_AREA)
        out[Y0:Y1, X0:X1] = tile; covered[Y0:Y1, X0:X1] = True
    assert covered.all(), f"{size}: gap between tiles"
    cv2.imwrite(f"collage-{size}.png", out)
    cv2.imwrite(f"collage-{size}.jpg", cv2.resize(out, (1080, h), interpolation=cv2.INTER_AREA), [cv2.IMWRITE_JPEG_QUALITY, 95])
