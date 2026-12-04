"""Original deep-house score + sound effects for TECTSOFT AT SOFTEC (reel), synthesised from scratch (seeded, no samples).

120 bpm, A minor: Am9 - Fmaj7 - Cmaj7 - Em7. Intro (letter juggle) and the zoom into the mug are pads only; the beat drops when the mug is left alone at 5.0 s.
Writes assets/music/score.wav and assets/sfx/sfx.wav.
Run:  ~/.venvs/kokoro/bin/python scripts/score.py
Sound helpers copied from tectsoft-app-idea/scripts/score.py.
"""

import os
import re
import wave

import numpy as np

SR = 48000
DUR = 22.0
N = int(SR * DUR)
rng = np.random.default_rng(20261203)
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BEAT = 0.5  # 120 bpm

# Cues: must match T, CUTS, TYPE_AT and GAPS in index.html.
T = dict(roll=0.35, refl=1.6, flip=2.0, label=2.9, merch=4.0, pile=4.7, drop=6.25, dump=7.0, clip=11.25, hero=14.5, end=16.0)
CUTS = [7.0, 7.375, 7.75, 8.125, 8.5, 8.875, 9.25, 9.5, 9.75, 10.25, 10.5, 10.75]
TYPE_AT = T["end"] + 2.3
GAPS = [0.09, 0.07, 0.1, 0.08, 0.11, 0.07, 0.09, 0.13, 0.08, 0.07, 0.1, 0.08]
_html = open(os.path.join(ROOT, "index.html")).read()
for k, v in T.items():
    assert re.search(rf"\b{k}: {v}\b", _html), f"cue {k} drifted from index.html"
assert str(CUTS)[1:-1] in _html, "CUTS drifted from index.html"


def midi(n):
    return 440.0 * 2 ** ((n - 69) / 12)


def t_arr(n):
    return np.arange(n) / SR


def fft_filter(x, lo=None, hi=None, slope=6.0):
    X = np.fft.rfft(x)
    f = np.fft.rfftfreq(len(x), 1 / SR)
    g = np.ones_like(f)
    if hi:
        g *= 1 / np.sqrt(1 + (f / hi) ** slope)
    if lo:
        g *= 1 / np.sqrt(1 + (lo / np.maximum(f, 1e-3)) ** slope)
    return np.fft.irfft(X * g, len(x))


def place(buf, sig, at, pan=0.0):
    i = int(at * SR)
    j = min(i + len(sig), N)
    if j <= i:
        return
    buf[0, i:j] += sig[: j - i] * np.sqrt(0.5 * (1 - pan))
    buf[1, i:j] += sig[: j - i] * np.sqrt(0.5 * (1 + pan))


def reverb(x, secs=2.2, wet=0.28):
    n = int(secs * SR)
    t = t_arr(n)
    ir = fft_filter(rng.standard_normal(n) * np.exp(-t * 6.4 / secs), hi=5000)
    ir /= np.sqrt(np.sum(ir ** 2))
    L = len(x) + n
    y = np.fft.irfft(np.fft.rfft(x, L) * np.fft.rfft(ir, L), L)[: len(x)]
    return (1 - wet) * x + wet * y


# ---------- instruments ----------
def epiano(f, dur, amp=0.05):
    """FM electric piano: bell-ish attack that mellows, gentle tremolo."""
    n = int(dur * SR)
    t = t_arr(n)
    idx = 1.6 * np.exp(-t * 5) + 0.25
    x = np.sin(2 * np.pi * f * t + idx * np.sin(2 * np.pi * f * t))
    x += 0.12 * np.sin(2 * np.pi * f * 7 * t) * np.exp(-t * 14)  # tine ping
    trem = 1 + 0.12 * np.sin(2 * np.pi * 4.6 * t)
    env = np.minimum(t / 0.004, 1) * np.exp(-t * 1.1)
    env *= np.clip((dur - t) / 0.08, 0, 1)
    return amp * x * trem * env


def pad(freqs, dur, amp=0.05, a=0.6, r=0.8):
    n = int(dur * SR)
    t = t_arr(n)
    out = np.zeros(n)
    for f in freqs:
        for det in (-0.003, 0.0, 0.0035):
            ph = rng.uniform(0, 2 * np.pi)
            p = 2 * np.pi * f * (1 + det) * t + ph
            out += np.sin(p) + 0.3 * np.sin(2 * p) + 0.12 * np.sin(3 * p)
    out = fft_filter(out, hi=2200, slope=4)
    env = np.minimum(t / a, 1) * np.clip((dur - t) / r, 0, 1)
    return amp * out / (3 * len(freqs)) * env


def kick(amp=0.5):
    n = int(0.4 * SR)
    t = t_arr(n)
    f = 46 + 95 * np.exp(-t * 32)
    return amp * np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-t * 8)


