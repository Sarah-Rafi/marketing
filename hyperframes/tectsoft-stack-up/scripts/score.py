"""Original score + sound effects for TECTSOFT "Stack up", synthesised from scratch (seeded, no samples).

80 bpm soft e-piano in F: Fmaj7 - Am7 - Dm9 - Bbmaj7 - C6 - Bb/C, resolving on Fmaj9 at the card.
Writes assets/music/score.wav and assets/sfx/sfx.wav.  Run: ~/.venvs/kokoro/bin/python scripts/score.py
Helpers adapted from tectsoft-app-idea/scripts/score.py.
"""

import os

import wave

import numpy as np

SR = 48000
DUR = 13.5
N = int(SR * DUR)
rng = np.random.default_rng(20261203)
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BEAT = 0.75  # 80 bpm: one laptop per two beats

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



# Cues: must match the script in index.html.
STEP, TILT, CARD, TAPE = 1.5, 7.8, 8.75, (9.6, 9.75)
_html = open(os.path.join(ROOT, "index.html")).read()
for cue in ("STEP = 1.5", "TILT = 7.8", "CARD = 8.75", "TAPE = [9.6, 9.75]", 'data-duration="13.5"'):
    assert cue in _html, f"cue drifted from index.html: {cue}"
SHUTS = [STEP * k for k in range(1, 5)]
FROM = [1, -1, 1, -1]  # side each laptop slides in from
RES = 9.0  # resolve chord (beat 12)


def clack(amp=0.22):
    """Lid shutting: soft rubber thock + a short click."""
    n = int(0.25 * SR)
    t = t_arr(n)
    thock = np.sin(2 * np.pi * (95 + 60 * np.exp(-t * 40)) * t) * np.exp(-t * 28)
    click = fft_filter(rng.standard_normal(n), lo=1800, hi=6000) * np.exp(-t * 260)
    return amp * (thock + 0.35 * click)


def slide(dur=0.45, amp=0.05):
    """Aluminium sliding on aluminium: soft filtered friction."""
    n = int(dur * SR)
    t = t_arr(n)
    x = fft_filter(rng.standard_normal(n), lo=600, hi=3200)
    return amp * x * np.sin(np.pi * t / dur) ** 1.5 * np.exp(-t * 2)


def thud(amp=0.12):
    n = int(0.2 * SR)
    t = t_arr(n)
    return amp * np.sin(2 * np.pi * (70 + 40 * np.exp(-t * 30)) * t) * np.exp(-t * 22)


def paper(dur=0.5, amp=0.04):
    n = int(dur * SR)
    t = t_arr(n)
    x = fft_filter(rng.standard_normal(n), lo=1500, hi=7000)
    mod = 0.5 + 0.5 * np.abs(np.sin(2 * np.pi * 9 * t + 3 * np.sin(2 * np.pi * 2.3 * t)))
    return amp * x * mod * np.sin(np.pi * t / dur)


def tape(amp=0.05):
    n = int(0.14 * SR)
    t = t_arr(n)
    return amp * fft_filter(rng.standard_normal(n), lo=2500, hi=9000) * np.exp(-t * 30) + thud(0.04)[:n]


# ---------- music ----------
CHORDS = [
    ([53, 57, 60, 64], 41),  # Fmaj7
    ([52, 57, 60, 64], 45),  # Am7
    ([50, 53, 57, 60, 64], 38),  # Dm9
    ([50, 53, 57, 58], 46),  # Bbmaj7
    ([52, 55, 57, 60], 48),  # C6
    ([53, 55, 58, 62], 48),  # Bb/C
]
music = np.zeros((2, N))
drums = np.zeros((2, N))
kicks = []
for i, (notes, root) in enumerate(CHORDS):
    at = i * STEP
    place(music, pad([midi(m) for m in notes], STEP + 0.6, amp=0.065), at)
    for k, m in enumerate(notes):
        place(music, epiano(midi(m), 1.6, 0.04), at + k * 0.012, -0.2 + 0.1 * k)
    place(music, epiano(midi(notes[-1] + 12), 0.9, 0.022), at + BEAT * 1.5, 0.3)  # answering note
    place(music, sub(midi(root - 12 if root > 40 else root), STEP * 0.9, 0.1), at)
    if at > 0:
        place(drums, kick(0.34), at)
        kicks.append(at)
    place(drums, snap(0.05), at + BEAT, 0.1)
    for s in range(4):
        place(drums, shaker(0.014 if s % 2 else 0.022), at + s * BEAT / 2, 0.35)

FMAJ9 = [41, 53, 57, 60, 64, 67]
place(music, pad([midi(m) for m in FMAJ9[1:]], DUR - RES, amp=0.085, a=0.2, r=3.0), RES)
for k, m in enumerate(FMAJ9[1:]):
    place(music, epiano(midi(m), 4.0, 0.042), RES + k * 0.03, -0.2 + 0.1 * k)
for k, m in enumerate((72, 76, 79, 84)):
    place(music, pluck(midi(m), 1.6, 0.026), RES + 0.4 + k * 0.16, -0.3 + 0.2 * k)
place(music, sub(midi(29), 2.6, 0.11), RES)
place(drums, kick(0.3), RES)
kicks.append(RES)

t = t_arr(N)
duck = np.ones(N)
for k in kicks:
    m = (t >= k) & (t < k + 0.4)
    duck[m] = np.minimum(duck[m], 1 - 0.25 * np.exp(-(t[m] - k) / 0.11))
music = np.stack([reverb(music[0], 2.4, 0.3), reverb(music[1], 2.4, 0.3)]) * duck + drums
music *= np.minimum(t / 0.04, 1) * np.clip((DUR - t) / 2.2, 0, 1)

# ---------- sfx, on the visible actions ----------
sfx = np.zeros((2, N))
place(sfx, slide(0.4, 0.025), 0.05)  # lid opens (hinge air)
place(sfx, chime(84, 0.02), 0.32)  # screen wakes
for s, side in zip(SHUTS, FROM):
    place(sfx, clack(), s - 0.01)
    place(sfx, slide(0.45, 0.05), s - 0.1, 0.6 * side)
    place(sfx, thud(0.08), s + 0.36, 0.1 * side)
    place(sfx, chime(84 if s < 4.6 else 88, 0.016), s + 0.15)  # next screen already on
for i in range(3):  # code brackets
    place(sfx, pop(0.03, 1200 + 150 * i), 4.6 + i * 0.07)
place(sfx, pop(0.06, 650), 6.95)  # puzzle piece clicks in
place(sfx, glass_sweep(1.2, 0.07), TILT + 0.05)  # camera tilt
place(sfx, paper(0.6, 0.045), CARD - 0.05, -0.1)
place(sfx, thud(0.05), CARD + 0.6)
for i, x in enumerate(TAPE):
    place(sfx, tape(0.05), x, -0.4 if i == 0 else 0.4)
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
write(os.path.join(ROOT, "assets/sfx/sfx.wav"), sfx, -5.0)
