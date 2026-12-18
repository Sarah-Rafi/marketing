"""Audio for TECTSOFT "Five stages of AI": voice mix, original score and soft SFX, synthesised from scratch (seeded).

Reads the VO line starts and scene cuts from index.html (`const VO = …` / `const T = …`), so the picture is the one source of timing.
Writes assets/voice/narration.wav, assets/music/score.wav and assets/sfx/sfx.wav.
Run:  ~/.venvs/kokoro/bin/python scripts/score.py
Score: 96 bpm, D minor building one layer per stage (i-VI-III-VII), an awe/drone chapter for stage five,
a ticking hush under the question, then a lift to D major for TECTSOFT and the end card.
Instrument and SFX helpers adapted from tectsoft-app-idea/scripts/score.py (glass sweep per the transition preference).
"""

import json
import os
import re
import wave

import numpy as np

SR = 48000
DUR = 96.0
N = int(SR * DUR)
rng = np.random.default_rng(20261207)
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BEAT = 60 / 96
BAR = 4 * BEAT

_html = open(os.path.join(ROOT, "index.html")).read()
VO = json.loads(re.search(r"const VO = (\{.*?\});", _html).group(1))
T = json.loads(re.search(r"const T = (\{.*?\});", _html).group(1))
assert f"const DUR = {int(DUR)};" in _html, "duration drifted from index.html"


def t_arr(n):
    return np.arange(n) / SR


def midi(n):
    return 440.0 * 2 ** ((n - 69) / 12)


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
    ir /= np.sqrt(np.sum(ir**2))
    L = len(x) + n
    y = np.fft.irfft(np.fft.rfft(x, L) * np.fft.rfft(ir, L), L)[: len(x)]
    return (1 - wet) * x + wet * y


def read_wav(path):
    with wave.open(path) as w:
        assert w.getsampwidth() == 2, path
        ch, sr, raw = w.getnchannels(), w.getframerate(), w.readframes(w.getnframes())
    x = np.frombuffer(raw, "<i2").astype(np.float64) / 32768
    x = x.reshape(-1, ch).mean(axis=1)
    if sr != SR:  # linear resample is plenty for speech
        x = np.interp(np.arange(int(len(x) * SR / sr)) * sr / SR, np.arange(len(x)), x)
    return x


# ---------- instruments ----------
def pad(freqs, dur, amp=0.05, a=0.8, r=1.2, hi=2200):
    n = int(dur * SR)
    t = t_arr(n)
    out = np.zeros(n)
    for f in freqs:
        for det in (-0.003, 0.0, 0.0035):
            p = 2 * np.pi * f * (1 + det) * t + rng.uniform(0, 2 * np.pi)
            out += np.sin(p) + 0.3 * np.sin(2 * p) + 0.12 * np.sin(3 * p)
    out = fft_filter(out, hi=hi, slope=4)
    env = np.minimum(t / a, 1) * np.clip((dur - t) / r, 0, 1)
    return amp * out / (3 * len(freqs)) * env


def pluck(f, dur=0.6, amp=0.04, bright=1.0):
    n = int(dur * SR)
    t = t_arr(n)
    x = sum(np.sin(2 * np.pi * f * k * t) * np.exp(-t * (5 + 4 * k / bright)) / k**1.5 for k in range(1, 6))
    return amp * x * np.minimum(t / 0.003, 1)


def kick(amp=0.5):
    n = int(0.42 * SR)
    t = t_arr(n)
    f = 44 + 100 * np.exp(-t * 30)
    return amp * np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-t * 7.5)


def snap(amp=0.08):
    n = int(0.2 * SR)
    t = t_arr(n)
    return amp * fft_filter(rng.standard_normal(n), lo=1100, hi=6000) * np.exp(-t * 34)


def shaker(amp=0.02):
    n = int(0.07 * SR)
    t = t_arr(n)
    return amp * fft_filter(rng.standard_normal(n), lo=5000, hi=12000) * np.sin(np.pi * t / t[-1]) ** 2


def tick(amp=0.05):
    n = int(0.05 * SR)
    t = t_arr(n)
    return amp * (np.sin(2 * np.pi * 2400 * t) * np.exp(-t * 120) + 0.4 * fft_filter(rng.standard_normal(n), lo=3000) * np.exp(-t * 200))


def sub(f, dur, amp=0.12):
    n = int(dur * SR)
    t = t_arr(n)
    x = np.sin(2 * np.pi * f * t) + 0.25 * np.sin(4 * np.pi * f * t)
    return amp * x * np.minimum(t / 0.015, 1) * np.clip((dur - t) / 0.08, 0, 1)