def snap(amp=0.09):
    n = int(0.18 * SR)
    t = t_arr(n)
    body = fft_filter(rng.standard_normal(n), lo=1200, hi=6000) * np.exp(-t * 38)
    return amp * body


def shaker(amp=0.02):
    n = int(0.07 * SR)
    t = t_arr(n)
    return amp * fft_filter(rng.standard_normal(n), lo=5000, hi=12000) * np.sin(np.pi * t / t[-1]) ** 2


def sub(f, dur, amp=0.12):
    n = int(dur * SR)
    t = t_arr(n)
    x = np.sin(2 * np.pi * f * t) + 0.25 * np.sin(4 * np.pi * f * t)
    return amp * x * np.minimum(t / 0.015, 1) * np.clip((dur - t) / 0.06, 0, 1)


def pluck(f, dur=0.8, amp=0.04):
    n = int(dur * SR)
    t = t_arr(n)
    x = sum(np.sin(2 * np.pi * f * k * t) * np.exp(-t * (4 + 3 * k)) / k ** 1.5 for k in range(1, 6))
    return amp * x * np.minimum(t / 0.003, 1)


# ---------- sfx ----------
def glass_sweep(dur=0.7, amp=0.08, up=True):
    n = int(dur * SR)
    t = t_arr(n)
    p = t / dur if up else 1 - t / dur
    x = rng.standard_normal(n)
    bands = [fft_filter(x, lo=lo, hi=hi, slope=8) for lo, hi in ((1800, 3500), (3500, 6500), (6500, 11000))]
    w = [np.clip(1 - abs(p * 2 - k), 0, 1) for k in range(3)]
    air = sum(wk * bk for wk, bk in zip(w, bands))
    ph = 2 * np.pi * np.cumsum(2600 + 2200 * p) / SR
    shimmer = 0.06 * (np.sin(ph) + 0.5 * np.sin(1.5 * ph + 1.3))
    return amp * (air / (np.std(air) + 1e-9) * 0.25 + shimmer) * np.sin(np.pi * t / dur) ** 2


def pop(amp=0.06, f0=900):
    n = int(0.09 * SR)
    t = t_arr(n)
    f = f0 + 500 * np.exp(-t * 60)
    return amp * np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-t * 55)


def key_click(amp=0.12):
    n = int(0.06 * SR)
    t = t_arr(n)
    tick = fft_filter(rng.standard_normal(n), lo=1500, hi=7000) * np.exp(-t * 350)
    thock = np.sin(2 * np.pi * rng.uniform(170, 210) * t) * np.exp(-t * 90) * 0.6
    return amp * (tick + thock)


def scratch(dur, amp=0.035):
    """Pen on paper."""
    n = int(dur * SR)
    t = t_arr(n)
    x = fft_filter(rng.standard_normal(n), lo=2500, hi=8000)
    mod = 0.55 + 0.45 * np.sin(2 * np.pi * 7.3 * t + 2 * np.sin(2 * np.pi * 1.9 * t))
    return amp * x * mod * np.minimum(t / 0.05, 1) * np.clip((dur - t) / 0.08, 0, 1)


def chime(m, amp=0.035):
    return pluck(midi(m), 0.9, amp)


def riser(dur, amp=0.025):
    n = int(dur * SR)
    t = t_arr(n)
    p = t / dur
    tone = np.sin(2 * np.pi * np.cumsum(500 + 900 * p ** 1.5) / SR)
    return amp * tone * p ** 2 * np.clip((dur - t) / 0.05, 0, 1)


# ---------- music ----------
CHORDS = [([57, 60, 64, 67, 71], 33), ([53, 57, 60, 64], 41), ([55, 59, 60, 64], 36), ([52, 55, 59, 62], 40)]  # Am9 Fmaj7 Cmaj7 Em7
BAR = 4 * BEAT
music = np.zeros((2, N))
drums = np.zeros((2, N))
kicks = []
E = T["end"]
for bar in range(int(E / BAR) + 1):
    at = bar * BAR
    if at >= E - 1e-6:
        break
    notes, root = CHORDS[bar % 4]
    place(music, pad([midi(m) for m in notes], BAR + 0.5, amp=0.06, a=0.5 if at < T["pile"] else 0.15, r=0.5), at)
    for b in range(4):
        tb = at + b * BEAT
        if tb >= E - 1e-6:
            continue
        groove = T["pile"] - 1e-6 <= tb < T["hero"] - 1e-6
        if groove:
            place(drums, kick(0.5), tb)
            kicks.append(tb)
            place(drums, shaker(0.03), tb + BEAT / 2, 0.3)  # open off-beat hat
            place(drums, shaker(0.012), tb + BEAT / 4, -0.3)
            place(drums, shaker(0.012), tb + 3 * BEAT / 4, -0.3)
            if b in (1, 3):
                place(drums, snap(0.06), tb, 0.1)
            place(music, sub(midi(root if root < 40 else root - 12), BEAT * 0.4, 0.13), tb + BEAT / 2)
            for k, m in enumerate(notes[1:]):  # muted off-beat stab
                place(music, epiano(midi(m), 0.22, 0.02), tb + BEAT / 2 + k * 0.005, -0.25 + 0.15 * k)
        elif tb >= T["flip"] - 1e-6 and b in (1, 3):
            place(drums, snap(0.03), tb, 0.1)  # soft rim before the drop

