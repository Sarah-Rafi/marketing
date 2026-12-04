"""Original chill score + sound effects for TECTSOFT "That app idea", synthesised from scratch (seeded, no samples).

100 bpm electric-piano groove in D: Gmaj7 - F#m7 - Em9 - A6, resolving on Dmaj9 at the end card.
Writes assets/music/score.wav and assets/sfx/sfx.wav.
Run:  ~/.venvs/kokoro/bin/python scripts/score.py
Sound helpers adapted from next-big-idea-trailer/scripts/score.py.
"""

import os
import re
import wave

import numpy as np

SR = 48000
DUR = 22.0
N = int(SR * DUR)
rng = np.random.default_rng(20261201)
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BEAT = 0.6  # 100 bpm

# Cues: must match `T`, CODE_AT, CPS, TYPE_AT and GAPS in index.html.
T = dict(build=3.6, people=9.6, launch=12.6, end=15.6, code=5.6, test=7.6, tap=10.2, live=14.05)
CODE_AT, CPS = 5.75, 90
CODE_LINES = [22, 10, 15, 27, 6]  # characters per code line
TYPE_AT = T["end"] + 1.6
GAPS = [0.09, 0.07, 0.1, 0.08, 0.11, 0.07, 0.09, 0.13, 0.08, 0.07, 0.1, 0.08]
_html = open(os.path.join(ROOT, "index.html")).read()
assert f"CPS = {CPS}" in _html and f"CODE_AT = {CODE_AT}" in _html, "code typing cues drifted from index.html"
assert re.search(r"live: 14\.05", _html), "cue T.live drifted from index.html"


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
CHORDS = [  # voicings around the middle of the keyboard
    ("G", [55, 59, 62, 66], 43),  # Gmaj7
    ("F#m", [54, 57, 61, 64], 42),  # F#m7
    ("Em", [52, 55, 59, 62, 66], 40),  # Em9
    ("A", [57, 61, 64, 66], 45),  # A6
]
BAR = 4 * BEAT
music = np.zeros((2, N))
drums = np.zeros((2, N))
kicks = []

bar = 0
at = 0.0
while at < T["end"] - 1e-6:
    _, notes, root = CHORDS[bar % 4]
    length = min(BAR, T["end"] - at)
    place(music, pad([midi(m) for m in notes], length + 0.5, amp=0.06 if at < T["build"] else 0.075), at)
    # e-piano comping: chord on 1, lighter re-strike on the "and" of 2
    for off, a in ((0.0, 0.045), (1.5 * BEAT, 0.028)):
        if at + off < T["end"] - 0.05:
            for k, m in enumerate(notes):
                place(music, epiano(midi(m), min(1.6, T["end"] - at - off + 0.4), a), at + off + k * 0.012, -0.2 + 0.1 * k)
    for b in range(4):
        tb = at + b * BEAT
        if tb >= T["end"] - 1e-6:
            break
        if tb >= T["build"] - 1e-6:
            if b in (0, 2):
                place(drums, kick(0.42), tb)
                kicks.append(tb)
            if b in (1, 3):
                place(drums, snap(0.07), tb, 0.1)
            for s in range(4):
                place(drums, shaker(0.016 if s % 2 else 0.026), tb + s * BEAT / 4, 0.35)
            place(music, sub(midi(root - 12 if root > 40 else root), BEAT * (0.9 if b % 2 == 0 else 0.45), 0.11), tb)
        if tb >= T["people"] - 1e-6:  # arpeggio joins for the people + launch beats
            seq = [notes[1] + 12, notes[2] + 12, notes[3] + 12, notes[2] + 12]
            for e in range(2):
                place(music, pluck(midi(seq[(b * 2 + e) % 4]), 0.7, 0.03), tb + e * BEAT / 2, -0.35 + 0.7 * ((b + e) % 2))
    bar += 1
    at += BAR

# Hook: two open e-piano notes over the first chords — a question.
for t0, m in ((0.3, 74), (1.5, 78), (2.4, 76)):
    place(music, epiano(midi(m), 1.8, 0.04), t0, 0.25)

# End card: resolve on Dmaj9 and let it ring out.
DMAJ9 = [50, 57, 62, 64, 66, 69]
place(music, pad([midi(m) for m in DMAJ9], DUR - T["end"], amp=0.09, a=0.15, r=3.5), T["end"])
for k, m in enumerate(DMAJ9[1:]):
    place(music, epiano(midi(m), 4.5, 0.045), T["end"] + k * 0.03, -0.2 + 0.1 * k)
