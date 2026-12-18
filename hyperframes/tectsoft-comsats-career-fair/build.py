"""COMSATS career fair reel: one hand + note held perfectly still, background hard-cuts every 5 frames.

Shot count, cut timing (45 x 5 frames, 30 fps, 7.5 s) and audio come from reference.mp4.
masks/*.png come from lift.swift (macOS Vision subject mask).
Run: ~/.venvs/faceswap/bin/python build.py [--sheet]   -> renders/comsats-career-fair.mp4 (+ contact sheet)
"""
import subprocess, sys
import cv2, numpy as np

W, H, FPS, HOLD = 1080, 1920, 30, 5
SRC = "photos/IMG_0753.jpg"
SCALE = 0.45            # cutout px per photo px -> note is ~49 % of the frame width
# photos the user shot: how to frame each (left, top, height of the 9:16 crop as a fraction of photo height)
OWN = {
    "IMG_0742": (0.10, 0.00, 1.00), "IMG_0743": (0.02, 0.00, 0.80), "IMG_0745": (0.12, 0.00, 1.00), "IMG_0746": (0.40, 0.18, 0.82),
    "IMG_0750": (0.15, 0.00, 1.00), "IMG_0749": (0.40, 0.00, 0.80), "IMG_0753": (0.16, 0.00, 1.00), "IMG_0754": (0.42, 0.00, 0.85),
    "IMG_0751": (0.14, 0.00, 1.00), "IMG_0752": (0.36, 0.15, 0.85), "IMG_0739": (0.20, 0.00, 1.00), "IMG_0738": (0.40, 0.22, 0.78),
    "IMG_0735": (0.15, 0.00, 1.00), "IMG_0736": (0.42, 0.10, 0.85), "IMG_0729": (0.45, 0.00, 0.50), "IMG_0728": (0.02, 0.00, 0.53),
}
SHARP = {"IMG_0728", "IMG_0729"}   # the two of these shot without portrait blur
# in these two the subject mask found only the note, so the hand + sleeve are traced here (fractions of width, height)
TRACED = {"IMG_0742": [(0, .65), (.07, .63), (.09, .6), (.36, .595), (.4, .67), (.26, .70), (.26, .77), (.2, .81), (.13, .88), (.05, .95), (.04, 1), (0, 1)],
          "IMG_0743": [(0, .67), (.07, .65), (.09, .62), (.36, .61), (.42, .72), (.30, .75), (.28, .82), (.22, .87), (.13, .94), (.05, 1), (0, 1)]}
ORDER = """IMG_0742 boardroom cafebrick gardenchairs IMG_0745 library cafetables IMG_0729 brightoffice
IMG_0750 patio cafecounter meetingroom treelane IMG_0753 cafeseats IMG_0735 corridor
coworking gardenpath IMG_0751 cafebooth desk IMG_0739 terrace woodoffice lawn
IMG_0743 espresso lounge plantpatio IMG_0746 cafewindow trainingroom IMG_0728 porch
IMG_0749 gardentables cornerdesk IMG_0738 IMG_0754 laptopdesk IMG_0752 meetingchairs IMG_0736""".split()


def card_mask(im):
    """Anti-aliased mask of the paper: bright, coloured pixels give each edge, a quadratic fit smooths it."""
    lab = cv2.GaussianBlur(cv2.cvtColor(im, cv2.COLOR_BGR2LAB), (5, 5), 0).astype("float32")
    paper = (lab[..., 0] > 125) & (np.hypot(lab[..., 1] - 128, lab[..., 2] - 128) > 16)
    x0, x1, y0, y1 = 860, 2200, 1990, 2920
    pink = paper[y0:y1, x0:x1].astype("uint8")
    pink = cv2.morphologyEx(pink, cv2.MORPH_CLOSE, np.ones((61, 61), "uint8"))
    def fit(along, edge):
        along, edge = np.array(along), np.array(edge)
        for _ in range(4):  # drop outliers (fingers, corners) and refit
            c = np.polyfit(along, edge, 2); r = np.abs(np.polyval(c, along) - edge); k = r <= max(2.0, 2 * np.median(r)); along, edge = along[k], edge[k]
        return c
    cols = range(1000 - x0, 2060 - x0, 2); rows = range(2180 - y0, 2500 - y0, 2); rrows = range(2180 - y0, 2780 - y0, 2)
    top = fit(cols, [pink[:, x].argmax() for x in cols])
    low = range(1070 - x0, 2060 - x0, 2)
    bot = fit(low, [pink.shape[0] - 1 - pink[::-1, x].argmax() for x in low])
    left = fit(rows, [pink[y].argmax() for y in rows])
    right = fit(rrows, [pink.shape[1] - 1 - pink[y, ::-1].argmax() for y in rrows])
    Y, X = np.mgrid[0:pink.shape[0], 0:pink.shape[1]].astype("float32")
    inset = 3  # px inside the paper, so no old background shows on the rim
    d = np.minimum.reduce([Y - np.polyval(top, X), np.polyval(bot, X) - Y, X - np.polyval(left, Y), np.polyval(right, Y) - X]) - inset
    m = np.zeros(im.shape[:2], "float32"); m[y0:y1, x0:x1] = np.clip(d + .5, 0, 1)
    return m


