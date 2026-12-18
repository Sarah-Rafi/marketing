"""Writes assets/talk/voice-clean.wav: the take's voice without the background bumps (someone moving things in the room).

Apple's high quality voice isolation (scripts/isolate_voice.swift) on raw.mov's audio, put on the video clock first (the
audio stream starts 72 ms after the picture). Checked against the earlier Demucs stem (assets/talk/voice-isolated.wav): gaps
between words about 9 dB quieter, speech level the same, and a Whisper read-back of the film loses no word.
Run:  python3 scripts/clean_voice.py        (ffmpeg + swiftc), then scripts/edit.py
"""
import os, subprocess, tempfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
P = lambda *a: os.path.join(ROOT, *a)
TMP = tempfile.mkdtemp()
raw, iso, tool = os.path.join(TMP, "raw.wav"), os.path.join(TMP, "iso.wav"), os.path.join(TMP, "isolate_voice")
run = lambda *a: subprocess.run(a, check=True)
run("ffmpeg", "-v", "error", "-y", "-i", P("assets/talk/raw.mov"), "-vn", "-af", "aresample=48000:async=1:first_pts=0", "-ac", "1", "-c:a", "pcm_s16le", raw)
run("swiftc", "-O", P("scripts/isolate_voice.swift"), "-o", tool)
run(tool, raw, iso)
run("ffmpeg", "-v", "error", "-y", "-i", iso, "-c:a", "pcm_s16le", P("assets/talk/voice-clean.wav"))
