"""Narration with ElevenLabs (more natural than the Kokoro voice used in the other TECTSOFT videos).

Reads scripts/narration.tsv, writes assets/voice/<id>.wav and prints each clip's duration.
The key comes from $ELEVENLABS_API_KEY only; it is never written anywhere.

Run:  ~/.venvs/kokoro/bin/python scripts/voice_elevenlabs.py [voice_id]
"""

import json
import os
import subprocess
import sys
import urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
VOICE_ID = sys.argv[1] if len(sys.argv) > 1 else "nPczCjzI2devNBz1zQrb"  # "Brian": warm, deep, conversational (premade)
KEY = os.environ.get("ELEVENLABS_API_KEY")
if not KEY:
    sys.exit("ELEVENLABS_API_KEY is not set")

lines = [l.rstrip("\n").split("\t", 1) for l in open(os.path.join(HERE, "narration.tsv")) if l.strip()]
prev = None
for i, (cid, text) in enumerate(lines):
    body = {
        "text": text,
        "model_id": "eleven_multilingual_v2",
        # Lower stability = livelier, less monotone read; neighbouring lines keep the delivery consistent.
        "voice_settings": {"stability": 0.4, "similarity_boost": 0.8, "style": 0.25, "use_speaker_boost": True},
        "previous_text": lines[i - 1][1] if i else None,
        "next_text": lines[i + 1][1] if i + 1 < len(lines) else None,
    }
    req = urllib.request.Request(
        f"https://api.elevenlabs.io/v1/text-to-speech/{VOICE_ID}?output_format=mp3_44100_128",
        data=json.dumps(body).encode(),
        headers={"xi-api-key": KEY, "Content-Type": "application/json", "Accept": "audio/mpeg"},
    )
    mp3 = urllib.request.urlopen(req, timeout=60).read()
    out = os.path.join(ROOT, "assets", "voice", f"{cid}.wav")
    # Trim the leading/trailing silence so data-start lands on the first word.
    trim = "silenceremove=start_periods=1:start_threshold=-45dB,areverse,silenceremove=start_periods=1:start_threshold=-45dB,areverse"
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", "pipe:0", "-af", trim, "-ar", "48000", "-ac", "1", out], input=mp3, check=True)
    dur = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", out], capture_output=True, text=True).stdout.strip()
    print(f"{cid}\t{float(dur):.2f}\t{text}")