def cutout():
    """Hand + note as premultiplied float BGR and alpha, placed so the note is centred in the frame."""
    im = cv2.imread(SRC); hand = cv2.imread("masks/IMG_0753.png", 0)
    hand = cv2.GaussianBlur(cv2.erode(hand, np.ones((7, 7), "uint8")), (0, 0), 2.5).astype("float32") / 255
    card = card_mask(im)
    hand[:2560, 940:] = 0; hand[:, 1035:] = 0   # beyond the fingers only the traced card counts
    alpha = np.maximum(hand, card)
    ys, xs = np.where(card > .5); cx, cy = (xs.min() + xs.max()) / 2, (ys.min() + ys.max()) / 2
    M = np.float32([[SCALE, 0, W / 2 - cx * SCALE], [0, SCALE, H / 2 - cy * SCALE]])
    pre = np.dstack([im.astype("float32") * alpha[..., None], alpha])
    pre = cv2.GaussianBlur(pre, (0, 0), .5 / SCALE * .7)   # pre-filter for the downscale
    out = cv2.warpAffine(pre, M, (W, H), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_CONSTANT)
    xl = int(np.ceil(M[0, 2])); assert xl <= 0, f"sleeve stops {xl}px short of the left edge"
    return out[..., :3], out[..., 3:]


def own_plate(name):
    """User photo with its own hand + note painted out, cropped to 9:16."""
    im = cv2.imread(f"photos/{name}.jpg"); h, w = im.shape[:2]
    fx, fy, fh = OWN[name]; ch = int(h * fh); cw = int(ch * W / H); x, y = min(int(w * fx), w - cw), int(h * fy)
    if name not in SHARP:   # their crops already stop above the hand
        s = 6; small = cv2.resize(im, (w // s, h // s), interpolation=cv2.INTER_AREA)
        m = cv2.resize(cv2.imread(f"masks/{name}.png", 0), (w // s, h // s))
        if name in TRACED: cv2.fillPoly(m, [np.int32([(px * (w // s), py * (h // s)) for px, py in TRACED[name]])], 255)
        m = cv2.dilate(m, np.ones((23, 23), "uint8"))
        m = (m > 20).astype("uint8") * 255
        fill = cv2.inpaint(small, m, 5, cv2.INPAINT_TELEA); fill = cv2.GaussianBlur(fill, (0, 0), 9)
        soft = cv2.GaussianBlur(m, (0, 0), 3).astype("float32") / 255
        soft = np.maximum(soft, (m > 0) * 1.0).astype("float32")
        soft = cv2.resize(cv2.GaussianBlur(soft, (0, 0), 2), (w, h))[..., None]
        im = (im * (1 - soft) + cv2.resize(fill, (w, h), interpolation=cv2.INTER_CUBIC) * soft).astype("uint8")
    out = cv2.resize(im[y:y + ch, x:x + cw], (W, H), interpolation=cv2.INTER_AREA)
    return lens_blur(out) if name in SHARP else out


def lens_blur(im, r=9):
    """Portrait-mode style defocus, so every background matches the user's own phone shots."""
    k = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (2 * r + 1, 2 * r + 1)).astype("float32")
    lin = (im.astype("float32") / 255) ** 2.6   # blur in light, not in pixel values: lamps bloom like real bokeh
    out = cv2.filter2D(lin, -1, k / k.sum(), borderType=cv2.BORDER_REFLECT)
    return cv2.GaussianBlur((np.clip(out, 0, 1) ** (1 / 2.6) * 255).astype("uint8"), (0, 0), 1.5)


def stock_plate(name):
    im = cv2.imread(f"stock/{name}.jpg"); h, w = im.shape[:2]
    s = max(W / w, H / h); im = cv2.resize(im, None, fx=s, fy=s, interpolation=cv2.INTER_LANCZOS4)
    h, w = im.shape[:2]; x, y = (w - W) // 2, (h - H) // 2
    return lens_blur(im[y:y + H, x:x + W])


def relight(fg, bg):
    """Nudge the hand + note toward the scene's brightness and colour, as a phone would expose it."""
    mean = bg[300:1600].reshape(-1, 3).mean(0); lum = mean.mean()
    gain = np.clip(.80 + .36 * lum / 150, .84, 1.06)
    tint = np.clip(mean / max(lum, 25), .6, 1.4) ** .13
    return fg * (gain * tint / tint.mean()).astype("float32")


def frames():
    fg, a = cutout()
    for n in ORDER:
        bg = own_plate(n) if n in OWN else stock_plate(n)
        yield n, np.clip(relight(fg, bg) + bg * (1 - a), 0, 255).astype("uint8")


if __name__ == "__main__":
    assert len(ORDER) == len(set(ORDER)) == 45, len(ORDER)
    shots = list(frames())
    cells = [cv2.resize(f, (270, 480), interpolation=cv2.INTER_AREA) for _, f in shots]
    cv2.imwrite("renders/sheet.jpg", np.vstack([np.hstack(cells[i:i + 9]) for i in range(0, 45, 9)]))
    if "--sheet" in sys.argv: sys.exit()
    p = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "bgr24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
                          "-i", "reference.mp4", "-map", "0:v", "-map", "1:a", "-t", "7.5",
                          "-vf", "scale=out_color_matrix=bt709:out_range=tv", "-colorspace", "bt709", "-color_primaries", "bt709", "-color_trc", "bt709",
                          "-c:v", "libx264", "-crf", "15", "-preset", "slow", "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "256k", "-movflags", "+faststart",
                          "renders/comsats-career-fair.mp4"], stdin=subprocess.PIPE)
    for _, f in shots:
        for _ in range(HOLD): p.stdin.write(f.tobytes())
    p.stdin.close(); assert p.wait() == 0
