"""Original score + sfx for TECTSOFT "What do we build?", synthesised from scratch (seeded, no samples).

Dark phonk-style cowbell beat (the user's preferred reel sound) at 160 bpm, A harmonic minor:
- 0-1.5 s intro: 808 + muffled cowbell on the opening beats, snare roll into the drop
- 1.5-8.25 s: full beat, one card per half bar
- 8.25 "Others pitch it": beat drops out (filtered riff only); 9.0 "We ship it": hit; 9.75 "This is": riser
- 10.5 end card: drop, two bars, last ring.
SFX: only two soft glass sweeps (into the cards, into the end card). No pops, clicks or key taps.
Writes assets/music/score.wav and assets/sfx/sfx.wav.
Run:  ~/.venvs/kokoro/bin/python scripts/score.py
"""

import os
import wave

import numpy as np

SR = 48000
DUR = 15.0
N = int(SR * DUR)
rng = np.random.default_rng(20261204)
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BEAT = 0.375
BAR = 4 * BEAT
S16 = BEAT / 4

# Cues: must match index.html.
FIRST, STEP, OTHERS, SHIP, THIS, END = 1.5, 0.75, 8.25, 9, 9.75, 10.5
_html = open(os.path.join(ROOT, "index.html")).read()
for cue in ("FIRST = 1.5, STEP = 0.75, OTHERS = 8.25, SHIP = 9, THIS = 9.75, END = 10.5", "BEAT = 0.375", 'data-duration="15"'):
    assert cue in _html, f"cue drifted from index.html: {cue}"
assert _html.count('class="layer card') == 9 and abs(FIRST + 9 * STEP - OTHERS) < 1e-9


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
    i = int(round(at * SR))
    j = min(i + len(sig), N)
    if j <= i:
        return
    buf[0, i:j] += sig[: j - i] * np.sqrt(0.5 * (1 - pan))
    buf[1, i:j] += sig[: j - i] * np.sqrt(0.5 * (1 + pan))


def reverb(x, secs=1.2, wet=0.2):
    n = int(secs * SR)
    t = t_arr(n)
    ir = fft_filter(rng.standard_normal(n) * np.exp(-t * 6.4 / secs), hi=5000)
    ir /= np.sqrt(np.sum(ir ** 2))
    L = len(x) + n
    y = np.fft.irfft(np.fft.rfft(x, L) * np.fft.rfft(ir, L), L)[: len(x)]
    return (1 - wet) * x + wet * y


# ---------- instruments ----------
def cowbell(m, dur=0.22, amp=0.05):
    n = int(dur * SR)
    t = t_arr(n)
    f = midi(m)
    x = np.sign(np.sin(2 * np.pi * f * t)) + np.sign(np.sin(2 * np.pi * f * 1.48 * t))
    x = fft_filter(x, lo=f * 0.9, hi=f * 4, slope=6)
    return amp * x * np.minimum(t / 0.002, 1) * (0.7 * np.exp(-t * 28) + 0.3 * np.exp(-t * 9))


def snare(amp=0.14):
    n = int(0.25 * SR)
    t = t_arr(n)
    body = np.sin(2 * np.pi * 190 * t) * np.exp(-t * 30)
    noise = fft_filter(rng.standard_normal(n), lo=1500, hi=9000) * np.exp(-t * 22)
    return amp * np.tanh(2 * (0.6 * body + noise))


def hat(amp=0.05, open_=False):
    n = int((0.25 if open_ else 0.05) * SR)
    t = t_arr(n)
    return amp * fft_filter(rng.standard_normal(n), lo=7000, slope=8) * np.exp(-t * (14 if open_ else 70))


def kick(amp=0.22):
    n = int(0.35 * SR)
    t = t_arr(n)
    f = 48 + 170 * np.exp(-t * 35)
    body = np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-t * 7)
    click = fft_filter(rng.standard_normal(n), lo=2000) * np.exp(-t * 500) * 0.25
    return amp * np.tanh(1.6 * (body + click))


def crash(amp=0.07):
    n = int(2.0 * SR)
    t = t_arr(n)
    return amp * fft_filter(rng.standard_normal(n), lo=4000, slope=4) * np.exp(-t * 2.2)


def riser(dur, amp=0.03):
    n = int(dur * SR)
    t = t_arr(n)
    p = t / dur
    tone = np.sin(2 * np.pi * np.cumsum(500 + 900 * p ** 1.5) / SR)
    noise = fft_filter(rng.standard_normal(n), lo=3000, hi=9000) * 0.4
    return amp * (tone + noise) * p ** 2 * np.clip((dur - t) / 0.03, 0, 1)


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


