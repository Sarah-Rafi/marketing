"""Music + SFX for TECTSOFT "Five stages of AI" (replica cut), synthesised from scratch (seeded, no samples).

A cinematic ambient bed like the reference's (sustained pads, no drums): D minor, a low drone that thickens from the
"agentic" beat, a soft ticking pulse through the stages, a wider shimmer for stage five, a rise under the closing
question, a deep impact on the explosion, then a resolve to D major under the TECTSOFT end card.
SFX: soft glass sweeps on the five stage-tile cuts (no whooshes), keyboard on the end-card URL.
Writes assets/music/score.wav and assets/sfx/sfx.wav.  Run:  ~/.venvs/kokoro/bin/python scripts/score.py
Helpers adapted from versions/v1-score.py.
"""

import json
import os
import re
import wave

import numpy as np

SR = 48000
DUR = 91.0
N = int(SR * DUR)
rng = np.random.default_rng(20261207)
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
_html = open(os.path.join(ROOT, "index.html")).read()
T = json.loads(re.search(r"const T = (\{.*?\});", _html).group(1))
assert f"const DUR = {int(DUR)};" in _html, "duration drifted from index.html"
VOICE = os.path.join(ROOT, "assets/voice/narration.wav")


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




def riser(dur, amp=0.03):
    n = int(dur * SR)
    t = t_arr(n)
    p = t / dur
    noise = fft_filter(rng.standard_normal(n), lo=800, hi=9000) * 0.15
    tone = np.sin(2 * np.pi * np.cumsum(300 + 700 * p**1.6) / SR)
    return amp * (tone + noise) * p**2 * np.clip((dur - t) / 0.05, 0, 1)



def read_mono(path):
    with wave.open(path) as w:
        x = np.frombuffer(w.readframes(w.getnframes()), "<i2").astype(np.float64) / 32768
        assert w.getframerate() == SR
        return x.reshape(-1, w.getnchannels()).mean(axis=1)


def boom(amp=0.6):
    n = int(3.0 * SR)
    t = t_arr(n)
    f = 32 + 60 * np.exp(-t * 6)
    body = np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-t * 1.6)
    crack = fft_filter(rng.standard_normal(n), hi=1800) * np.exp(-t * 3.5) * 0.5
    return amp * (body + crack) * np.minimum(t / 0.004, 1)


# ---------- music ----------
CHORDS = [  # i - VI - III - VII in D minor, slow (one chord per 4 s)
    [50, 57, 62, 64, 65],  # Dm(add9)
    [46, 53, 58, 62, 69],  # Bbmaj7
    [53, 57, 60, 64, 65],  # F(add9)
    [48, 55, 60, 62, 67],  # C(add9)
]
ROOTS = [38, 34, 41, 36]
CH = 4.0
music = np.zeros((2, N))
END = T["end"]
for k in range(int(END // CH) + 1):
    at = k * CH
    if at >= END:
        break
    notes = CHORDS[k % 4]
    amp = 0.05 if at < T["agentic"] else 0.065 if at < T["stage5"] else 0.075
    place(music, pad([midi(m) for m in notes], min(CH, END - at) + 1.6, amp=amp, a=1.2, r=1.6, hi=2600), at)
    if at >= T["agentic"] - 1e-6:  # the low end thickens from the agentic beat, like the reference
        place(music, drone(midi(ROOTS[k % 4]), min(CH, END - at) + 1.2, 0.09), at)
# soft ticking pulse through the stages (quarter notes at 117 bpm, a muted pluck on the chord tone)
BEAT = 60 / 117
tb = T["stage2"]
while tb < T["question"] - 0.1:
    k = int(tb // CH) % 4
    place(music, pluck(midi(CHORDS[k][2] + 12), 0.35, 0.016, 0.8), tb, 0.3 * np.sin(tb))
    tb += BEAT
# stage five: a wide high shimmer
place(music, shimmer([midi(m) for m in (74, 77, 81, 86)], T["question"] - T["stage5"], 0.03), T["stage5"])
# the question: rising tension into the explosion
place(music, riser(T["boom"] - T["question"], 0.035), T["question"])
# end card: resolve on D major and ring out
DMAJ = [50, 57, 62, 66, 69, 74]
place(music, pad([midi(m) for m in DMAJ], DUR - END, amp=0.09, a=0.25, r=3.0), END)
for k, m in enumerate((74, 78, 81, 86)):
    place(music, pluck(midi(m), 1.8, 0.03), END + 0.25 + k * 0.15, -0.3 + 0.2 * k)
place(music, sub(midi(38), 2.5, 0.1), END)

# Duck the bed under the voice.
t = t_arr(N)
v = read_mono(VOICE)[:N]
v = np.pad(v, (0, N - len(v)))
env = np.convolve(np.abs(v), np.ones(int(0.12 * SR)) / int(0.12 * SR), mode="same")
vduck = 1 - 0.4 * np.clip(env / (np.percentile(env[env > 1e-4], 60) + 1e-9), 0, 1)
vduck = np.convolve(vduck, np.ones(int(0.25 * SR)) / int(0.25 * SR), mode="same")
music = np.stack([reverb(music[0], 3.0, 0.35), reverb(music[1], 3.0, 0.35)]) * vduck
music *= np.minimum(t / 0.3, 1) * np.clip((DUR - t) / 2.5, 0, 1)

# ---------- sfx ----------
sfx = np.zeros((2, N))
for i, c in enumerate(T["tiles"]):  # each stage-tile cut
    place(sfx, glass_sweep(0.7, 0.07, up=i % 2 == 0), c - 0.42, 0.3 if i % 2 else -0.3)
place(sfx, boom(0.6), T["boom"])  # the explosion
place(sfx, glass_sweep(0.8, 0.06), END - 0.45)  # into the end card
GAPS = [0.09, 0.07, 0.1, 0.08, 0.11, 0.07, 0.09, 0.13, 0.08, 0.07, 0.1, 0.08]
assert "const GAPS = " + json.dumps(GAPS) + ";" in _html, "URL typing gaps drifted from index.html"
k = END + T["typeAfter"]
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


write(os.path.join(ROOT, "assets/music/score.wav"), music, -3.0)
write(os.path.join(ROOT, "assets/sfx/sfx.wav"), sfx, -4.0)
