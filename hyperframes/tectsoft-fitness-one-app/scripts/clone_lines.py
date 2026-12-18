"""Says one clause in the user's own cloned voice (Qwen3-TTS via mlx-audio): "Of course, not every business needs every feature,",
because the "not" in the take is too faint to hear and the line then says the opposite. It plays over an illustration.
(The hook is the user's own spoken line; a cloned alternative was tried and rejected.)
Reference: assets/voice/clone/ref.wav, 12.6 s of their isolated voice from the same take.
Run:  ~/.venvs/voiceclone/bin/python scripts/clone_lines.py      (writes assets/voice/clone/not-every.wav)
"""
import os, sys, wave
import mlx.core as mx
import numpy as np
from mlx_audio.tts.utils import load_model

D = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "assets/voice/clone")
LINES = {  # file: (text, seed); seeds picked from eight tries each: closest to their pitch, every word read back by whisper
    "not-every": ("Of course, not every business needs every feature,", 905),
}
if __name__ == "__main__":
    model = load_model("mlx-community/Qwen3-TTS-12Hz-1.7B-Base-8bit")
    ref = dict(ref_audio=os.path.join(D, "ref.wav"), ref_text=open(os.path.join(D, "ref.txt")).read().strip(), lang_code="english")
    only = sys.argv[1:]  # e.g. "not-every 900 901": try other seeds, written as <name>-<seed>.wav
    jobs = [(f"{only[0]}-{n}", LINES[only[0]][0], int(n)) for n in only[1:]] or [(k, t, n) for k, (t, n) in LINES.items()]
    for name, text, seed in jobs:
        mx.random.seed(seed)
        a = np.concatenate([np.array(r.audio) for r in model.generate(text=text, **ref)])
        with wave.open(os.path.join(D, name + ".wav"), "wb") as w:
            w.setnchannels(1); w.setsampwidth(2); w.setframerate(model.sample_rate)
            w.writeframes((np.clip(a, -1, 1) * 32767).astype("<i2").tobytes())
