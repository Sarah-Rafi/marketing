"""Original score + sound effects for TECTSOFT "Every industry", synthesised from scratch (seeded, no samples).

120 bpm e-piano groove in E: Amaj7 - B6 - G#m7 - C#m9, resolving on Emaj9 at the end card.
Writes assets/music/score.wav and assets/sfx/sfx.wav.
Run:  ~/.venvs/kokoro/bin/python scripts/score.py
Instruments/sfx copied from tectsoft-app-idea/scripts/score.py.
"""

import os
import wave

import numpy as np

SR = 48000
DUR = 26.0
N = int(SR * DUR)
rng = np.random.default_rng(20261203)
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BEAT = 0.5  # 120 bpm

# Cues: must match T, STEP, TYPE_AT and GAPS in index.html.
T = dict(b=1.5, stack=3.0, grid=16.0, end=20.0)
STEP, SITES = 1.0, 13
TYPE_AT = T["end"] + 1.6
GAPS = [0.09, 0.07, 0.1, 0.08, 0.11, 0.07, 0.09, 0.13, 0.08, 0.07, 0.1, 0.08]
_html = open(os.path.join(ROOT, "index.html")).read()
assert "T = { b: 1.5, stack: 3.0, grid: 16.0, end: 20.0 }" in _html and "STEP = 1.0" in _html, "cues drifted from index.html"
assert T["stack"] + SITES * STEP == T["grid"]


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
CHORDS = [
    ([57, 61, 64, 68], 45),  # Amaj7
    ([59, 63, 66, 68], 47),  # B6
    ([56, 59, 63, 66], 44),  # G#m7
    ([52, 56, 59, 61, 63], 49),  # C#m9 (rootless voicing)
]
BAR = 4 * BEAT
music = np.zeros((2, N))
drums = np.zeros((2, N))
kicks = []

bar, at = 0, 0.0
while at < T["end"] - 1e-6:
    notes, root = CHORDS[bar % 4]
    length = min(BAR, T["end"] - at)
    place(music, pad([midi(m) for m in notes], length + 0.5, amp=0.06 if at < T["stack"] else 0.075), at)
    for off, a in ((0.0, 0.042), (1.5 * BEAT, 0.026), (3 * BEAT, 0.02)):
        if at + off < T["end"] - 0.05:
            for k, m in enumerate(notes):
                place(music, epiano(midi(m), min(1.4, T["end"] - at - off + 0.4), a), at + off + k * 0.012, -0.2 + 0.1 * k)
    for b in range(4):
        tb = at + b * BEAT
        if tb >= T["end"] - 1e-6:
            break
        if tb >= T["stack"] - 1e-6:
            if b in (0, 2) or (b == 3 and bar % 2):
                place(drums, kick(0.42), tb)
                kicks.append(tb)
            if b in (1, 3):
                place(drums, snap(0.07), tb, 0.1)
            for s in range(4):
                place(drums, shaker(0.016 if s % 2 else 0.026), tb + s * BEAT / 4, 0.35)
            place(music, sub(midi(root - 12 if root > 40 else root), BEAT * (0.9 if b % 2 == 0 else 0.45), 0.11), tb)
        if tb >= T["stack"] + 6 - 1e-6 and tb < T["grid"]:  # arpeggio lifts the second half of the stack
            seq = [notes[1] + 12, notes[2] + 12, notes[3] + 12, notes[2] + 12]
            for e in range(2):
                place(music, pluck(midi(seq[(b * 2 + e) % 4]), 0.6, 0.028), tb + e * BEAT / 2, -0.35 + 0.7 * ((b + e) % 2))
    bar += 1
    at += BAR

# Hook motif: three open e-piano notes.
for t0, m in ((0.3, 76), (1.2, 80), (2.1, 78)):
    place(music, epiano(midi(m), 1.6, 0.04), t0, 0.25)

# End card: resolve on Emaj9.
EMAJ9 = [52, 59, 63, 64, 66, 68]
place(music, pad([midi(m) for m in EMAJ9], DUR - T["end"], amp=0.09, a=0.15, r=3.5), T["end"])
for k, m in enumerate(EMAJ9[1:]):
    place(music, epiano(midi(m), 4.5, 0.045), T["end"] + k * 0.03, -0.2 + 0.1 * k)
for k, m in enumerate((76, 80, 83, 88)):
    place(music, pluck(midi(m), 1.6, 0.03), T["end"] + 0.35 + k * 0.14, -0.3 + 0.2 * k)
place(music, sub(midi(40), 2.5, 0.12), T["end"])
place(drums, kick(0.4), T["end"])

t = t_arr(N)
duck = np.ones(N)
for k in kicks:
    m = (t >= k) & (t < k + 0.4)
    duck[m] = np.minimum(duck[m], 1 - 0.28 * np.exp(-(t[m] - k) / 0.11))
music = np.stack([reverb(music[0], 2.4, 0.3), reverb(music[1], 2.4, 0.3)]) * duck + drums
music *= np.minimum(t / 0.05, 1) * np.clip((DUR - t) / 2.5, 0, 1)

# ---------- sfx, on the visible actions ----------
sfx = np.zeros((2, N))
for i, c in enumerate([T["b"], T["stack"], T["grid"], T["end"]]):  # soft glass sweep at each section change
    place(sfx, glass_sweep(0.7, 0.05 if i else 0.035, up=i % 2 == 0), c - 0.42, 0.3 if i % 2 else -0.3)
place(sfx, glass_sweep(1.0, 0.025), 0.2)  # empty browser window draws
SCALE = [64, 66, 68, 71, 73, 76, 78, 80, 83, 85, 88, 90, 92]  # E major pentatonic, rising one note per industry
for i in range(SITES):
    side = 1 if i % 2 else -1
    land = T["stack"] + i * STEP + 0.3
    place(sfx, glass_sweep(0.35, 0.02, up=True), land - 0.35, -0.6 * side)  # window slides in (from its side)
    place(sfx, pop(0.05, 520), land, 0.3 * side)  # lands on the stack
    place(sfx, chime(SCALE[i], 0.03), T["stack"] + i * STEP + 0.4, 0.2 * side)  # widget pops
for i in range(SITES):  # mosaic tiles settle
    place(sfx, pop(0.022, 1000 + 40 * i), T["grid"] + 0.75 + 0.03 * i, -0.6 + 1.2 * i / SITES)
for c in (T["b"], T["grid"] + 0.4):  # squiggles
    place(sfx, scratch(0.4, 0.022), c + 0.35, 0.15)
k = TYPE_AT
for g in GAPS:  # keyboard on the end-card URL
    place(sfx, key_click(rng.uniform(0.11, 0.14)), k, rng.uniform(-0.15, 0.15))
    k += g
place(sfx, pop(0.06), T["end"] + 3.0)
place(sfx, pop(0.07), T["end"] + 3.3, 0.2)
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
