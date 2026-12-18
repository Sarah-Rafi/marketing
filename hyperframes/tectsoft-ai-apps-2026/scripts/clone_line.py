"""Re-says the one line whisper (and listeners) could not make out - "Although ChatGPT remains..." - in the user's own
cloned voice (Qwen3-TTS via mlx-audio; the user asked for their voice to be fixed "any way you need to").
Reference: assets/voice/clone/ref.wav, a 10.7 s stretch of their isolated voice ("They ranked the top 100 ...").
Take 0 of seed 900 was kept: clearest ("chat GPT" heard on every take) and closest to their pitch (267 vs 258 Hz median).
Run:  ~/.venvs/voiceclone/bin/python scripts/clone_line.py      (writes assets/voice/clone/chatgpt-line.wav)
"""

import os
import wave

import mlx.core as mx
import numpy as np
from mlx_audio.tts.utils import load_model

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
D = os.path.join(ROOT, "assets/voice/clone")
TEXT = "Although ChatGPT remains the most popular AI application, other platforms are quickly gaining popularity as well."
model = load_model("mlx-community/Qwen3-TTS-12Hz-1.7B-Base-8bit")
mx.random.seed(900)
audio = np.concatenate([np.array(r.audio) for r in model.generate(text=TEXT, ref_audio=os.path.join(D, "ref.wav"), ref_text=open(os.path.join(D, "ref.txt")).read().strip(), lang_code="english")])
with wave.open(os.path.join(D, "chatgpt-line.wav"), "wb") as w:
    w.setnchannels(1)
    w.setsampwidth(2)
    w.setframerate(model.sample_rate)
    w.writeframes((np.clip(audio, -1, 1) * 32767).astype("<i2").tobytes())
