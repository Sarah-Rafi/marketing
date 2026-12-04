"""Music bed (catalog track) + sound effects for the mental-health pitch ("Care doesn't end when the session does"); the effects are synthesised from scratch.

Deterministic (seeded). Music bed: assets/bgm/e736cc00.mp3 (HeyGen catalog). Writes:
  assets/music/score.wav  (music bed, voice ducking baked in)
  assets/sfx/sfx.wav      (soft glass sweeps, taps, keyboard clicks)

Run:  ~/.venvs/kokoro/bin/python scripts/score.py
"""

import os
import re
import wave

import numpy as np

SR = 48000
DUR = 65.4
N = int(SR * DUR)
rng = np.random.default_rng(20261114)
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)

# Speech windows (absolute seconds) — must match index.html <audio> starts + durations.
VOICE = [(0.3, 5.48), (6.2, 1.49), (8.6, 2.01), (14.7, 1.71), (16.7, 3.43), (21.3, 1.81), (23.4, 2.22), (26.3, 2.41), (31.1, 2.65), (35.3, 2.92), (40.3, 4.35), (45.0, 4.37), (50.3, 5.4), (56.0, 2.75)]
_html = open(os.path.join(ROOT, "index.html")).read()
_placed = [(float(s), float(d)) for s, d in re.findall(r'id="vo-\w+"[^>]*data-start="([\d.]+)" data-duration="([\d.]+)"', _html)]
assert _placed == VOICE, f"VOICE {VOICE} != index.html speech {_placed}"

def midi(n):
    return 440.0 * 2 ** ((n - 69) / 12)


def t_arr(n):
    return np.arange(n) / SR


def env_adsr(n, a, r, curve=2.0):
    e = np.ones(n)
    na, nr = int(a * SR), int(r * SR)
    if na:
        e[:na] = np.linspace(0, 1, na) ** curve
    if nr:
        e[-nr:] *= np.linspace(1, 0, nr) ** curve
    return e


def fft_filter(x, lo=None, hi=None, slope=6.0):
    """Smooth band filter in the frequency domain (whole-buffer)."""
    X = np.fft.rfft(x)
    f = np.fft.rfftfreq(len(x), 1 / SR)
    g = np.ones_like(f)
    if hi:
        g *= 1 / np.sqrt(1 + (f / hi) ** slope)
    if lo:
        g *= 1 / np.sqrt(1 + (lo / np.maximum(f, 1e-3)) ** slope)
    return np.fft.irfft(X * g, len(x))


def strings(freqs, dur, amp=0.1, a=1.0, r=1.0, bright=10, vib=0.004):
    n = int(dur * SR)
    t = t_arr(n)
    out = np.zeros(n)
    for f in freqs:
        for det in (-0.0025, 0.0, 0.0031):
            ph = rng.uniform(0, 2 * np.pi)
            vibr = 1 + vib * np.sin(2 * np.pi * (4.7 + det * 300) * t + ph)
            fv = f * (1 + det) * vibr
            phase = 2 * np.pi * np.cumsum(fv) / SR
            for k in range(1, bright + 1):
                if f * k > 9000:
                    break
                out += np.sin(k * phase + ph * k) / k ** 1.25
    out *= amp / (len(freqs) * 3)
    return out * env_adsr(n, a, r)


def boom(dur=2.4, f0=62, f1=31, amp=0.9):
    n = int(dur * SR)
    t = t_arr(n)
    f = f1 + (f0 - f1) * np.exp(-t * 3.0)
    s = np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-t * 1.6)
    click = fft_filter(rng.standard_normal(n), lo=200, hi=3000) * np.exp(-t * 60) * 0.25
    return amp * (s + click)


def braam(root_midi, dur=3.2, amp=0.55):
    n = int(dur * SR)
    t = t_arr(n)
    out = np.zeros(n)
    for m in (root_midi - 12, root_midi, root_midi + 7, root_midi + 12):
        for det in (-0.004, 0.0, 0.005):
            phase = 2 * np.pi * midi(m) * (1 + det) * t
            saw = sum(np.sin(k * phase) / k for k in range(1, 30) if midi(m) * k < 8000)
            out += saw
    out = np.tanh(out * 0.35)
    out = fft_filter(out, hi=1800, slope=4)
    e = np.minimum(t / 0.04, 1) * np.exp(-t * 0.9)
    return amp * out * e


def tom(dur=0.6, f0=120, f1=68, amp=0.5):
    n = int(dur * SR)
    t = t_arr(n)
    f = f1 + (f0 - f1) * np.exp(-t * 18)
    s = np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-t * 7)
    nz = fft_filter(rng.standard_normal(n), lo=150, hi=1200) * np.exp(-t * 30) * 0.3
    return amp * (s + nz)


