"""Make room for three more statement cards without breaking the music sync.

Repeats the "WE SOLVE BUSINESS PROBLEMS." bar of the reference soundtrack (frames 290-315: silence, one
burst, silence) three times, inserted at frame 316 where "IT'S" starts. Both splice points are silent
(-93 dB), so the joins are clean and every later cut keeps its place relative to the music.
Writes assets/audio/track-extended.wav. Run: ~/.venvs/kokoro/bin/python scripts/extend_track.py
"""

import os
import wave

import numpy as np

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FPS = 30
UNIT = (290, 316)  # frames of the repeated bar; cut times sit half a frame early, like the clips
INSERT_AT, COPIES = 316, 3

with wave.open(os.path.join(ROOT, "assets/audio/track.wav")) as w:
    sr, ch, sw = w.getframerate(), w.getnchannels(), w.getsampwidth()
    x = np.frombuffer(w.readframes(w.getnframes()), np.int16).reshape(-1, ch)

s = lambda f: int(round((f - 0.5) / FPS * sr))
unit = x[s(UNIT[0]):s(UNIT[1])]
for edge in (unit[:int(0.02 * sr)], unit[-int(0.02 * sr):], x[s(INSERT_AT) - int(0.02 * sr):s(INSERT_AT)]):
    assert np.abs(edge).max() < 200, "splice point is not silent"
y = np.concatenate([x[:s(INSERT_AT)]] + [unit] * COPIES + [x[s(INSERT_AT):]])
assert len(y) == len(x) + COPIES * len(unit)

with wave.open(os.path.join(ROOT, "assets/audio/track-extended.wav"), "wb") as w:
    w.setnchannels(ch)
    w.setsampwidth(sw)
    w.setframerate(sr)
    w.writeframes(y.astype("<i2").tobytes())
print(f"wrote track-extended.wav: {len(y) / sr:.3f} s (+{COPIES * len(unit) / sr:.3f} s)")