def drone(f, dur, amp=0.08):
    n = int(dur * SR)
    t = t_arr(n)
    x = sum(np.sin(2 * np.pi * f * k * (1 + 0.002 * np.sin(2 * np.pi * 0.13 * k * t)) * t) / k for k in (1, 2, 3, 4))
    x = fft_filter(x, hi=900, slope=4)
    return amp * x * np.minimum(t / 1.5, 1) * np.clip((dur - t) / 1.0, 0, 1)


def shimmer(freqs, dur, amp=0.02):
    n = int(dur * SR)
    t = t_arr(n)
    x = sum(np.sin(2 * np.pi * f * t + 0.6 * np.sin(2 * np.pi * 0.21 * i * t)) for i, f in enumerate(freqs))
    return amp * x / len(freqs) * np.minimum(t / 2.0, 1) * np.clip((dur - t) / 1.5, 0, 1)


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
    sh = 0.06 * (np.sin(ph) + 0.5 * np.sin(1.5 * ph + 1.3))
    return amp * (air / (np.std(air) + 1e-9) * 0.25 + sh) * np.sin(np.pi * t / dur) ** 2


def key_click(amp=0.12):
    n = int(0.06 * SR)
    t = t_arr(n)
    tk = fft_filter(rng.standard_normal(n), lo=1500, hi=7000) * np.exp(-t * 350)
    thock = np.sin(2 * np.pi * rng.uniform(170, 210) * t) * np.exp(-t * 90) * 0.6
    return amp * (tk + thock)


def thud(amp=0.25):
    n = int(0.5 * SR)
    t = t_arr(n)
    f = 70 + 60 * np.exp(-t * 25)
    return amp * np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-t * 9)


def riser(dur, amp=0.03):
    n = int(dur * SR)
    t = t_arr(n)
    p = t / dur
    noise = fft_filter(rng.standard_normal(n), lo=800, hi=9000) * 0.15
    tone = np.sin(2 * np.pi * np.cumsum(300 + 700 * p**1.6) / SR)
    return amp * (tone + noise) * p**2 * np.clip((dur - t) / 0.05, 0, 1)


# ---------- voice ----------
voice = np.zeros((2, N))
for k, at in VO.items():
    place(voice, read_wav(os.path.join(ROOT, f"assets/voice/{k}.wav")), at)

# ---------- music ----------
MINOR = [  # i - VI - III - VII in D minor
    ([50, 57, 62, 65, 69], 38),  # Dm(add9 colour from the arp)
    ([46, 53, 58, 62, 65], 34),  # Bb
    ([53, 57, 60, 65, 69], 41),  # F
    ([48, 55, 60, 64, 67], 36),  # C
]
MAJOR = [  # I - V - vi - IV in D major
    ([50, 57, 62, 66, 69], 38),
    ([45, 52, 57, 61, 64], 33),
    ([47, 54, 59, 62, 66], 35),
    ([43, 50, 55, 59, 62], 31),
]
music = np.zeros((2, N))
drums = np.zeros((2, N))
kicks = []
S2, S3, S4, S5, Q, TIE, END = T["i2"], T["i3"], T["i4"], T["i5"], T["q"], T["tie"], T["end"]
HUSH = TIE - 0.45  # stillness before the answer

def groove(at, notes, root, b, tb, arp_div, kick_extra):
    """One beat of the stage groove: arpeggio, kick, shaker, sub, snap."""
    seq = [notes[0] + 12, notes[2], notes[3], notes[4]]
    if tb >= T["s1"]:
        for e in range(arp_div):
            m = seq[(b * arp_div + e) % 4] + (12 if tb >= S4 and e % 2 else 0)
            place(music, pluck(midi(m), 0.45, 0.022 if arp_div == 4 else 0.028, 1.4 if tb >= S4 else 1.0), tb + e * BEAT / arp_div, -0.4 + 0.8 * (e % 2))
    if tb >= S2:
        if b in (0, 2) or (kick_extra and b == 3):
            place(drums, kick(0.42), tb)
            kicks.append(tb)
        for s in range(2):
            place(drums, shaker(0.014 if s else 0.022), tb + s * BEAT / 2, 0.35)
        place(music, sub(midi(root), BEAT * 0.9, 0.1), tb)
    if tb >= S3 and b in (1, 3):
        place(drums, snap(0.06), tb, 0.1)


# Minor world: one grid from 0 to stage five (stage five + the question have their own texture below).
bar = 0
while bar * BAR < S5:
    at = bar * BAR
    notes, root = MINOR[bar % 4]
    place(music, pad([midi(m) for m in notes], min(BAR, S5 - at) + 1.0, amp=0.05 if at < T["s1"] else 0.065), at)
    for b in range(4):
        tb = at + b * BEAT
        if tb < S5 - 0.05:
            groove(at, notes, root, b, tb, 4 if tb >= S3 else 2, tb >= S4)
    bar += 1