# Hook: low e-piano notes under the letter roll.
for t0, m in ((0.3, 69), (1.6, 72), (2.0, 76), (2.9, 71)):
    place(music, epiano(midi(m), 1.8, 0.03), t0, 0.2)
place(music, sub(midi(33), 1.2, 0.12), T["label"])

# End card: resolve on Am(add9) low and let it ring.
END = [45, 52, 57, 59, 60, 64]
place(music, pad([midi(m) for m in END], DUR - E, amp=0.08, a=0.2, r=3.0), E)
for k, m in enumerate(END[2:]):
    place(music, epiano(midi(m), 4.0, 0.032), E + 0.2 + k * 0.04, -0.2 + 0.12 * k)
place(music, sub(midi(33), 2.5, 0.12), E)
place(drums, kick(0.42), E)

t = t_arr(N)
duck = np.ones(N)
for k in kicks:
    m = (t >= k) & (t < k + 0.4)
    duck[m] = np.minimum(duck[m], 1 - 0.35 * np.exp(-(t[m] - k) / 0.12))
music = np.stack([fft_filter(reverb(music[0], 2.2, 0.28), hi=6000), fft_filter(reverb(music[1], 2.2, 0.28), hi=6000)]) * duck + drums
music *= np.minimum(t / 0.03, 1) * np.clip((DUR - t) / 2.5, 0, 1)

# ---------- sfx, on the visible actions ----------
sfx = np.zeros((2, N))
for i in range(8):  # letter columns roll: soft mechanical ticks, slowing as each stops
    for j in range(9):
        place(sfx, key_click(0.035 * (1 - j / 10)), T["roll"] + i * 0.06 + 0.08 + j ** 1.4 * 0.045, -0.5 + 0.14 * i)
place(sfx, glass_sweep(0.6, 0.05), T["refl"] - 0.1, -0.2)  # reflection appears
place(sfx, glass_sweep(0.7, 0.07, up=False), T["flip"] - 0.1, 0.2)  # flips upright
for i in range(8):
    for j in range(7):
        place(sfx, key_click(0.03 * (1 - j / 9)), T["flip"] + i * 0.05 + 0.1 + j ** 1.4 * 0.045, -0.5 + 0.14 * i)
place(sfx, glass_sweep(0.7, 0.06), T["merch"] - 0.35)  # cut to the merch table
PILE_N = 26  # mugs and diaries thrown onto the cup: a soft thud as each lands (PILE_LAND in index.html)
assert f"PILE_N = {PILE_N};" in _html, "PILE_N drifted from index.html"
for i in range(PILE_N):
    land = T["pile"] + 0.3 + 0.95 * (i / (PILE_N - 1)) ** 0.8
    place(sfx, kick(0.22 if i == 0 else 0.12), land, -0.4 + 0.8 * ((i * 7) % PILE_N) / PILE_N)
    place(sfx, key_click(0.04), land, 0.3 - 0.6 * ((i * 5) % PILE_N) / PILE_N)
place(sfx, key_click(0.06), T["drop"] - 0.25, 0.2)
for i, c in enumerate(CUTS[1:] + [T["clip"], T["hero"]]):  # a soft shutter tick on each hard cut
    place(sfx, key_click(0.06), c, -0.3 + 0.05 * (i % 12))
place(sfx, glass_sweep(0.8, 0.07, up=False), T["end"] - 0.4)
k = TYPE_AT  # keyboard on the end-card URL
for g in GAPS:
    place(sfx, key_click(rng.uniform(0.1, 0.13)), k, rng.uniform(-0.15, 0.15))
    k += g
sfx = np.stack([reverb(sfx[0], 0.8, 0.15), reverb(sfx[1], 0.8, 0.15)])


def write(path, x, peak_db):
    assert np.isfinite(x).all() and x.shape == (2, N)
    x = x / (np.max(np.abs(x)) + 1e-9) * 10 ** (peak_db / 20)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with wave.open(path, "wb") as w:
        w.setnchannels(2)
        w.setsampwidth(2)
        w.setframerate(SR)
        w.writeframes((np.clip(x.T, -1, 1) * 32767).astype("<i2").tobytes())
    print("wrote", path)


write(os.path.join(ROOT, "assets/music/score.wav"), music, -3.0)
write(os.path.join(ROOT, "assets/sfx/sfx.wav"), sfx, -6.0)
