# Cloning your own voice for TECTSOFT videos

A step-by-step guide to recording your voice once and then having every TECTSOFT video narrated in it. It uses **Qwen3-TTS**, a free open-source voice model from Alibaba. It runs entirely on your Mac, so your voice never leaves your computer.

**At a glance**

| | |
|---|---|
| Cost | Free |
| Runs on | Your MacBook Pro (Apple M1 Pro, 32 GB RAM), fully offline after setup |
| Commercial use | Allowed (Apache 2.0 licence) |
| Your time | About 30 minutes to record, once |
| Disk space | About 3.6 GB: 3.1 GB model + 0.5 GB tools (already installed) |
| Speed | About 8 seconds per sentence (tested on your Mac) |
| Model | `mlx-community/Qwen3-TTS-12Hz-1.7B-Base-8bit`, run with `mlx-audio` |

---

## 1. How it works

1. You record yourself reading a short script, 1–2 minutes, once.
2. From that recording we cut one clean **10–20 second clip**. This is your "reference voice".
3. For every new video, the model reads the script **in the voice, accent and style of that clip**. Nothing is trained or uploaded. The model listens to the clip each time it speaks.
4. Each sentence is fitted to the video's timing, exactly as the current AI voice is.

> **The clone copies your delivery as well as your sound.** If you read the sample flat and tired, the clone sounds flat and tired. If you read it like you're presenting TECTSOFT to a client, that's what you get back. The recording is the most important step.

---

## 2. What you need

- [ ] **A recorder.** Your iPhone (Voice Memos app) is good enough. A USB microphone is better if you have one. Avoid the MacBook's built-in mic and AirPods: they pick up room noise and sound thin.
- [ ] **A quiet, "soft" room.** A bedroom with a bed, curtains and a carpet works well, and so does a walk-in wardrobe. Avoid bathrooms, kitchens and empty offices: hard walls add echo, and the clone copies the echo.
- [ ] **Silence.** Turn off fans, AC and music, close the windows, and put your phone in Airplane mode if you record on it.
- [ ] **A glass of water**, and 30 minutes when you're not rushed.
- [ ] **Some free disk space.** The tool and model are already installed. After that, your Mac has about **4.8 GB free** (the disk is 98% full). That's enough for voice work, but video renders need room too, so clearing some space soon is a good idea.

---

## 3. Recording your voice

### 3.1 Set up the iPhone (one time)

1. Open **Settings → Apps → Voice Memos → Audio Quality** and choose **Lossless**.
2. Switch on **Airplane mode** so no calls or notifications interrupt the take.

> On a Mac with a USB mic instead: open **QuickTime Player → File → New Audio Recording**, click the small arrow next to the record button, and pick your microphone with **Quality: Maximum**.

### 3.2 Position and volume