# Major world: the grid restarts on the tie-in cut so the lift lands with the picture.
bar = 0
while TIE + bar * BAR < END:
    at = TIE + bar * BAR
    notes, root = MAJOR[bar % 4]
    place(music, pad([midi(m) for m in notes], min(BAR, END - at) + 1.0, amp=0.07, a=0.1), at)
    for b in range(4):
        tb = at + b * BEAT
        if tb < END - 0.05:
            groove(at, notes, root, b, tb, 4, True)
    bar += 1

# Hook: three open notes over the first pad, a question.
for t0, m in ((0.4, 74), (2.0, 77), (3.4, 76)):
    place(music, pluck(midi(m), 2.0, 0.035, 0.6), t0, 0.25)
place(music, riser(1.5, 0.025), T["s1"] - 1.5)

# Stage five: deep drone + high shimmer, a slow heartbeat; awe instead of groove.
place(music, drone(midi(26), Q - S5 + 1.2, 0.11), S5)
place(music, shimmer([midi(m) for m in (74, 77, 81, 86)], Q - S5, 0.035), S5 + 0.3)
hb = S5 + 1.6
while hb < Q - 0.5:
    place(drums, kick(0.3), hb)
    place(drums, kick(0.18), hb + 0.28)
    hb += 2 * BEAT * 2
# The question: drone holds, a clock ticks on every beat and climbs; silence just before the answer.
place(music, drone(midi(26), HUSH - Q + 0.3, 0.1), Q)
place(music, pad([midi(m) for m in (50, 53, 57, 60)], HUSH - Q, amp=0.05, a=2.0, r=0.3), Q)
tb = Q + 0.2
while tb < HUSH - 0.1:
    place(drums, tick(0.04 + 0.03 * (tb - Q) / (HUSH - Q)), tb, 0.2)
    tb += BEAT
place(music, riser(1.6, 0.03), HUSH - 1.6)

# End card: resolve on Dmaj9 and ring out.
DMAJ9 = [50, 57, 62, 64, 66, 69]
place(music, pad([midi(m) for m in DMAJ9], DUR - END, amp=0.08, a=0.2, r=3.5), END)
for k, m in enumerate((74, 78, 81, 86)):
    place(music, pluck(midi(m), 1.8, 0.03), END + 0.3 + k * 0.15, -0.3 + 0.2 * k)
place(music, sub(midi(38), 2.5, 0.12), END)
place(drums, kick(0.4), END)

# Sidechain: the bed dips under each kick; everything ducks under the voice.
t = t_arr(N)
duck = np.ones(N)
for k in kicks:
    m = (t >= k) & (t < k + 0.4)
    duck[m] = np.minimum(duck[m], 1 - 0.25 * np.exp(-(t[m] - k) / 0.11))
env = np.convolve(np.abs(voice[0]), np.ones(int(0.12 * SR)) / int(0.12 * SR), mode="same")
vduck = 1 - 0.45 * np.clip(env / (np.percentile(env[env > 1e-4], 60) + 1e-9), 0, 1)
vduck = np.convolve(vduck, np.ones(int(0.2 * SR)) / int(0.2 * SR), mode="same")
music = (np.stack([reverb(music[0], 2.6, 0.32), reverb(music[1], 2.6, 0.32)]) * duck + drums) * vduck
music *= np.minimum(t / 0.05, 1) * np.clip((DUR - t) / 3.0, 0, 1)

# ---------- sfx: glass sweeps on chapter changes, nothing on UI pop-ups ----------
sfx = np.zeros((2, N))
for i, c in enumerate([T["s1"], S2, S3, S4, S5, Q, TIE, END]):
    place(sfx, glass_sweep(0.7, 0.07, up=i % 2 == 0), c - 0.42, 0.3 if i % 2 else -0.3)
for c in (S2, S3, S4, S5):  # the marker lands on its new step
    place(sfx, pluck(midi(81), 0.8, 0.03), c + (0.95 if c == S2 else 0.55 if c != S3 else 0.8), 0.1)
place(sfx, thud(0.22), 83.2)  # breakthrough drops on the balance
place(sfx, thud(0.22), 84.7)  # danger drops on the other side
GAPS = [0.09, 0.07, 0.1, 0.08, 0.11, 0.07, 0.09, 0.13, 0.08, 0.07, 0.1, 0.08]
assert "const GAPS = " + json.dumps(GAPS) + ";" in _html, "URL typing gaps drifted from index.html"
k = END + 1.5  # keyboard on the end-card URL (TYPE_AT)
for g in GAPS:
    place(sfx, key_click(rng.uniform(0.09, 0.12)), k, rng.uniform(-0.15, 0.15))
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


write(os.path.join(ROOT, "assets/voice/narration.wav"), voice, -1.0)
write(os.path.join(ROOT, "assets/music/score.wav"), music, -3.0)
write(os.path.join(ROOT, "assets/sfx/sfx.wav"), sfx, -6.0)
