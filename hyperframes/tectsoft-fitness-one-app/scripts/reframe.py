"""Widens the landscape take into a full-screen 9:16 shot with space around the speaker (the user: "zoom out", "no frame").

The take is 1620x1080 and its top edge cuts the crown of the head, so a plain 9:16 crop could only zoom in. Instead the
speaker is lifted out with person masks (person_mask.swift), the room behind (assets/talk/room.png: the empty office, a
median of the take wherever they were not in the way) is extended upwards and softly defocused, the missing sliver of head
is completed from the outline just below it, and a desk continues the one the arms rest on.
"""
import os, subprocess, tempfile
import cv2, numpy as np

H = 1920
TOP, SH, SWID = 600, 1080, 1620       # rows added above the take; size of the take. 1 source px = 1 screen px
BOT = H - TOP - SH                    # the desk
HIJAB = np.array([52, 58, 34], "float32")  # BGR of the scarf's top edge in shadow


def lens(im, r, g=2.4):
    k = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (2 * r + 1, 2 * r + 1)).astype("float32")
    return np.clip(cv2.filter2D((im / 255) ** g, -1, k / k.sum(), borderType=cv2.BORDER_REFLECT), 0, 1) ** (1 / g) * 255


PILLARS = [(8, 106), (914, 996)]      # the dark window frames in the take (x ranges): real verticals, so they simply continue up


def make_room(path):
    """Room plate, TOP rows taller than the take. Wall and ceiling run on upwards from the top edge, melting sideways with height."""
    room = cv2.imread(path).astype("float32"); edge = room[2:16].mean(0)
    glow = np.array([196, 212, 219], "float32")           # the ceiling's own warm white
    bare = edge.copy()
    for x0, x1 in PILLARS:
        for c in range(3): bare[x0 - 8:x1 + 8, c] = np.interp(np.arange(x0 - 8, x1 + 8), [x0 - 14, x1 + 14], [edge[max(x0 - 14, 0), c], edge[x1 + 14, c]])
    up = np.zeros((TOP, SWID, 3), "float32")
    for i in range(TOP):                                   # i = rows above the take
        k = np.clip(i / 150, 0, 1); k = k * k * (3 - 2 * k)
        up[TOP - 1 - i] = cv2.GaussianBlur(bare[None], (0, 0), 6 + i * .55)[0] * (1 - .5 * k) + glow * .5 * k
    for x0, x1 in PILLARS:
        m = np.zeros(SWID, "float32"); m[x0:x1] = 1; m = cv2.GaussianBlur(m[None], (0, 0), 3)[0][None, :, None]
        up = up * (1 - m) + np.median(room[:60, x0 + 20:x1 - 20], axis=(0, 1)) * m
    return lens(np.vstack([up, room]), 13)


def main_person(m, frame):
    """Only the speaker. A colleague stands behind their shoulder on the right; there, only teal (jacket, scarf) counts.
    (After the last word the speaker leans past x 960 and this rule cuts their face: edit.py holds on an earlier frame.)"""
    f = cv2.blur(frame[:640, 960:], (7, 7)).astype("int16")
    m = m.copy(); m[:640, 960:][f[..., 1] - f[..., 2] < 8] = 0
    n, lab, st, _ = cv2.connectedComponentsWithStats((m > 140).astype("uint8"))
    keep = (lab == 1 + st[1:, cv2.CC_STAT_AREA].argmax()).astype("uint8")
    keep = cv2.morphologyEx(keep, cv2.MORPH_OPEN, np.ones((9, 9), "uint8"))
    a = np.clip((m.astype("float32") / 255 * cv2.GaussianBlur(cv2.dilate(keep, np.ones((9, 9), "uint8")).astype("float32"), (0, 0), 1.5) - .12) / .76, 0, 1)
    for y in range(800, SH):                               # resting arms: no gaps between the sleeves (pale cuffs drop out of the mask)
        x = np.flatnonzero(keep[y]);
        if len(x): a[y, x[0] + 6:x[-1] - 6] = 1
    return a


def crown_fit(a):
    """The outline near the top edge as hw^2 = p + q*y and centre = c + d*y (y in source px below the edge)."""
    ys, hw, ce = [], [], []
    for y in range(2, 62, 4):
        x = np.flatnonzero(a[y, 330:1130] > .5)
        if len(x) > 8: ys.append(y); hw.append(((x[-1] - x[0]) / 2) ** 2); ce.append(330 + (x[0] + x[-1]) / 2)
    q, p = np.polyfit(ys, hw, 1); d, c = np.polyfit(ys, ce, 1)
    return np.array([max(p, hw[0]), max(q, 120), c, np.clip(d, -.6, .6)])