- Hold or prop the phone **15–20 cm (a hand's width) from your mouth**, slightly **to the side** rather than straight in front. That avoids popping "p" and "b" sounds.
- Keep the same distance for the whole recording. Sit down so you don't sway.
- Speak at your **normal presenting volume**. Don't whisper and don't shout.
- **Test first:** record 10 seconds, play it back on headphones and check:
  - no hiss, hum or echo
  - no crackle or distortion on loud words (if there is, move back a little)
  - you can hear yourself clearly without turning the volume up

### 3.3 How to read

- Read it the way you want the videos to sound: **confident, warm, clear**. A slight smile helps; you can hear it.
- Don't rush. Pause naturally at full stops and commas.
- If you stumble, **stop, wait two seconds, and read the whole sentence again**. Don't restart the recording; I'll cut the mistakes out.
- Leave **2 seconds of silence** at the start and at the end.

### 3.4 Record two takes

| Take | Style | File name |
|---|---|---|
| A | Energetic "ad" voice, like a strong reel | `my-voice-energetic.m4a` |
| B | Calm explainer voice, like a walkthrough video | `my-voice-calm.m4a` |

Each take is the full script below, read once (about 1–2 minutes).

### 3.5 The script to read

It covers the brand name, the website, a question, numbers and the sounds of English, so the clone learns how **you** say them.

> Hi, I'm recording this sample for TECTSOFT.
>
> At TECTSOFT, we build software that actually moves a business forward: mobile apps, web platforms, and AI agents that take real work off your team's plate.
>
> Here's how it usually starts. You come to us with an idea, maybe just a sketch on a napkin. We ask a lot of questions. Who is it for? What problem does it solve? What does success look like in three months?
>
> Then we design it, build it, test it, and launch it. Quickly, but carefully. And we don't disappear after launch.
>
> Most businesses still do hours of manual work every single week: copying data between spreadsheets, chasing approvals, answering the same twenty questions. That's exactly the kind of work an AI agent can take over.
>
> Want to see what we could build for you? Visit tectsoft.com, or email hello@tectsoft.com.
>
> Let's build something great together.

### 3.6 Get the files onto the Mac

1. In Voice Memos, tap the recording → **⋯ → Share → AirDrop** to your Mac (or **Save to Files → iCloud Drive**).
2. Put both files in this folder (create it if needed):
   `~/Documents/marketing/voice/`
3. Tell me the files are there. I'll do steps 5 and 6 for you.

### 3.7 Checklist before you send

- [ ] Both takes recorded, each with the full script
- [ ] Played back on headphones: no echo, hiss, music or traffic
- [ ] No distorted or crackly words
- [ ] Files named `my-voice-energetic.m4a` and `my-voice-calm.m4a`, in `~/Documents/marketing/voice/`

---

## 4. Installing the cloning tool (one time)

This is already done on your Mac. These are the steps if you ever need to set it up again, for example on a new computer. Open **Terminal** and run:

```bash
# 1. Tools: Homebrew (https://brew.sh) must already be installed
brew install uv ffmpeg

# 2. A separate Python environment, so nothing else on the Mac is touched
uv venv ~/.venvs/voiceclone --python 3.12

# 3. The voice tool (mlx-audio runs models on the Apple Silicon GPU)
VIRTUAL_ENV=~/.venvs/voiceclone uv pip install mlx-audio
```

The voice model itself (3.1 GB) downloads automatically the first time you generate speech. It's stored in `~/.cache/huggingface/`. On your connection that first run took about 18 minutes; after that the model is reused.

---

## 5. Making the reference clip

From the best take, choose **10–20 seconds** where you sound most natural and the audio is cleanest. Two or three full sentences is ideal.

```bash
cd ~/Documents/marketing/voice

# Cut the clip: -ss = where it starts (seconds), -t = how long it is
ffmpeg -ss 12 -t 15 -i my-voice-energetic.m4a -ar 24000 -ac 1 ref.wav
```

Then write **exactly** what you say in that clip, word for word, into `ref.txt`. The model uses this transcript to line your voice up with the words, so it has to match.

---

## 6. Generating speech in your voice

```bash
~/.venvs/voiceclone/bin/python -m mlx_audio.tts.generate \
  --model mlx-community/Qwen3-TTS-12Hz-1.7B-Base-8bit \
  --ref_audio ~/Documents/marketing/voice/ref.wav \
  --ref_text "$(cat ~/Documents/marketing/voice/ref.txt)" \
  --text "At TECTSOFT, we build AI agents that take real work off your team's plate." \
  --lang_code en \
  --output_path ~/Documents/marketing/voice/out \
  --file_prefix line01
```

The result is saved in `~/Documents/marketing/voice/out/`.

**Tips for clean results**

- **One or two sentences per run.** Long paragraphs drift in tone.
- **Write things the way they're said:** numbers as words ("twenty"), acronyms spaced ("A G I"), the website as "tectsoft dot com".
- If a word comes out wrong, **respell it the way it sounds**. TECTSOFT can be written normally (tested). Because it's in your recording, the clone learns your pronunciation of it.
- Each run gives a slightly different reading. If one sounds off, run it again.
- Each run takes about **8 seconds** for a sentence, including loading the model (tested on your M1 Pro).

---

## 7. How it goes into the videos

You don't need to do this part. In each video project, the narration script (`scripts/voice.py`) currently calls the Kokoro AI voice for every sentence. It will call your cloned voice instead, using the same `ref.wav`. Everything else stays the same: each sentence is still fitted to the video's timing, and the music still ducks under the voice.

Any existing video can be re-voiced this way, for example "Five stages of AI".

---

## 8. If something sounds wrong

| Problem | Fix |
|---|---|
| Still sounds robotic or flat | Use a more lively 10–20 s section as `ref.wav`, or record take A again with more energy |
| Accent isn't quite yours | Try a longer reference (20 s) or a different section of the take |
| Echo or hiss in the clone | The reference has it. Re-record in a softer, quieter room |
| A word is mispronounced | Respell it phonetically in the text |
| Too fast or too slow | Add `--speed 0.95` or `--speed 1.05` |
| Odd glitches or repeats | Generate again; shorten the sentence |
| "No space left on device" | Free at least 5 GB of disk and try again |

---

## 9. Licence, privacy and safety

- **Licence:** Qwen3-TTS is released under **Apache 2.0**, so commercial use in TECTSOFT marketing is allowed. (Avoid F5-TTS and XTTS: their licences forbid commercial use.)
- **Privacy:** everything runs on your Mac. Your recordings and the generated audio stay in `~/Documents/marketing/voice/` and nothing is uploaded.
- **Keep your reference private.** Anyone with `ref.wav` could make your voice say anything. Don't post it or share it.
- **Only clone voices you have permission to use:** your own, or a teammate's with their written consent.

---

## Quick reference

| What | Where |
|---|---|
| Your recordings | `~/Documents/marketing/voice/my-voice-*.m4a` |
| Reference clip and transcript | `~/Documents/marketing/voice/ref.wav`, `ref.txt` |
| Generated lines | `~/Documents/marketing/voice/out/` |
| Tool environment | `~/.venvs/voiceclone` |
| Model download | `~/.cache/huggingface/` (3.1 GB) |