for k, m in enumerate((74, 78, 81, 86)):
    place(music, pluck(midi(m), 1.6, 0.03), T["end"] + 0.35 + k * 0.14, -0.3 + 0.2 * k)
place(music, sub(midi(38), 2.5, 0.12), T["end"])
place(drums, kick(0.4), T["end"])

# Gentle sidechain: the bed dips under each kick.
t = t_arr(N)
duck = np.ones(N)
for k in kicks:
    m = (t >= k) & (t < k + 0.4)
    duck[m] = np.minimum(duck[m], 1 - 0.28 * np.exp(-(t[m] - k) / 0.11))
music = np.stack([reverb(music[0], 2.4, 0.3), reverb(music[1], 2.4, 0.3)]) * duck + drums
music *= np.minimum(t / 0.05, 1) * np.clip((DUR - t) / 2.5, 0, 1)

# ---------- sfx, on the visible actions ----------
sfx = np.zeros((2, N))
place(sfx, scratch(0.95), 0.15)  # pen draws the phone outline
for i in range(1, 10):  # the inner strokes
    place(sfx, scratch(0.28, 0.028), 0.75 + i * 0.13, -0.3 + 0.06 * i)
for i, c in enumerate([1.95, T["build"], T["code"], T["test"], T["people"], T["launch"], T["end"]]):
    place(sfx, glass_sweep(0.7, 0.07 if i else 0.04, up=i % 2 == 0), c - 0.42, 0.3 if i % 2 else -0.3)
place(sfx, chime(81, 0.03), 3.3)  # sketch becomes the phone
for i in range(6):  # wireframe blocks draw
    place(sfx, pop(0.03, 1300), T["build"] + 0.15 + i * 0.09, -0.2 + 0.08 * i)
for i in range(4):  # swatches + type chip
    place(sfx, pop(0.045, 1000 + 120 * i), T["build"] + 0.6 + i * 0.09, 0.5)
place(sfx, pop(0.045, 800), T["build"] + 0.75, -0.5)
place(sfx, glass_sweep(0.6, 0.03), T["build"] + 1.15)  # colour fills
k, n = CODE_AT, 0
for ln in CODE_LINES:  # a click on every third character typed
    for c in range(ln):
        if n % 3 == 0:
            place(sfx, key_click(rng.uniform(0.06, 0.08)), k + c / CPS, rng.uniform(-0.3, 0.1))
        n += 1
    k += ln / CPS + 0.05
place(sfx, glass_sweep(0.9, 0.035, up=False), T["test"] + 0.2)  # scan beam
for i, m in enumerate((79, 83, 86, 90)):  # checks
    place(sfx, chime(m, 0.035), T["test"] + 0.42 + i * 0.13, 0.25)
place(sfx, pop(0.08, 700), T["tap"])  # tap
place(sfx, chime(86, 0.04), T["tap"] + 0.03)  # heart
for i in range(4):  # people arrive
    place(sfx, pop(0.035, 900 + 80 * i), T["tap"] + 0.2 + i * 0.09, -0.5 + 0.33 * i)
for i, m in enumerate((74, 76, 78, 81, 86)):  # stars fill
    place(sfx, chime(m, 0.04), T["tap"] + 0.9 + i * 0.14, -0.4 + 0.2 * i)
for c in (2.27, T["build"], T["code"], T["test"], T["people"], T["launch"]):  # coloured squiggle under each label
    place(sfx, scratch(0.4, 0.022), c + 0.3, 0.15)
for burst, n in ((T["tap"] + 1.5, 6), (T["live"], 8)):  # confetti
    for i in range(n):
        place(sfx, pop(0.03, 1100 + 90 * i), burst + 0.03 * i, -0.6 + 1.2 * i / n)
place(sfx, riser(1.1), T["launch"] + 0.3)  # publishing
for i, m in enumerate((74, 78, 81, 86)):  # LIVE
    place(sfx, chime(m, 0.035), T["live"] + i * 0.03)
place(sfx, glass_sweep(0.5, 0.04), T["live"])
for i in range(2):  # stores
    place(sfx, pop(0.05, 950), T["launch"] + 0.5 + i * 0.12, -0.25 + 0.5 * i)
k = TYPE_AT  # keyboard on the end-card URL
for g in GAPS:
    place(sfx, key_click(rng.uniform(0.11, 0.14)), k, rng.uniform(-0.15, 0.15))
    k += g
place(sfx, pop(0.06), T["end"] + 3.0)  # email
place(sfx, pop(0.07), T["end"] + 3.3, 0.2)  # button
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
