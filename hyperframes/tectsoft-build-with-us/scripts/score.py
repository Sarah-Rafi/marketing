"""Sound effects (music is a licensed track in assets/bgm/, see index.html)
Originally: upbeat score + sound effects for TECTSOFT "build with us" (remake of a 15 s kinetic-type studio reel).
Synthesised from scratch (seeded, no samples). 124 bpm, D major: D - Bm - G - A.
Light plucks under "hi / we are", full groove while the work piles up, drops out on the cut, resolves on the end card.
Writes assets/music/score.wav and assets/sfx/sfx.wav.  Run:  ~/.venvs/kokoro/bin/python scripts/score.py
Sound helpers copied from tectsoft-at-softec/scripts/score.py.
"""

import os
import re
import wave

import numpy as np

SR = 48000
DUR = 16.0
N = int(SR * DUR)
rng = np.random.default_rng(20261204)
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BEAT = 60 / 124

# Cues: must match T in index.html.
T = dict(hi=0.15, we=1.05, name=1.4, push=2.2, big=3.15, pile=3.4, glitch=9.55, cut=10.0, c1=10.61, c2=10.82, c3=11.08, end=11.8)
CARDS = 16
PILE_AT = [round(T["pile"] + 5.9 * (i / CARDS) ** 0.75, 3) for i in range(CARDS)]
VOICE = [(0.12, 0.7), (1.0, 1.26), (2.3, 1.52), (10.5, 1.07)]  # (start, length) of v1..v4, for ducking
_html = open(os.path.join(ROOT, "index.html")).read()
for k, v in T.items():
    assert re.search(rf"\b{k}: {v}\b", _html), f"cue {k} drifted from index.html"
assert "T.pile + 5.9 * Math.pow(i / cards.length, 0.75)" in _html and _html.count('class="card') == CARDS, "pile timing drifted"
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


# ---------- sfx, on the visible actions ----------
sfx = np.zeros((2, N))
E = T["end"]
place(sfx, glass_sweep(0.5, 0.06), T["push"] - 0.1)  # zoom through
place(sfx, glass_sweep(0.45, 0.05, up=False), T["big"] - 0.15)
place(sfx, glass_sweep(0.6, 0.06, up=False), E - 0.25)
k = E + 1.4  # URL typing, KEYS in index.html
assert "const KEYS = 1.4;" in _html
for i in range(len("tectsoft.com")):
    place(sfx, key_click(rng.uniform(0.1, 0.13)), k + i * 0.06, rng.uniform(-0.15, 0.15))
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


write(os.path.join(ROOT, "assets/sfx/sfx.wav"), sfx, -12.0)  # soft: sweeps and typing only
