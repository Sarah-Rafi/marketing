"""Design Elena Morgan's voice once, from her character profile, with Qwen3-TTS VoiceDesign (Apache 2.0).

Writes a few candidate takes of the same sample paragraph to ~/Documents/marketing/voice/elena/candidates/. The chosen
take becomes elena-ref.wav (+ elena-ref.txt), and every video then clones that one clip with the Base model, so her voice
stays the same across videos (designing per line would drift).
Run:  ~/.venvs/voiceclone/bin/python scripts/design_voice.py
"""

import os
import sys
import wave

import mlx.core as mx
import numpy as np
from mlx_audio.tts.utils import load_model


def write_wav(path, audio, sr):
    with wave.open(path, "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(sr)
        w.writeframes((np.clip(audio, -1, 1) * 32767).astype("<i2").tobytes())


OUT = os.path.expanduser("~/Documents/marketing/voice/elena/candidates")
INSTRUCT = (
    "A warm, confident woman in her late twenties presenting technology content to camera. Naturally feminine, "
    "moderately pitched voice; clear international English with a subtle American accent; crisp articulation. "
    "Calm, intelligent and expressive, like a technology consultant talking directly to the viewer: natural emphasis "
    "on key words, gentle rises and falls in pitch, short conversational pauses. Brisk, engaging pace. "
    "Never robotic, monotonous, over-excited or like a newsreader."
)
TEXT = (
    "Everyone is talking about artificial intelligence. But very few businesses are asking the right question. "
    "Where can AI actually create measurable value? That's what separates businesses experimenting with AI "
    "from businesses actually growing with it."
)

os.makedirs(OUT, exist_ok=True)
model = load_model("mlx-community/Qwen3-TTS-12Hz-1.7B-VoiceDesign-8bit")
for seed in [int(s) for s in sys.argv[1:]] or [1, 2, 3, 4]:
    mx.random.seed(seed)
    audio = np.concatenate([np.array(r.audio) for r in model.generate(text=TEXT, instruct=INSTRUCT, lang_code="english")])
    path = os.path.join(OUT, f"elena-take{seed}.wav")
    write_wav(path, audio, model.sample_rate)
    print(f"{path}  {len(audio) / model.sample_rate:.1f}s")
with open(os.path.join(OUT, "text.txt"), "w") as f:
    f.write(TEXT + "\n")
