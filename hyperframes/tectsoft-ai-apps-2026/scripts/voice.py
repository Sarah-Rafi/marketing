"""Elena reads the "AI apps 2026" script in her own pace (no reference timing to fit).

Each phrase is cloned from Elena's designed reference (~/Documents/marketing/voice/elena/elena-ref.wav) with
Qwen3-TTS Base. Every phrase gets a few takes; whisper (whisper.cpp, small.en) transcribes each take and the one whose
words match the script best is kept (ties: the median-length take, which sounds least rushed), so garbled or truncated takes never make the cut.
Writes assets/voice/phrases/NN.wav (48 kHz mono, silence trimmed) and assets/voice/phrases.json (durations + transcripts).
Run:  ~/.venvs/voiceclone/bin/python scripts/voice.py [phrase indexes to redo]
"""

import json
import os
import re
import subprocess
import sys
import tempfile
import wave

import mlx.core as mx
import numpy as np
from mlx_audio.tts.utils import load_model

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
REF = os.path.expanduser("~/Documents/marketing/voice/elena/elena-ref")
WHISPER_MODEL = os.path.expanduser("~/.cache/hyperframes/whisper/models/ggml-small.en.bin")
OUT = os.path.join(ROOT, "assets/voice/phrases")
SR = 48000
TAKES = 3
# Spoken text (spelled for the voice model) and what whisper should hear back.
PHRASES = [
    "One of the trending articles of twenty twenty-six shows just how fast AI is taking over the market.",
    "A sixteen Z ranked the top one hundred AI apps people actually use.",
    "Per person, Singapore uses AI the most. The US? Only twentieth.",
    "And it's not just chatbots anymore. People are creating, coding, and getting real work done.",
    "ChatGPT still leads, but the race is on.",
    "Creative AI has moved past images, into video, voice and music.",
    "And the biggest shift? AI agents that don't just answer. They do the work.",
    "So before you build an AI app, ask yourself four questions.",
]

PICK = {2: 0}  # phrase 2: take 0 keeps the questioning pause after "The US?"


def words(s):
    s = s.lower().replace("chat gpt", "chatgpt").replace("a16z", "a sixteen z").replace("2026", "twenty twenty six")
    s = s.replace("tech soft", "tectsoft").replace("techsoft", "tectsoft").replace("tectsoft", "tectsoft")
    return re.findall(r"[a-z0-9']+", s.replace("-", " "))


def wer(ref, hyp):
    r, h = words(ref), words(hyp)
    d = list(range(len(h) + 1))
    for i in range(1, len(r) + 1):
        prev, d[0] = d[0], i
        for j in range(1, len(h) + 1):
            cur = min(d[j] + 1, d[j - 1] + 1, prev + (r[i - 1] != h[j - 1]))
            prev, d[j] = d[j], cur
    return d[len(h)] / max(len(r), 1)


def write_wav(path, audio, sr):
    with wave.open(path, "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(sr)
        w.writeframes((np.clip(audio, -1, 1) * 32767).astype("<i2").tobytes())


def ffdur(path):
    return float(subprocess.check_output(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", path]))


def transcribe(path):
    w16 = path + ".16k.wav"
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", path, "-ar", "16000", "-ac", "1", w16], check=True)
    txt = subprocess.run(["whisper-cli", "-m", WHISPER_MODEL, "-f", w16, "-nt", "-np"], check=True, capture_output=True, text=True).stdout
    return " ".join(txt.split())


TRIM = "silenceremove=start_periods=1:start_threshold=-45dB,areverse,silenceremove=start_periods=1:start_threshold=-45dB,areverse"
assert words("ChatGPT a16z TECTSOFT") == ["chatgpt", "a", "sixteen", "z", "tectsoft"] and wer("a b c", "a x c") == 1 / 3

os.makedirs(OUT, exist_ok=True)
meta_path = os.path.join(ROOT, "assets/voice/phrases.json")
meta = json.load(open(meta_path)) if os.path.exists(meta_path) else {}
redo = {int(a) for a in sys.argv[1:]} or set(range(len(PHRASES)))
model = load_model("mlx-community/Qwen3-TTS-12Hz-1.7B-Base-8bit")
ref_text = open(REF + ".txt").read().strip()
with tempfile.TemporaryDirectory() as tmp:
    for i, text in enumerate(PHRASES):
        if i not in redo:
            continue
        takes = []
        for take in range(TAKES):
            mx.random.seed(7000 + 100 * i + take)
            raw, cut = os.path.join(tmp, f"{i}_{take}_raw.wav"), os.path.join(tmp, f"{i}_{take}.wav")
            audio = np.concatenate([np.array(r.audio) for r in model.generate(text=text, ref_audio=REF + ".wav", ref_text=ref_text, lang_code="english")])
            write_wav(raw, audio, model.sample_rate)
            subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", raw, "-af", TRIM, "-ar", str(SR), "-ac", "1", cut], check=True)
            heard = transcribe(cut)
            takes.append((wer(text, heard), ffdur(cut), cut, heard))
            print(f"{i:02d}.{take}  wer {takes[-1][0]:.2f}  {takes[-1][1]:.2f}s  {heard}", flush=True)
        best = [t for t in takes if round(t[0], 2) == round(min(t[0] for t in takes), 2)]
        if i in PICK:  # a take chosen by ear/punctuation overrides the rule
            best = [takes[PICK[i]]]
        # the most natural read: the median-length clean take (the fastest one tends to sound rushed)
        e, dur, cut, heard = sorted(best, key=lambda t: t[1])[(len(best) - 1) // 2]
        os.replace(cut, os.path.join(OUT, f"{i:02d}.wav"))
        meta[f"{i:02d}"] = {"text": text, "dur": round(dur, 3), "wer": round(e, 3), "heard": heard}
        print(f"{i:02d} -> {dur:.2f}s wer {e:.2f}", flush=True)
json.dump(meta, open(meta_path, "w"), indent=1)
print("total speech", round(sum(m["dur"] for m in meta.values()), 2), "s")
