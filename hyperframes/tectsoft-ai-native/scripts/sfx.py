"""The reference's own sound effects, its narrator removed -> assets/sfx/sfx.wav (48 kHz stereo, 64 s).

Demucs splits the reference audio into vocals / everything else; we keep everything else (clicks, swishes, risers)
at its original timing, and add one quiet airy glass sweep into the end card (house transition sound).
Run:  ~/.venvs/kokoro/bin/python -I scripts/sfx.py <reference.mp4>   (needs ~/.venvs/demucs)
"""

import os
import subprocess
import sys
import tempfile
import wave

import numpy as np

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SR = 48000
DUR = 64.0
END = 59.7  # end card fade-in, as in index.html
rng = np.random.default_rng(7)


def fft_filter(x, lo=None, hi=None, slope=6.0):
    f = np.fft.rfftfreq(len(x), 1 / SR)
    g = np.ones_like(f)
    if lo:
        g *= 1 / (1 + (lo / np.maximum(f, 1)) ** slope)
    if hi:
        g *= 1 / (1 + (f / hi) ** slope)
    return np.fft.irfft(np.fft.rfft(x) * g, len(x))


def glass_sweep(dur=0.7, amp=0.09):
    """Airy glass (same as fitness-at-home-pitch/scripts/score.py): band-passed air sweeping up, faint shimmer."""
    n = int(dur * SR)
    t = np.arange(n) / SR
    p = t / dur
    x = rng.standard_normal(n)
    bands = [fft_filter(x, lo=lo, hi=hi, slope=8) for lo, hi in ((1800, 3500), (3500, 6500), (6500, 11000))]
    w = [np.clip(1 - abs(p * 2 - k), 0, 1) for k in range(3)]
    air = sum(wk * bk for wk, bk in zip(w, bands))
    ph = 2 * np.pi * np.cumsum(2600 + 2200 * p) / SR
    shimmer = 0.06 * (np.sin(ph) + 0.5 * np.sin(1.5 * ph + 1.3))
    env = np.sin(np.pi * t / dur) ** 2
    return amp * (air / (np.std(air) + 1e-9) * 0.25 + shimmer) * env


def read_wav(path):
    with wave.open(path) as w:
        assert w.getsampwidth() == 2 and w.getframerate() == SR, path
        return np.frombuffer(w.readframes(w.getnframes()), "<i2").astype(np.float64).reshape(-1, w.getnchannels()) / 32768


src = sys.argv[1]
with tempfile.TemporaryDirectory() as tmp:
    wav = os.path.join(tmp, "ref.wav")
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", src, "-vn", "-ac", "2", "-ar", "44100", wav], check=True)
    py = os.path.expanduser("~/.venvs/demucs/bin/python")
    subprocess.run([py, "-m", "demucs", "--two-stems=vocals", "-n", "htdemucs", "-o", tmp, wav], check=True)
    rest = os.path.join(tmp, "rest.wav")
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", os.path.join(tmp, "htdemucs", "ref", "no_vocals.wav"), "-ar", str(SR), "-ac", "2", rest], check=True)
    x = read_wav(rest)

out = np.zeros((int(DUR * SR), 2))
out[: len(x)] += x[: len(out)]
g = glass_sweep()
s = int((END - 0.25) * SR)
out[s : s + len(g)] += g[:, None]
assert np.max(np.abs(out)) < 1.0, "clipping"  # the reference was mastered with voice on top: the rest alone has headroom
path = os.path.join(ROOT, "assets/sfx/sfx.wav")
with wave.open(path, "wb") as w:
    w.setnchannels(2)
    w.setsampwidth(2)
    w.setframerate(SR)
    w.writeframes((out * 32767).astype("<i2").tobytes())
print("wrote", path, f"peak {20 * np.log10(np.max(np.abs(out))):.1f} dBFS")