def tick(amp=0.08):
    n = int(0.05 * SR)
    t = t_arr(n)
    return amp * fft_filter(rng.standard_normal(n), lo=3000, hi=9000) * np.exp(-t * 120)


def stab(freqs, amp=0.07):
    n = int(0.32 * SR)
    t = t_arr(n)
    out = np.zeros(n)
    for f in freqs:
        phase = 2 * np.pi * f * t
        out += sum(np.sin(k * phase) / k ** 1.1 for k in range(1, 14) if f * k < 9000)
    return amp / len(freqs) * out * np.minimum(t / 0.006, 1) * np.exp(-t * 11)


def noise_riser(dur, amp=0.25, lo0=300, hi1=9000):
    n = int(dur * SR)
    t = t_arr(n)
    x = rng.standard_normal(n)
    # crossfade between a dark and a bright filtered copy as it rises
    dark = fft_filter(x, lo=lo0, hi=1200)
    bright = fft_filter(x, lo=2000, hi=hi1)
    p = (t / dur) ** 2
    gliss = np.sin(2 * np.pi * np.cumsum(220 + 660 * p ** 1.5) / SR) * 0.25
    return amp * ((1 - p) * dark + p * bright + gliss) * p


def whoosh(dur=0.7, amp=0.3):
    n = int(dur * SR)
    t = t_arr(n)
    x = fft_filter(rng.standard_normal(n), lo=250, hi=4500)
    e = np.sin(np.pi * np.clip(t / dur, 0, 1)) ** 2.5
    return amp * x * e


def glass_sweep(dur=0.7, amp=0.09, up=True):
    """Airy glass: high band-passed air whose brightness sweeps across the cut, plus a faint glassy shimmer."""
    n = int(dur * SR)
    t = t_arr(n)
    p = t / dur if up else 1 - t / dur
    x = rng.standard_normal(n)
    bands = [fft_filter(x, lo=lo, hi=hi, slope=8) for lo, hi in ((1800, 3500), (3500, 6500), (6500, 11000))]
    w = [np.clip(1 - abs(p * 2 - k), 0, 1) for k in range(3)]  # crossfade low -> mid -> high band
    air = sum(wk * bk for wk, bk in zip(w, bands))
    f = 2600 + 2200 * p  # shimmer glides with the sweep
    ph = 2 * np.pi * np.cumsum(f) / SR
    shimmer = 0.06 * (np.sin(ph) + 0.5 * np.sin(1.5 * ph + 1.3))
    env = np.sin(np.pi * np.clip(t / dur, 0, 1)) ** 2
    return amp * (air / (np.std(air) + 1e-9) * 0.25 + shimmer) * env


def key_click(amp=0.15):
    """A keyboard key: bright tick plus a short low thock."""
    n = int(0.06 * SR)
    t = t_arr(n)
    tick_ = fft_filter(rng.standard_normal(n), lo=1500, hi=7000) * np.exp(-t * 350)
    thock = np.sin(2 * np.pi * rng.uniform(170, 210) * t) * np.exp(-t * 90) * 0.6
    return amp * (tick_ + thock)


def scratch(dur, amp=0.05):
    """Pen on paper: high-passed noise with stroke-rate amplitude modulation."""
    n = int(dur * SR)
    t = t_arr(n)
    x = fft_filter(rng.standard_normal(n), lo=2500, hi=8000)
    mod = 0.55 + 0.45 * np.sin(2 * np.pi * 7.3 * t + 2 * np.sin(2 * np.pi * 1.9 * t))
    return amp * x * mod * env_adsr(n, 0.05, 0.08, 1)


def slap(amp=0.12):
    n = int(0.12 * SR)
    t = t_arr(n)
    return amp * fft_filter(rng.standard_normal(n), lo=600, hi=5000) * np.exp(-t * 45)


def reverb(x, secs=2.2, wet=0.28):
    n = int(secs * SR)
    t = t_arr(n)
    ir = rng.standard_normal(n) * np.exp(-t * 3.2 / secs * 2)
    ir = fft_filter(ir, hi=5000)
    ir /= np.sqrt(np.sum(ir ** 2))
    L = len(x) + n
    y = np.fft.irfft(np.fft.rfft(x, L) * np.fft.rfft(ir, L), L)[: len(x)]
    return (1 - wet) * x + wet * y


def place(buf, sig, at, pan=0.0):
    i = int(at * SR)
    j = min(i + len(sig), N)
    if j <= i:
        return
    l, r = np.sqrt(0.5 * (1 - pan)), np.sqrt(0.5 * (1 + pan))
    buf[0, i:j] += sig[: j - i] * l
    buf[1, i:j] += sig[: j - i] * r