# Am - F - Dm - E: (808 root, cowbell riff as (16th, midi))
CH = [
    (33, [(0, 81), (3, 81), (6, 84), (8, 81), (10, 76), (12, 80), (14, 81)]),
    (29, [(0, 77), (3, 77), (6, 81), (8, 77), (10, 72), (12, 76), (14, 77)]),
    (38, [(0, 74), (3, 74), (6, 77), (8, 74), (10, 81), (12, 77), (14, 74)]),
    (28, [(0, 76), (3, 80), (6, 83), (8, 80), (10, 76), (12, 80), (14, 83)]),
]
KICKS = [[0, 3, 6, 10], [0, 3, 6, 8, 11, 14]]

music = np.zeros((2, N))
drums = np.zeros((2, N))
hits = []  # (time, 808 note)


def beat_bar(t0, k, upto=16, harm=False):
    root, riff = CH[k % 4]
    for p in KICKS[k % 2]:
        if p < upto:
            hits.append((t0 + p * S16, root))
    for p in (4, 12):
        if p < upto:
            place(drums, snare(), t0 + p * S16, 0.05)
    for p in range(0, upto, 2):
        place(drums, hat(0.045 if p % 4 else 0.06), t0 + p * S16, -0.25)
    if k % 2 and upto == 16:
        for p in (13, 13.5, 14, 14.5, 15, 15.5):
            place(drums, hat(0.035), t0 + p * S16, 0.25)
    for p, m in riff:
        if p < upto:
            place(music, cowbell(m, amp=0.16), t0 + p * S16, -0.1)
            if harm:
                place(music, cowbell(m + 12, amp=0.06), t0 + p * S16, 0.35)


# Intro: one 808 + muffled cowbell per word (WHAT, DO, WE, BUILD?), then a snare roll into the drop.
for t0, m in ((0.0, 81), (BEAT, 84), (2 * BEAT, 80), (2.5 * BEAT, 76)):
    hits.append((t0, 33))
    place(music, fft_filter(cowbell(m, amp=0.15), hi=1600), t0, -0.1)
tt, i = 3 * BEAT, 0
while tt < FIRST - 1e-6:
    place(drums, snare(0.05 + 0.08 * i / 6), tt, 0.1 * (-1) ** i)
    tt += S16
    i += 1

# Cards: 4.5 bars of full beat (the half bar ends on "Others").
for k, t0 in enumerate(np.arange(FIRST, OTHERS - 1e-6, BAR)):
    beat_bar(t0, k, upto=int(round(min(16, (OTHERS - t0) / S16))), harm=k >= 2)
place(drums, crash(), FIRST, 0.2)

# Others pitch it: beat drops out, the riff alone through a low-pass (tension).
for p, m in CH[1][1][:4]:
    place(music, fft_filter(cowbell(m, amp=0.14), hi=1200), OTHERS + p * S16, -0.1)
# We ship it: hit.
hits.append((SHIP, 33))
place(drums, snare(0.18), SHIP)
place(drums, crash(0.08), SHIP, -0.2)
place(music, cowbell(81, dur=0.5, amp=0.16), SHIP)
place(music, cowbell(93, dur=0.5, amp=0.06), SHIP, 0.35)
# This is: riser into the end card.
place(music, riser(END - THIS), THIS)

# End card: drop, two bars, then the last 808 + cowbell ring.
for k in range(2):
    beat_bar(END + k * BAR, k, harm=True)
place(drums, crash(), END, 0.2)
LAST = END + 2 * BAR
hits.append((LAST, 33))
place(music, cowbell(81, dur=1.2, amp=0.16), LAST, 0)
place(drums, crash(0.06), LAST, -0.2)

# Distorted 808: pitch drop into the note, sustains to the next hit.
hits.sort()
bass808 = np.zeros(N)
for i, (h, m) in enumerate(hits):
    nxt = hits[i + 1][0] if i + 1 < len(hits) else h + 0.9
    dur = min(nxt - h, 0.9)
    n = int(dur * SR)
    t = t_arr(n)
    f = midi(m) * (1 + 1.2 * np.exp(-t * 40))
    x = np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-t * 2.2) * np.clip((dur - t) / 0.01, 0, 1)
    i0 = int(round(h * SR))
    bass808[i0:i0 + n] += x[: max(0, min(n, N - i0))]
    place(drums, kick(), h)
bass808 = fft_filter(np.tanh(3.0 * bass808), lo=35, hi=2500) * 0.075
drums += np.stack([bass808, bass808])

t = t_arr(N)
music = np.stack([reverb(music[0]), reverb(music[1])]) + drums
music = np.tanh(music * 1.5) / 1.5
music *= np.minimum(t / 0.01, 1) * np.clip((DUR - t) / 1.0, 0, 1)

sfx = np.zeros((2, N))
place(sfx, glass_sweep(0.7, 0.05, up=True), FIRST - 0.42, -0.3)
place(sfx, glass_sweep(0.7, 0.05, up=False), END - 0.42, 0.3)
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


write(os.path.join(ROOT, "assets/music/score.wav"), music, -1.5)
write(os.path.join(ROOT, "assets/sfx/sfx.wav"), sfx, -12.0)
