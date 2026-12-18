"""New voice for the reference script: same words, same timing, different voice.

Each phrase is spoken by Kokoro (am_michael), trimmed, then time-fitted with ffmpeg atempo so it starts and ends where
the reference narrator's phrase did (word times from whisper on the reference). That keeps the burned-in captions of the
recoloured footage in sync. Writes assets/voice/narration.wav (48 kHz mono, 64 s).
Run:  HYPERFRAMES_PYTHON=~/.venvs/kokoro/bin/python ~/.venvs/kokoro/bin/python scripts/voice.py
"""

import os
import subprocess
import tempfile
import wave

import numpy as np

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SR = 48000
DUR = 64.0
SPEED = 1.15
# (start s, end s, text) - the slot each line must fill: the reference narrator's phrase times, so it lands on the
# footage's animated words. Simple-English script (2026-12-10, ~/Documents/marketing/AI_Native_Script.md); the
# on-screen words are kept verbatim.
PHRASES = [
    (0.01, 2.64, "Look, just using Claude doesn't make you AI native."),
    (2.64, 5.90, "That's a coffee shop with a website calling itself a tech company."),
    (6.04, 10.27, "Being AI native really comes down to three layers: people, agents, and context."),
    (10.52, 11.99, "People sit at the top."),
    (12.28, 14.56, "Your job is no longer about actually doing the work."),
    (14.80, 16.85, "You must own the strategy and the taste."),
    (17.08, 19.86, "Basically, you're the manager, and your agents are your team."),
    (20.08, 23.28, "Okay, so we are now at the middle layer: agents."),
    (23.52, 26.42, "Most people give their agent one skill and think that's it."),
    (26.64, 31.37, "But what you really want is a skill chain. One step finishes, and the next one starts."),
    (31.52, 34.92, "So let's say you build a proposal writing skill chain."),
    (34.92, 37.16, "First, it builds a small website,"),
    (37.16, 39.67, "then it rewrites the whole thing to sound like you,"),
    (39.68, 43.56, "and then it checks every fact against your real call notes, so nothing's made up."),
    (43.56, 47.26, "But here's the catch. None of it works without the bottom layer: context."),
    (47.48, 50.93, "Think of it as your agent's memory, everything it reads and saves."),
    (51.12, 54.50, "And honestly, a few simple text files are enough to start."),
    (54.74, 59.07, "Put all three together, and that's the difference between using AI and being AI native."),
]
assert all(a < b for a, b, _ in PHRASES) and all(PHRASES[i][0] <= PHRASES[i + 1][0] for i in range(len(PHRASES) - 1))


def read_mono(path):
    with wave.open(path) as w:
        assert w.getsampwidth() == 2 and w.getframerate() == SR, path
        x = np.frombuffer(w.readframes(w.getnframes()), "<i2").astype(np.float64) / 32768
        return x.reshape(-1, w.getnchannels()).mean(axis=1)


def ffdur(path):
    return float(subprocess.check_output(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", path]))


TRIM = "silenceremove=start_periods=1:start_threshold=-45dB,areverse,silenceremove=start_periods=1:start_threshold=-45dB,areverse"
out = np.zeros(int(DUR * SR))
with tempfile.TemporaryDirectory() as tmp:
    prev_end = 0.0
    for i, (a, b, text) in enumerate(PHRASES):
        raw, cut, fit = (os.path.join(tmp, f"{i}_{k}.wav") for k in ("raw", "cut", "fit"))
        a = max(a, prev_end + 0.04)  # never talk over the previous phrase
        target = b - a + 0.12  # whisper word ends run early; a little air keeps fast phrases intelligible

        def speak(speed):
            subprocess.run(["npx", "--yes", "hyperframes@0.9.39", "tts", text, "-v", "am_michael", "-s", f"{speed:.3f}", "-o", raw], check=True, capture_output=True, stdin=subprocess.DEVNULL)
            subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", raw, "-af", TRIM, cut], check=True)
            return ffdur(cut) / target

        ratio = speak(SPEED)
        if ratio > 1.12:  # a fast phrase: let the voice model speed up natively, leave atempo only the last few percent
            ratio = speak(min(1.6, SPEED * ratio / 1.04))
        elif ratio < 0.92:  # a slow phrase: let the voice model slow down natively instead of stretching it
            ratio = speak(max(0.75, SPEED * ratio / 0.97))
        # shortcut: atempo outside ~0.8-1.35 starts to sound processed; past that the phrase overruns into the gap instead.
        tempo = min(max(ratio, 0.8), 1.35)
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", cut, "-af", f"atempo={tempo:.4f}", "-ar", str(SR), "-ac", "1", fit], check=True)
        x = read_mono(fit)
        prev_end = a + len(x) / SR
        s = int(a * SR)
        out[s : s + len(x)] += x[: len(out) - s]
        print(f"{i:02d} {a:6.2f}-{b:6.2f} tts {ffdur(cut):.2f}s -> x{tempo:.2f}{'  (clamped)' if tempo != ratio else ''}")

out = out / (np.max(np.abs(out)) + 1e-9) * 10 ** (-1.0 / 20)
path = os.path.join(ROOT, "assets/voice/narration.wav")
with wave.open(path, "wb") as w:
    w.setnchannels(1)
    w.setsampwidth(2)
    w.setframerate(SR)
    w.writeframes((np.clip(out, -1, 1) * 32767).astype("<i2").tobytes())
# Match the reference narrator's level over its own music bed: its mix is -14.2 LUFS, the bed alone -24.2, so the voice ~-14.7.
LOUD = "loudnorm=I=-14.7:TP=-2:LRA=9"
subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", path, "-af", LOUD, "-ar", str(SR), path + ".tmp.wav"], check=True)
os.replace(path + ".tmp.wav", path)
print("wrote", path)
