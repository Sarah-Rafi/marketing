"""Elena Morgan reads the "Five stages" script: same words and timing as the reference narrator, in Elena's voice.

Each phrase is cloned from Elena's designed reference (~/Documents/marketing/voice/elena/elena-ref.wav, made by
scripts/design_voice.py) with Qwen3-TTS Base, trimmed, then time-fitted with ffmpeg atempo so it starts and ends where
the reference narrator's phrase did. That keeps the burned-in captions of the reused footage in sync.
Qwen3-TTS has no speed control, so each phrase gets a few takes and the one whose natural length fits best is kept.
Writes assets/voice/narration.wav (48 kHz mono, 91 s).
Run:  ~/.venvs/voiceclone/bin/python scripts/voice.py
"""

import os
import subprocess
import tempfile
import wave

import mlx.core as mx
import numpy as np
from mlx_audio.tts.utils import load_model

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
REF = os.path.expanduser("~/Documents/marketing/voice/elena/elena-ref")
SR = 48000
DUR = 91.0
TAKES = 3
# (start s, end s, text) - start/end are the reference narrator's first-word start and last-word end.
PHRASES = [
    (0.08, 3.57, "Claude might seem like the peak of artificial intelligence to most people,"),
    (3.65, 5.57, "but in reality, it's just the foundation."),
    (5.78, 8.08, "Because there are five stages to artificial intelligence,"),
    (8.22, 10.10, "and most people have only seen stage one."),
    (10.38, 12.21, "You open up Claude, or Chat G P T,"),
    (12.36, 13.75, "you type something in,"),
    (13.95, 15.21, "and it just responds."),
    (15.54, 17.98, "Stage two is when it stops feeling like a chatbot"),
    (18.01, 19.90, "and starts feeling like an assistant."),
    (20.18, 21.80, "Instead of answering your questions,"),
    (21.90, 23.60, "AI actually starts doing things for you."),
    (23.84, 26.62, "You give it a goal, and it figures out the steps to get there on its own."),
    (26.86, 28.43, "This is called agentic AI."),
    (28.70, 31.75, "Stage three is when it stops being one assistant, and becomes an entire team."),
    (31.98, 34.47, "Imagine having ten AI agents all running at the same time,"),
    (34.58, 36.54, "each with their own specific role."),
    (36.98, 38.64, "One is scanning the internet for information,"),
    (38.72, 39.45, "one is organizing it,"),
    (39.53, 40.85, "one is turning it into content,"),
    (40.88, 42.89, "and one is actually posting it for you."),
    (43.14, 46.42, "Stage four is the only thing that every tech billionaire is obsessed with right now."),
    (46.64, 47.48, "It is called A G I,"),
    (47.67, 49.55, "and the simplest way to understand it"),
    (49.62, 52.55, "is that this is the point where AI stops being a tool"),
    (52.59, 53.98, "and starts being a mind."),
    (54.26, 56.66, "It would not need to be trained for specific tasks anymore,"),
    (56.76, 59.48, "because it would just understand things the way humans do,"),
    (59.61, 60.52, "maybe even better."),
    (60.74, 61.91, "And then there's stage five,"),
    (61.97, 63.16, "which is superintelligence."),
    (63.34, 66.76, "This is AI that is completely beyond human intelligence altogether."),
    (66.98, 69.25, "It wouldn't just be answering questions or finishing tasks,"),
    (69.34, 73.63, "it would actually start solving problems that humanity has been stuck on for centuries."),
    (73.86, 75.43, "Things like disease, clean energy,"),
    (75.43, 78.00, "and scientific mysteries we don't even fully understand yet."),
    (78.14, 79.84, "So, the real question worth asking is this:"),
    (79.96, 81.44, "if we ever actually reach stage five,"),
    (81.54, 83.58, "is that the greatest breakthrough in human history,"),
    (83.58, 85.82, "or, honestly, the most dangerous thing we've ever created?"),
]
assert all(a < b for a, b, _ in PHRASES) and all(PHRASES[i][0] <= PHRASES[i + 1][0] for i in range(len(PHRASES) - 1))


def write_wav(path, audio, sr):
    with wave.open(path, "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(sr)
        w.writeframes((np.clip(audio, -1, 1) * 32767).astype("<i2").tobytes())


def read_mono(path):
    with wave.open(path) as w:
        assert w.getsampwidth() == 2 and w.getframerate() == SR, path
        x = np.frombuffer(w.readframes(w.getnframes()), "<i2").astype(np.float64) / 32768
        return x.reshape(-1, w.getnchannels()).mean(axis=1)


def ffdur(path):
    return float(subprocess.check_output(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", path]))


model = load_model("mlx-community/Qwen3-TTS-12Hz-1.7B-Base-8bit")
ref_text = open(REF + ".txt").read().strip()
TRIM = "silenceremove=start_periods=1:start_threshold=-45dB,areverse,silenceremove=start_periods=1:start_threshold=-45dB,areverse"
out = np.zeros(int(DUR * SR))
with tempfile.TemporaryDirectory() as tmp:
    prev_end = 0.0
    for i, (a, b, text) in enumerate(PHRASES):
        a = max(a, prev_end + 0.04)  # never talk over the previous phrase
        target = b - a + 0.12  # whisper word ends run early; a little air keeps fast phrases intelligible
        best = None
        for take in range(TAKES):
            mx.random.seed(1000 * i + take)
            raw, cut = os.path.join(tmp, f"{i}_{take}_raw.wav"), os.path.join(tmp, f"{i}_{take}_cut.wav")
            audio = np.concatenate([np.array(r.audio) for r in model.generate(text=text, ref_audio=REF + ".wav", ref_text=ref_text, lang_code="english")])
            write_wav(raw, audio, model.sample_rate)
            subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", raw, "-af", TRIM, cut], check=True)
            ratio = ffdur(cut) / target
            # a garbled or truncated take is far shorter than the words need; never prefer it for being "fast"
            if ratio > 0.6 and (best is None or abs(np.log(ratio)) < abs(np.log(best[0]))):
                best = (ratio, cut)
        assert best, f"phrase {i}: every take came out too short"
        ratio, cut = best
        # shortcut: atempo outside ~0.8-1.35 starts to sound processed; past that the phrase overruns into the gap instead.
        tempo = min(max(ratio, 0.8), 1.35)
        fit = os.path.join(tmp, f"{i}_fit.wav")
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", cut, "-af", f"atempo={tempo:.4f}", "-ar", str(SR), "-ac", "1", fit], check=True)
        x = read_mono(fit)
        prev_end = a + len(x) / SR
        s = int(a * SR)
        out[s : s + len(x)] += x[: len(out) - s]
        print(f"{i:02d} {a:6.2f}-{b:6.2f} best x{ratio:.2f} -> atempo {tempo:.2f}{'  (clamped)' if tempo != ratio else ''}", flush=True)

out = out / (np.max(np.abs(out)) + 1e-9) * 10 ** (-1.0 / 20)
path = os.path.join(ROOT, "assets/voice/narration.wav")
write_wav(path, out, SR)
print("wrote", path)
