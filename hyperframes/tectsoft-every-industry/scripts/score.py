"""Original party score + sound effects for TECTSOFT "Every industry" (v3), synthesised from scratch (seeded, no samples).

v4 (2026-12-03): the user asked for music in the style of a reference reel (dark phonk-style beat, ~152 bpm,
A harmonic minor, cowbell lead, syncopated distorted 808, sparse hats). Original composition at 160 bpm so one
industry scene = one bar: Am - F - Dm - E, cowbell riff, 2-bar syncopated 808 pattern, drop on the first
industry (2.25 s), one-bar break and second drop mid-way (scene 7). v3 four-on-the-floor version: versions/v3-party-score.py.
SFX are only two soft glass sweeps (intro -> first site, last site -> end card).
Writes assets/music/score.wav and assets/sfx/sfx.wav.
Run:  ~/.venvs/kokoro/bin/python scripts/score.py
"""

import os
import wave

import numpy as np

SR = 48000
DUR = 22.5
N = int(SR * DUR)
rng = np.random.default_rng(20261203)
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BEAT = 0.375  # 160 bpm: one industry scene = one bar

# Cues: must match FIRST, STEP, END in index.html.
FIRST, STEP, END, SITES = 2.25, 1.5, 17.25, 10
_html = open(os.path.join(ROOT, "index.html")).read()
for cue in ("FIRST = 2.25", "STEP = 1.5", "END = 17.25", 'data-duration="22.5"'):
    assert cue in _html, f"cue drifted from index.html: {cue}"
assert FIRST + SITES * STEP == END and abs(STEP - 4 * BEAT) < 1e-9
BREAK = FIRST + 5 * STEP  # scene 6 is a break (no kick, snare roll); scene 7 drops again
DROP2 = BREAK + STEP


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


def riser(dur, amp=0.025):
    n = int(dur * SR)
    t = t_arr(n)
    p = t / dur
    tone = np.sin(2 * np.pi * np.cumsum(500 + 900 * p ** 1.5) / SR)
    return amp * tone * p ** 2 * np.clip((dur - t) / 0.05, 0, 1)


# ---------- party instruments ----------
def saw(f, t, ph=0.0):
    return 2 * ((f * t + ph) % 1.0) - 1


def supersaw(notes, dur, hi=5000, amp=0.05):
    n = int(dur * SR)
    t = t_arr(n)
    out = np.zeros(n)
    for m in notes:
        for d in (-0.012, -0.007, -0.003, 0.0, 0.003, 0.007, 0.012):
            out += saw(midi(m) * (1 + d), t, rng.uniform())
    out = fft_filter(out, lo=180, hi=hi, slope=4)
    return amp * out / (7 * len(notes)) * 3


def gate(n, hits, length=0.16):
    """Stab envelope: hits are offsets in seconds inside the bar."""
    t = t_arr(n)
    g = np.zeros(n)
    for h in hits:
        m = t >= h
        g[m] = np.maximum(g[m], np.exp(-(t[m] - h) / length) * (t[m] - h < length * 3))
    return g


def kick2(amp=0.7):
    n = int(0.35 * SR)
    t = t_arr(n)
    f = 48 + 170 * np.exp(-t * 35)
    body = np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-t * 7)
    click = fft_filter(rng.standard_normal(n), lo=2000) * np.exp(-t * 500) * 0.25
    return amp * np.tanh(1.6 * (body + click))


def clap(amp=0.16):
    n = int(0.3 * SR)
    t = t_arr(n)
    env = sum(np.exp(-np.maximum(t - o, 0) * 120) * (t >= o) for o in (0, 0.011, 0.022)) + 0.5 * np.exp(-np.maximum(t - 0.03, 0) * 18) * (t >= 0.03)
    return amp * fft_filter(rng.standard_normal(n), lo=900, hi=6000) * env


def hat(amp=0.05, open_=False):
    n = int((0.25 if open_ else 0.05) * SR)
    t = t_arr(n)
    return amp * fft_filter(rng.standard_normal(n), lo=7000, slope=8) * np.exp(-t * (14 if open_ else 70))


def crash(amp=0.08):
    n = int(2.0 * SR)
    t = t_arr(n)
    return amp * fft_filter(rng.standard_normal(n), lo=4000, slope=4) * np.exp(-t * 2.2)


def bass(m, dur, amp=0.16):
    n = int(dur * SR)
    t = t_arr(n)
    f = midi(m)
    x = f# ---------- music: dark phonk-style beat ----------
def cowbell(m, dur=0.22, amp=0.05):
    """Two detuned square tones through a band-pass: the classic drum-machine cowbell, pitched to a note."""
    n = int(dur * SR)
    t = t_arr(n)
    f = midi(m)
    x = np.sign(np.sin(2 * np.pi * f * t)) + np.sign(np.sin(2 * np.pi * f * 1.48 * t))
    x = fft_filter(x, lo=f * 0.9, hi=f * 4, slope=6)
    env = np.minimum(t / 0.002, 1) * (0.7 * np.exp(-t * 28) + 0.3 * np.exp(-t * 9))
    return amp * x * env


def snare(amp=0.14):
    n = int(0.25 * SR)
    t = t_arr(n)
    body = np.sin(2 * np.pi * 190 * t) * np.exp(-t * 30)
    noise = fft_filter(rng.standard_normal(n), lo=1500, hi=9000) * np.exp(-t * 22)
    return amp * np.tanh(2 * (0.6 * body + noise))