def compose(frame, mask, room, fit):
    """One frame, 1620 wide (edit.py takes a 1080 px window of it). frame: 1620x1080 BGR, mask: person alpha at the same size."""
    a = np.zeros((TOP + SH, SWID), "float32"); a[TOP:] = mask
    fg = np.zeros((TOP + SH, SWID, 3), "float32"); fg[TOP:] = frame
    p, q, c, d = fit; rise = min(p / q, 85)
    if rise > 1:
        n = int(rise) + 3; row = cv2.GaussianBlur(frame[2:8].mean(0, keepdims=True).astype("float32"), (31, 1), 0)
        X = np.arange(SWID, dtype="float32")
        for y in range(-n, 3):
            hw = np.sqrt(max(p + q * y, 0)); edge = np.clip(hw - np.abs(X - (c + d * y)) + .5, 0, 1)
            if y < 0: a[TOP + y] = edge
            t = np.clip(-y / max(rise, 1), 0, 1) ** .7 * .85 if y < 0 else 0
            rim = np.clip(1 - (hw - np.abs(X - (c + d * y))) / 26, 0, 1)[:, None]
            if y < 0: fg[TOP + y] = row[0] * (1 - np.maximum(t, rim * .8)) + HIJAB * np.maximum(t, rim * .8)
    a = cv2.GaussianBlur(a, (0, 0), 1.1)[..., None]
    out = np.zeros((H, SWID, 3), "float32")
    out[:TOP + SH] = fg * a + room * (1 - a)
    # desk: pale, out of focus, with the sleeves' contact shadow and a faint sheen of what stands on it
    v = np.linspace(0, 1, BOT, dtype="float32")[:, None, None]
    sheen = cv2.GaussianBlur(out[TOP + SH - BOT:TOP + SH][::-1], (0, 0), 28)
    desk = np.array([184, 200, 212], "float32") * (.90 + .10 * v)
    out[TOP + SH:] = (desk * (.84 + .16 * v) + sheen * (.22 * (1 - v))) * (1 - .55 * np.exp(-v * BOT / 16))
    j = TOP + SH; out[j - 5:j + 6] = cv2.GaussianBlur(out[j - 16:j + 17], (0, 0), 2.2)[11:22]
    matte = np.zeros((H, SWID), "uint8"); matte[:TOP + SH] = np.round(a[..., 0] * 255)
    return out, matte


def grade(im):
    """A touch of contrast, light and colour. Done here because ffmpeg's eq filter rounds chroma down, which tints everything green.
    The last offset gives back what the 8-bit video conversion rounds away (measured against the take)."""
    im = (im - 127.5) * 1.05 + 127.5 + 5
    y = im @ np.array([.0722, .7152, .2126], "float32")
    return np.clip(y[..., None] + (im - y[..., None]) * 1.04 + np.array([4, 2, 4], "float32"), 0, 255).astype("uint8")


RANGES = [(1.60, 48.10)]   # the speaker stays on screen the whole film, so all of the take from the first word to its last frame

if __name__ == "__main__":   # -> assets/talk/wide.mp4 and matte.mp4 (the speaker's alpha, for illustrations behind them), same timing as raw.mov at 30 fps (about 12 min)
    tool = os.path.join(tempfile.gettempdir(), "person_mask")
    subprocess.run(["swiftc", "-O", "scripts/person_mask.swift", "-o", tool], check=True)
    room = make_room("assets/talk/room.png"); n = SWID * SH * 3; mw, mh = SWID // 2, SH // 2
    enc = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "bgr24", "-s", f"{SWID}x{H}", "-r", "30", "-i", "-", "-vf", "scale=out_color_matrix=bt709:out_range=tv,format=yuv420p",
                            "-colorspace", "bt709", "-color_primaries", "bt709", "-color_trc", "bt709", "-color_range", "tv",
                            "-c:v", "libx264", "-crf", "13", "-preset", "fast", "-g", "15", "-pix_fmt", "yuv420p", "assets/talk/wide.mp4"], stdin=subprocess.PIPE)
    menc = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "gray", "-s", f"{SWID}x{H}", "-r", "30", "-i", "-",
                             "-c:v", "libx264", "-crf", "8", "-preset", "fast", "-g", "15", "-pix_fmt", "yuv420p", "assets/talk/matte.mp4"], stdin=subprocess.PIPE)
    done = 0; black = np.zeros((H, SWID, 3), "uint8").tobytes(); clear = bytes(H * SWID)
    for t0, t1 in RANGES:
        f0, f1 = round(t0 * 30), round(t1 * 30); sel = f"fps=30,select=between(n\\,{f0}\\,{f1 - 1})"
        grab = lambda fmt: subprocess.Popen(["ffmpeg", "-v", "error", "-i", "assets/talk/raw.mov", "-an", "-vf", sel, "-fps_mode", "passthrough", "-f", "rawvideo", "-pix_fmt", fmt, "-"], stdout=subprocess.PIPE)
        src = grab("bgra"); masks = np.frombuffer(subprocess.run([tool, str(SWID), str(SH)], stdin=src.stdout, stdout=subprocess.PIPE, check=True).stdout, "uint8").reshape(-1, mh, mw)
        assert len(masks) == f1 - f0, (len(masks), f1 - f0)
        pic = lambda b: np.frombuffer(b, "uint8").reshape(SH, SWID, 3)
        person = lambda k, f: main_person(cv2.resize(masks[k], (SWID, SH), interpolation=cv2.INTER_LINEAR), f)
        src = grab("bgr24"); fits = np.array([crown_fit(person(k, pic(src.stdout.read(n)))) for k in range(len(masks))], "float32")
        fits = cv2.GaussianBlur(fits, (1, 19), sigmaX=.1, sigmaY=3) if len(fits) > 1 else fits   # the completed crown must not flicker
        src = grab("bgr24")
        for _ in range(f0 - done): enc.stdin.write(black); menc.stdin.write(clear)
        for k in range(len(masks)):
            f = pic(src.stdout.read(n)); im, matte = compose(f, person(k, f), room, fits[k])
            enc.stdin.write(grade(im).tobytes()); menc.stdin.write(matte.tobytes())
        done = f1; print(f"{t0}-{t1} s done", flush=True)
    enc.stdin.close(); menc.stdin.close(); assert enc.wait() == 0 and menc.wait() == 0
