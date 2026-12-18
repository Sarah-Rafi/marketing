"""Unused since 2026-12-10, when the proposal example it fixed was cut for length (edit.py CUTS).

Patch one line of the speaker's take in their own (cloned) voice - asked for on 2026-12-10, with their permission to
edit their voice: they said "to prepare a business proposal." but meant the skill chain the illustrations show.

Qwen3-TTS (mlx-audio, ~/.venvs/voiceclone) clones their voice from 10 s of the Demucs-cleaned take and says the corrected
phrase; the take is trimmed, EQ-matched to the speaker's long-term spectrum and level-matched, then edit.py drops it in
over recording 48.992-50.52 s (the cut lands in the stop before "to"). Writes assets/voice/fix-proposal.wav + .json.
Run: ~/.venvs/voiceclone/bin/python scripts/fix_line.py
"""

import json
import os
import subprocess
import tempfile
import wave

import mlx.core as mx
import numpy as np
from mlx_audio.tts.utils import load_model

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
VOC = os.path.join(ROOT, "assets/voice/recording-vocals.wav")
OUT = os.path.join(ROOT, "assets/voice/fix-proposal")
TEXT = "to prepare a business proposal with a skill chain."
SEED = 902  # of four takes, this one matched the speaker's pitch (253 vs 247 Hz) and brightness best; whisper hears it clean
REF = (67.6, 78.2, "You can think of context as your agent's memory, which includes the information it reads, stores and "
       "refers to while working. You don't even need a complicated system to get started.")
SR = 48000


def load(path, sr=SR, ss=None, to=None):
    cut = ["-ss", str(ss), "-to", str(to)] if ss is not None else []
    raw = subprocess.run(["ffmpeg", "-v", "error", *cut, "-i", path, "-ac", "1", "-ar", str(sr), "-f", "f32le", "-"],
                         capture_output=True, check=True).stdout
    return np.frombuffer(raw, "<f4").astype(np.float64)


def ltas(x, n=4096):
    """Long-term average spectrum of the voiced frames, smoothed over ~1/6 octave."""
    frames = [x[i:i + n] * np.hanning(n) for i in range(0, len(x) - n, n // 2)]
    frames = [f for f in frames if np.sqrt((f ** 2).mean()) > 0.01]
    s = np.mean([np.abs(np.fft.rfft(f)) ** 2 for f in frames], axis=0)
    f = np.fft.rfftfreq(n, 1 / SR)
    return f, np.array([s[(f >= fc / 1.06) & (f <= fc * 1.06)].mean() if fc > 40 else s[1] for fc in f])


with tempfile.TemporaryDirectory() as tmp:
    ref = os.path.join(tmp, "ref.wav")
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-ss", str(REF[0]), "-to", str(REF[1]), "-i", VOC, "-ac", "1", "-ar", "24000", ref],
                   check=True)
    model = load_model("mlx-community/Qwen3-TTS-12Hz-1.7B-Base-8bit")
    mx.random.seed(SEED)
    audio = np.concatenate([np.array(r.audio) for r in model.generate(text=TEXT, ref_audio=ref, ref_text=REF[2], lang_code="english")])
    raw = os.path.join(tmp, "raw.wav")
    with wave.open(raw, "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(model.sample_rate)
        w.writeframes((np.clip(audio, -1, 1) * 32767).astype("<i2").tobytes())
    # keep a little air at the end: a tight trim clips the soft final "n" of "chain"
    trim = ("silenceremove=start_periods=1:start_threshold=-45dB:start_silence=0.02,areverse,"
            "silenceremove=start_periods=1:start_threshold=-55dB:start_silence=0.10,areverse")
    cut = os.path.join(tmp, "cut.wav")
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", raw, "-af", trim, "-ar", str(SR), "-ac", "1", cut], check=True)
    x = load(cut)

# tone: filter the clone's spectrum toward the speaker's (her real take, 40-62 s), at most +-8 dB
her = load(VOC, ss=40, to=62)
f, a = ltas(her)
_, b = ltas(x)
gain_db = np.clip(10 * np.log10((a / a.sum()) / (b / b.sum())), -8, 8)
X = np.fft.rfft(x)
fx = np.fft.rfftfreq(len(x), 1 / SR)
x = np.fft.irfft(X * 10 ** (np.interp(fx, f, gain_db) / 20), len(x))
# level: the same speech RMS as the words it replaces
around = load(VOC, ss=47.1, to=50.52)
rms = lambda v: np.sqrt((v[np.abs(v) > 0.01] ** 2).mean())  # noqa: E731
x *= rms(around) / rms(x)
fade = int(0.004 * SR)
x[:fade] *= np.linspace(0, 1, fade)
x[-int(0.03 * SR):] *= np.linspace(1, 0, int(0.03 * SR))
with wave.open(OUT + ".wav", "wb") as w:
    w.setnchannels(1)
    w.setsampwidth(2)
    w.setframerate(SR)
    w.writeframes((np.clip(x, -1, 1) * 32767).astype("<i2").tobytes())

# word times for the captions (a short clip, so whisper's timings hold)
with tempfile.TemporaryDirectory() as tmp:
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", OUT + ".wav", "-ar", "16000", f"{tmp}/p.wav"], check=True)
    subprocess.run(["whisper-cli", "-m", os.path.expanduser("~/.cache/hyperframes/whisper/models/ggml-small.en.bin"), "-f",
                    f"{tmp}/p.wav", "-ml", "1", "-sow", "-oj", "-np"], check=True, capture_output=True)
    segs = json.load(open(f"{tmp}/p.wav.json"))["transcription"]
words = [[s["text"].strip(), s["offsets"]["from"] / 1000, s["offsets"]["to"] / 1000] for s in segs if s["text"].strip()]
json.dump(words, open(OUT + ".json", "w"), indent=0)
print(f"{len(x) / SR:.2f} s:", " ".join(w[0] for w in words))
