"""End-card sound effects (glass sweep + keyboard clicks), synthesised, seeded.

Writes assets/audio/sfx.wav. Run:  ~/.venvs/kokoro/bin/python scripts/sfx.py
Sound helpers copied from fitness-at-home-pitch/scripts/score.py.
"""

import os
import wave

import numpy as np

SR = 48000
DUR = 13.5
N = int(SR * DUR)
rng = np.random.default_rng(20261201)
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

# Must match index.html: END_AT, TYPE_AT, GAPS.
END_AT = 8.83
TYPE_AT = END_AT + 1.0
GAPS = [0.09, 0.07, 0.1, 0.08, 0.11, 0.07, 0.09, 0.13, 0.08, 0.07, 0.1, 0.08]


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


def glass_sweep(dur=0.7, amp=0.09):
    n = int(dur * SR)
    t = t_arr(n)
    p = t / dur
    x = rng.standard_normal(n)
    bands = [fft_filter(x, lo=lo, hi=hi, slope=8) for lo, hi in ((1800, 3500), (3500, 6500), (6500, 11000))]
    w = [np.clip(1 - abs(p * 2 - k), 0, 1) for k in range(3)]
    air = sum(wk * bk for wk, bk in zip(w, bands))
    ph = 2 * np.pi * np.cumsum(2600 + 2200 * p) / SR
    shimmer = 0.06 * (np.sin(ph) + 0.5 * np.sin(1.5 * ph + 1.3))
    return amp * (air / (np.std(air) + 1e-9) * 0.25 + shimmer) * np.sin(np.pi * p) ** 2


def key_click(amp=0.15):
    n = int(0.06 * SR)
    t = t_arr(n)
    tick = fft_filter(rng.standard_normal(n), lo=1500, hi=7000) * np.exp(-t * 350)
    thock = np.sin(2 * np.pi * rng.uniform(170, 210) * t) * np.exp(-t * 90) * 0.6
    return amp * (tick + thock)


def pop(amp=0.08):
    n = int(0.12 * SR)
    t = t_arr(n)
    return amp * np.sin(2 * np.pi * (900 - 2500 * t) * t) * np.exp(-t * 40)


def place(buf, sig, at, pan=0.0):
    i = int(at * SR)
    j = min(i + len(sig), N)
    buf[0, i:j] += sig[: j - i] * np.sqrt(0.5 * (1 - pan))
    buf[1, i:j] += sig[: j - i] * np.sqrt(0.5 * (1 + pan))


sfx = np.zeros((2, N))
place(sfx, glass_sweep(0.7, 0.09), END_AT - 0.42)  # call screen -> logo
k = TYPE_AT
for g in GAPS:
    place(sfx, key_click(rng.uniform(0.13, 0.17)), k, rng.uniform(-0.15, 0.15))
    k += g
place(sfx, pop(0.07), END_AT + 2.2)  # email
place(sfx, pop(0.08), END_AT + 2.45, 0.2)  # button

sfx = sfx / np.max(np.abs(sfx)) * 10 ** (-3 / 20)
assert np.isfinite(sfx).all() and sfx.shape == (2, N)
os.makedirs(os.path.join(ROOT, "assets/audio"), exist_ok=True)
with wave.open(os.path.join(ROOT, "assets/audio/sfx.wav"), "wb") as w:
    w.setnchannels(2)
    w.setsampwidth(2)
    w.setframerate(SR)
    w.writeframes((sfx.T * 32767).astype("<i2").tobytes())
print("wrote assets/audio/sfx.wav")
