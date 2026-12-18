"""Reference footage -> assets/video/footage.mp4 in TECTSOFT colours; every frame, cut and caption kept as is.

mint green tiles/words -> TectSoft Blue, coral accents -> Logo Blue, black icons/type -> Midnight Navy.
The warm grey ground and the white robots are left alone (low saturation, high value).
Usage: python -I scripts/recolor.py <reference.mp4> [out.mp4 | still.png <time s>]
"""

import subprocess
import sys

import numpy as np

W, H = 720, 1280


def rgb_to_hsv(x):
    mx, mn = x.max(-1), x.min(-1)
    d = mx - mn
    r, g, b = x[..., 0], x[..., 1], x[..., 2]
    safe = np.where(d == 0, 1, d)
    h = np.where(mx == r, ((g - b) / safe) % 6, np.where(mx == g, (b - r) / safe + 2, (r - g) / safe + 4)) * 60
    h = np.where(d == 0, 0, h)
    s = np.where(mx == 0, 0, d / np.where(mx == 0, 1, mx))
    return h, s, mx


def hsv_to_rgb(h, s, v):
    c = v * s
    hp = (h % 360) / 60
    x = c * (1 - np.abs(hp % 2 - 1))
    z = np.zeros_like(h)
    i = hp.astype(int) % 6
    rgb = np.select(
        [i[..., None] == k for k in range(6)],
        [np.stack(t, -1) for t in [(c, x, z), (x, c, z), (z, c, x), (z, x, c), (x, z, c), (c, z, x)]],
    )
    return rgb + (v - c)[..., None]


def band(h, centre, full, edge):
    """1 within +-full degrees of centre, fading to 0 at +-edge."""
    dist = np.abs((h - centre + 180) % 360 - 180)
    return np.clip((edge - dist) / (edge - full), 0, 1)


def box(x, r):
    """Box blur, radius r px (separable, via cumulative sums)."""
    for ax in (0, 1):
        c = np.cumsum(np.pad(x, [(r + 1, r) if a == ax else (0, 0) for a in (0, 1)], mode="edge"), axis=ax)
        x = (np.take(c, range(2 * r + 1, c.shape[ax]), axis=ax) - np.take(c, range(0, c.shape[ax] - 2 * r - 1), axis=ax)) / (2 * r + 1)
    return x


def ramp(x, a, b):
    return np.clip((x - a) / (b - a), 0, 1)


NAVY = np.array([6, 22, 43]) / 255  # Midnight Navy #06162B


def recolor(frame):
    x = frame.astype(np.float32) / 255
    h, s, v = rgb_to_hsv(x)
    sat = ramp(s, 0.05, 0.16)
    # the ground is h~15 s~0.04 and the pale glass tiles h~140 s~0.07: hue tells them apart, so green gets a low floor
    # the saturation gate is blurred: compression blocks in the pale tiles sit right at it and would flicker green/blue
    green = band(h, 148, 32, 58) * box(ramp(s, 0.03, 0.07), 6)
    coral = band(h, 10, 22, 40) * ramp(s, 0.14, 0.28)
    # mint (s~0.34) -> TectSoft Blue #3C94DD (h 207, s 0.73); pale glass tiles become pale blue glass
    g_rgb = hsv_to_rgb(np.full_like(h, 207), np.clip(s * 2.1, 0, 0.78), v)
    # coral -> Logo Blue #0A6FCE (h 209)
    c_rgb = hsv_to_rgb(np.full_like(h, 210), np.clip(s * 1.75, 0, 0.95), v * 0.92)
    out = x * (1 - green - coral)[..., None] + g_rgb * green[..., None] + c_rgb * coral[..., None]
    # blacks -> navy: lift only dark, unsaturated pixels; white/grey untouched
    dark = (1 - ramp(v, 0.04, 0.42)) ** 1.2 * (1 - sat)
    out = out + (NAVY - out * 0.3) * dark[..., None]
    return (np.clip(out, 0, 1) * 255 + 0.5).astype(np.uint8)


def main():
    src, dst = sys.argv[1], sys.argv[2] if len(sys.argv) > 2 else "assets/video/footage.mp4"
    still = dst.endswith(".png")
    pre = ["-ss", sys.argv[3]] if still else []
    rd = subprocess.Popen(["ffmpeg", "-v", "error", *pre, "-i", src, *(["-frames:v", "1"] if still else []), "-f", "rawvideo", "-pix_fmt", "rgb24", "-"], stdout=subprocess.PIPE)
    enc = ["-c:v", "libx264", "-crf", "14", "-preset", "slow", "-pix_fmt", "yuv420p", "-movflags", "+faststart"]
    wr = subprocess.Popen(
        ["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", "24", "-i", "-",
         "-vf", "scale=1080:1920:flags=lanczos,setsar=1", *([] if still else enc), dst],
        stdin=subprocess.PIPE,
    )
    n = 0
    while buf := rd.stdout.read(W * H * 3):
        wr.stdin.write(recolor(np.frombuffer(buf, np.uint8).reshape(H, W, 3)).tobytes())
        n += 1
    wr.stdin.close()
    assert wr.wait() == 0 and rd.wait() == 0 and n > 0
    print(f"{n} frames -> {dst}")


if __name__ == "__main__":
    main()