def pluck(f, dur=2.5, amp=0.08):
    """Soft felt-piano note: harmonics that die away faster the higher they are."""
    n = int(dur * SR)
    t = t_arr(n)
    x = np.zeros(n)
    for k in range(1, 9):
        if f * k > 8000:
            break
        x += np.sin(2 * np.pi * f * k * (1 + 0.0004 * k * k) * t) / k ** 1.6 * np.exp(-t * (1.6 + 1.1 * k))
    return amp * x * np.minimum(t / 0.008, 1)


def tap(amp=0.08):
    n = int(0.06 * SR)
    t = t_arr(n)
    return amp * fft_filter(rng.standard_normal(n), lo=1500, hi=6000) * np.exp(-t * 90)


def buzz(dur=0.5, amp=0.12):
    n = int(dur * SR)
    t = t_arr(n)
    x = np.sin(2 * np.pi * 160 * t) * (0.5 + 0.5 * np.sign(np.sin(2 * np.pi * 9 * t)))
    return amp * fft_filter(x, hi=900) * env_adsr(n, 0.02, 0.08, 1)


# Bed: an upbeat, feel-good pop track from the HeyGen music catalog ("Astral Generated Music: e736cc00", 120 bpm),
# chosen over the old calm synth score so the film doesn't read as sad. It is loud from bar one, so no intro trim.
import subprocess

BED = os.path.join(ROOT, "assets/bgm/e736cc00.mp3")
raw = subprocess.run(["ffmpeg", "-v", "error", "-i", BED, "-t", str(DUR), "-ac", "2", "-ar", str(SR), "-f", "f32le", "-"],
                     capture_output=True, check=True).stdout
bed = np.frombuffer(raw, dtype="<f4").reshape(-1, 2).T.astype(float)
assert bed.shape[1] >= N - SR // 10, f"bed is {bed.shape[1] / SR:.1f}s, film is {DUR}s"
music = np.zeros((2, N))
music[:, : min(N, bed.shape[1])] = bed[:, :N]
music *= np.clip(t_arr(N) / 0.3, 0, 1)  # 0.3 s fade-in, no click at frame 0
duck = np.ones(N)
t = t_arr(N)
for s, d in VOICE:
    a0, a1 = s - 0.15, s + d + 0.05
    g = np.clip(np.minimum((t - a0) / 0.12, (a1 + 0.35 - t) / 0.35), 0, 1)
    duck = np.minimum(duck, 1 - 0.55 * g)
music *= duck
music *= np.clip((DUR - t) / 2.5, 0, 1)

sfx = np.zeros((2, N))
for c in [8.4, 14.4, 21.0, 26.0, 30.8, 35.0, 40.0, 50.0, 59.4]:
    place(sfx, glass_sweep(0.7, 0.08), c - 0.35, rng.uniform(-0.4, 0.4))
for at in [6.93, 7.13]:  # barriers land
    place(sfx, tom(0.5, 95, 52, 0.2), at, (-0.3, 0.3)[at > 7.0])
for k, at in enumerate([8.95, 9.5, 10.05, 10.6, 11.15]):  # each problem lands on the card
    place(sfx, tap(0.065), at, (-0.2, 0.25)[k % 2])
for at in [23.6, 23.85, 24.1]:  # check-in sliders set
    place(sfx, tap(0.07), at, 0.2)
place(sfx, tap(0.07), 26.35, 0.25)  # the walk nudge drops in
for at in [27.05, 27.4, 27.75, 28.1, 28.45]:  # habits ticked off
    place(sfx, tap(0.07), at, 0.2)
for at in [31.6, 31.82, 32.04]:  # resources arrive
    place(sfx, tap(0.06), at, -0.2)
for at in [40.6, 41.85, 43.1]:  # benefits
    place(sfx, tap(0.06), at, -0.25)
# End card: the website types itself in. Must match TYPE_AT / GAPS in compositions/endcard.html.
TYPE_AT, GAPS = 59.4 + 1.9, [0.09, 0.07, 0.1, 0.08, 0.11, 0.07, 0.09, 0.13, 0.08, 0.07, 0.1, 0.08]
for i in range(len(GAPS)):
    place(sfx, key_click(0.12), TYPE_AT + sum(GAPS[:i]), 0.1)
sfx = np.stack([reverb(sfx[0], 0.8, 0.15), reverb(sfx[1], 0.8, 0.15)])


def write(path, x, peak_db=-1.5):
    x = x / (np.max(np.abs(x)) + 1e-9) * 10 ** (peak_db / 20)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    pcm = (np.clip(x.T, -1, 1) * 32767).astype("<i2")
    with wave.open(path, "wb") as w:
        w.setnchannels(2)
        w.setsampwidth(2)
        w.setframerate(SR)
        w.writeframes(pcm.tobytes())
    print("wrote", path)


write(os.path.join(ROOT, "assets/music/score.wav"), music, -4.0)
write(os.path.join(ROOT, "assets/sfx/sfx.wav"), sfx, -6.0)
