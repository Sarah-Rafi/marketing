"""Background music: instrumental intro of the user's "Bang Bang" title track, with no lyrics.

The singing starts at ~21.0 s, so from the bar at 20.03 s the track replays the 4 bars before it
(12.03-19.00 s). The song is exactly 120 bpm with bars at 0.03 + 2n s, so the jump keeps the rhythm,
and a chroma check scored the join 0.997 (the progression repeats every 4 bars).
Run: ~/.venvs/kokoro/bin/python scripts/bang_bang_music.py "<path to song mp3>"
"""

import os
import subprocess
import sys
import wave

import numpy as np

SR, DUR = 48000, 22.5
CUT, JUMP = 20.03, 8.0  # bar start just before the vocal; jump back 4 bars
GAIN_DB, FADE_AT = 7.0, 20.8
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

raw = subprocess.run(["ffmpeg", "-v", "error", "-t", "30", "-i", sys.argv[1], "-f", "s16le", "-ac", "2", "-ar", str(SR), "-"], capture_output=True, check=True).stdout
x = np.frombuffer(raw, "<i2").reshape(-1, 2).astype(float) / 32768
n, c, j = int(DUR * SR), int(CUT * SR), int(JUMP * SR)
xf = int(0.02 * SR)  # 20 ms equal-power crossfade at the join
out = np.concatenate([x[:c], x[c - j : n - j]])
r = np.linspace(0, np.pi / 2, xf)[:, None]
out[c : c + xf] = x[c : c + xf] * np.cos(r) + x[c - j : c - j + xf] * np.sin(r)
out *= 10 ** (GAIN_DB / 20)
t = np.arange(n) / SR
out *= np.clip((DUR - t) / (DUR - FADE_AT), 0, 1)[:, None]
assert out.shape == (n, 2) and np.isfinite(out).all() and np.abs(out).max() < 1.0, "length or clipping"
path = os.path.join(ROOT, "assets/music/bang-bang.wav")
with wave.open(path, "wb") as w:
    w.setnchannels(2)
    w.setsampwidth(2)
    w.setframerate(SR)
    w.writeframes((out * 32767).astype("<i2").tobytes())
print("wrote", path)
