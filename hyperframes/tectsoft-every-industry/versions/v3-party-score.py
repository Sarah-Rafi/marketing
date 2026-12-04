"""Original party score + sound effects for TECTSOFT "Every industry" (v3), synthesised from scratch (seeded, no samples).

v3 (2026-12-03, user asked for fast party music and no pop/click sounds on the UI pop-ups):
160 bpm four-on-the-floor in A minor, Am - F - C - G, one chord per industry scene (1 bar = 1.5 s),
build-up into a drop on the first industry (2.25 s), a one-bar break and second drop mid-way (scene 7).
SFX are only two soft glass sweeps (intro -> first site, last site -> end card).
Writes assets/music/score.wav and assets/sfx/sfx.wav.
Run:  ~/.venvs/kokoro/bin/python scripts/score.py
"""

import os
import wave

import numpy as np

SR = 48000
DUR = 27.0
N = int(SR * DUR)
rng = np.random.default_rng(20261203)
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BEAT = 0.375  # 160 bpm: one industry scene = one bar

# Cues: must match FIRST, STEP, END in index.html.
FIRST, STEP, END, SITES = 2.25, 1.5, 21.75, 13
_html = open(os.path.join(ROOT, "index.html")).read()
for cue in ("FIRST = 2.25", "STEP = 1.5", "END = 21.75", 'data-duration="27"'):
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
    x = fft_filter(saw(f, t) + 0.6 * np.sin(2 * np.pi * f * t), hi=900, slope=4)
    return amp * x * np.minimum(t / 0.004, 1) * np.clip((dur - t) / 0.02, 0, 1)



# ---------- music ----------
CH = [  # (supersaw voicing, bass note)
    ([57, 60, 64, 69], 45),  # Am
    ([57, 60, 65, 69], 41),  # F
    ([55, 60, 64, 67], 48),  # C
    ([55, 59, 62, 67], 43),  # G
]
BAR = 4 * BEAT
FINAL_AT = END + 2 * BAR  # end card: F, G, then Am holds
GROOVE_END = FINAL_AT + BAR
STAB = [0.0, 1.5 * BEAT, 3 * BEAT]  # 3-3-2 stabs in each bar

music = np.zeros((2, N))
drums = np.zeros((2, N))
kicks = []


def groove_bar(t0, root, drums_on=True, arp=None):
    for b in range(4):
        tb = t0 + b * BEAT
        if drums_on:
            place(drums, kick2(0.75), tb)
            kicks.append(tb)
            place(drums, hat(0.07, open_=True), tb + BEAT / 2, 0.3)
            place(drums, hat(0.03), tb, -0.3)
            if b % 2:
                place(drums, clap(), tb, 0.05)
        place(music, bass(root, BEAT * 0.4), tb + BEAT / 2)  # offbeat rolling bass
    if arp:
        for e in range(8):
            place(music, pluck(midi(arp[e % 4]), 0.22, 0.035), t0 + e * BEAT / 2, -0.4 + 0.8 * (e % 2))


# Bars are anchored on FIRST, so the intro is the 1.5 bars before it.
bar_starts = np.arange(FIRST - 2 * BAR, FINAL_AT - 1e-6, BAR)
for k, t0 in enumerate(bar_starts):
    idx = int(round((t0 - FIRST) / BAR))
    notes, root = CH[idx % 4]
    intro = t0 < FIRST - 1e-6
    n = int(BAR * SR)
    saws = supersaw(notes, BAR, hi=1200 if intro else 5200, amp=0.05 if intro else 0.07)
    st = max(t0, 0.0)
    off = int((st - t0) * SR)
    place(music, (saws * gate(n, STAB, 0.12 if not intro else 0.3))[off:], st, -0.15)
    place(music, (saws * 0.3 * gate(n, [0.0], 0.8))[off:], st, 0.15)  # bed under the stabs
    if intro:
        continue
    brk = abs(t0 - BREAK) < 1e-6
    lead = [notes[3] + 12, notes[1] + 12, notes[2] + 12, notes[3] + 12] if t0 >= DROP2 - 1e-6 else None
    groove_bar(t0, root, drums_on=not brk, arp=lead)

# Build-ups: snare roll + tonal riser into each drop.
for start, end in ((0.0, FIRST), (BREAK, DROP2)):
    tt, k = start, 0
    while tt < end - 1e-6:
        p = (tt - start) / (end - start)
        place(drums, clap(0.04 + 0.11 * p), tt, 0.1 * (-1) ** k)
        tt += BEAT if p < 0.5 else BEAT / 2
        k += 1
    place(music, riser(end - start, 0.03), start)
for d in (FIRST, DROP2, END):
    place(drums, crash(), d, 0.2)
    place(music, sub(midi(33), 0.5, 0.18), d)  # drop boom

# End card: final Am rings out while the groove plays one more bar.
FINAL = [57, 60, 64, 69, 72]
ring = DUR - FINAL_AT
place(music, supersaw(FINAL, ring, hi=4000, amp=0.06) * np.exp(-t_arr(int(ring * SR)) * 0.6), FINAL_AT)
groove_bar(FINAL_AT, 45)
place(drums, crash(0.06), GROOVE_END, -0.2)
place(drums, kick2(0.75), GROOVE_END)

# Sidechain pump: everything but the drums ducks under each kick.
t = t_arr(N)
duck = np.ones(N)
for k in kicks:
    m = (t >= k) & (t < k + 0.3)
    duck[m] = np.minimum(duck[m], 1 - 0.6 * np.exp(-(t[m] - k) / 0.08))
music = np.stack([reverb(music[0], 1.4, 0.18), reverb(music[1], 1.4, 0.18)]) * duck + drums
music = np.tanh(music * 1.4) / 1.4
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