S16 = BEAT / 4
CH = [  # (pad voicing, 808 note, cowbell riff as (16th, midi))
    ([57, 60, 64], 33, [(0, 81), (3, 81), (6, 84), (8, 81), (10, 76), (12, 80), (14, 81)]),  # Am
    ([53, 57, 60], 29, [(0, 77), (3, 77), (6, 81), (8, 77), (10, 72), (12, 76), (14, 77)]),  # F
    ([50, 53, 57], 38, [(0, 74), (3, 74), (6, 77), (8, 74), (10, 81), (12, 77), (14, 74)]),  # Dm
    ([52, 56, 59], 28, [(0, 76), (3, 80), (6, 83), (8, 80), (10, 76), (12, 80), (14, 83)]),  # E (harmonic minor G#)
]
KICKS = [[0, 3, 6, 10], [0, 3, 6, 8, 11, 14]]  # 2-bar syncopated 808/kick pattern, in 16ths
BAR = 4 * BEAT
FINAL_AT = END + 2 * BAR
GROOVE_END = FINAL_AT + BAR

music = np.zeros((2, N))
drums = np.zeros((2, N))
hits = []  # (time, 808 note): the 808 is monophonic, each note runs until the next


def beat_bar(t0, k, notes, root, riff, full=True, harm=False):
    if full:
        for p in KICKS[k % 2]:
            hits.append((t0 + p * S16, root))
        for p in (4, 12):
            place(drums, snare(), t0 + p * S16, 0.05)
        for p in range(0, 16, 2):
            place(drums, hat(0.045 if p % 4 else 0.06), t0 + p * S16, -0.25)
        if k % 2:  # hat roll into the next bar
            for p in (13, 13.5, 14, 14.5, 15, 15.5):
                place(drums, hat(0.035), t0 + p * S16, 0.25)
        place(drums, hat(0.05, open_=True), t0 + 6 * S16, 0.3)
    for p, m in riff:
        place(music, cowbell(m, amp=0.16), t0 + p * S16, -0.1)
        if harm:
            place(music, cowbell(m + 12, amp=0.06), t0 + p * S16, 0.35)
    if full:
        place(music, supersaw(notes, BAR, hi=3200, amp=0.07) * gate(int(BAR * SR), [0.0], 0.9), t0, 0.15)


bar_starts = np.arange(FIRST - 2 * BAR, FINAL_AT - 1e-6, BAR)
for t0 in bar_starts:
    k = int(round((t0 - FIRST) / BAR))
    notes, root, riff = CH[k % 4]
    if t0 < FIRST - 1e-6:  # intro: the riff alone, muffled, half of it cut off by the start of the film
        st = max(t0, 0.0)
        part = [(p, m) for p, m in riff if t0 + p * S16 >= st]
        for p, m in part:
            place(music, fft_filter(cowbell(m, amp=0.14), hi=1400), t0 + p * S16, -0.1)
        continue
    brk = abs(t0 - BREAK) < 1e-6
    beat_bar(t0, k, notes, root, riff, full=not brk, harm=t0 >= DROP2 - 1e-6)

# Build-ups into each drop: snare roll + tonal riser.
for start, end in ((0.75, FIRST), (BREAK, DROP2)):
    tt, i = start, 0
    while tt < end - 1e-6:
        p = (tt - start) / (end - start)
        place(drums, snare(0.04 + 0.1 * p), tt, 0.1 * (-1) ** i)
        tt += BEAT / 2 if p < 0.5 else BEAT / 4
        i += 1
    place(music, riser(end - start, 0.03), start)
for d in (FIRST, DROP2, END):
    place(drums, crash(0.07), d, 0.2)

# End card: one more bar of beat on Am, then a last 808 + cowbell ring.
groove_t = FINAL_AT
beat_bar(groove_t, 0, CH[0][0], CH[0][1], CH[0][2], harm=True)
hits.append((GROOVE_END, 33))
place(music, cowbell(81, dur=1.2, amp=0.16), GROOVE_END, 0)
place(drums, crash(0.06), GROOVE_END, -0.2)

# Distorted 808: pitch drops into the note, sustains until the next hit, then driven for grit.
hits.sort()
bass808 = np.zeros(N)
for i, (h, m) in enumerate(hits):
    nxt = hits[i + 1][0] if i + 1 < len(hits) else h + 0.9
    dur = min(nxt - h, 0.9)
    n = int(dur * SR)
    t = t_arr(n)
    f = midi(m) * (1 + 1.2 * np.exp(-t * 40))
    x = np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-t * 2.2) * np.clip((dur - t) / 0.01, 0, 1)
    i0 = int(h * SR)
    bass808[i0:i0 + n] += x[: max(0, min(n, N - i0))]
    place(drums, kick2(0.22), h)  # punch on top
bass808 = fft_filter(np.tanh(3.0 * bass808), lo=35, hi=2500) * 0.075
drums += np.stack([bass808, bass808])

t = t_arr(N)
music = np.stack([reverb(music[0], 1.2, 0.2), reverb(music[1], 1.2, 0.2)]) + drums
music = np.tanh(music * 1.5) / 1.5
music *= np.minimum(t / 0.02, 1) * np.clip((DUR - t) / 1.2, 0, 1)

# ---------- sfx: only two soft glass sweeps (no pops, chimes, taps or clicks) ----------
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
