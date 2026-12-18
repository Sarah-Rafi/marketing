"""Re-cut the "AI native" reel around the user's own recording (2026-12-10).

Their talking-head take (landscape 1620x1080, 90 s, in their own words) is the narration. The illustration footage
(assets/video/footage.mp4, the recoloured reference reel) is re-timed section by section under their sentences, and a
few sentences cut to their face, cropped to 9:16 (Instagram talking-head style). Writes:
  assets/voice/narration.wav  their voice: Demucs-isolated (room noise out), pauses over 0.25 s shortened to 0.16 s,
                              one slip and the proposal example cut, 1.2x except the closing line, light EQ + compression, -17 LUFS mono (~-14 in stereo)
  assets/video/edit.mp4       the picture edit, 1080x1920, 30 fps, silent
  assets/sfx/sweeps.wav       soft glass sweeps at two section changes and into the end card (no music bed)
  assets/captions.js          word-timed captions and the end-card time, read by index.html
Run: ~/.venvs/demucs/bin/python -I scripts/edit.py [RECORDING.mov]   (default: assets/video/recording.mov)
"""

import difflib
import json
import os
import re
import subprocess
import sys
import tempfile
import wave

import numpy as np

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
A = lambda p: os.path.join(ROOT, "assets", p)  # noqa: E731
# the take, copied in from Photo Booth ("Movie on 10-12-2026 at 6.37 pm #3"); the Photos-library copy it was first read
# from has since gone, so the project keeps its own
REC = sys.argv[1] if len(sys.argv) > 1 else A("video/recording.mov")
VOC, WORDS = A("voice/recording-vocals.wav"), A("voice/recording-words.json")
WHISPER = os.path.expanduser("~/.cache/hyperframes/whisper/models/ggml-small.en.bin")
SR, FPS = 48000, 30
SPEED = 1.2  # the take runs this much faster (the user found their natural pace slow)...
SLOW_AT = 86.75  # ...except the payoff, "using AI and actually becoming AI native", at their own pace so it lands clearly
SPEECH_END = 90.35  # last word ends ~89.85 s; the natural tail after it stays (cutting tight smeared "native")
KEEP_PAUSE = 0.12  # pauses of 0.2 s or more (measured where the clean voice is quiet) are shortened to this
CUTS = [
    (30.43, 32.05),  # "...your AI agents as a team | your manager." - a slip; the sentence ends on "team"
    (44.28, 62.81),  # the proposal example, "So for example, imagine ... everything is accurate." - cut for length
]
# beats added so the hook lands (user, 2026-12-11): (recording time, seconds of extra pause in the edit), at the
# quietest instant between the words; filled with the take's own room tone
GAPS = [(4.46, 0.6), (8.63, 0.3)]  # after "...mean you're AI native.", after "...because it has a website."
# soft words the full-take split thinned out, split again with the word lifted first (recording/stem clock):
# (window start, window end, word start, word end, dB lifted before Demucs, dB of that left on after)
RESPLIT = [(15.0, 20.5, 17.37, 18.10, 6, 3)]  # "...start with the people." - the "-ple" trails off into the room noise
END_GAP, CARD = 0.45, 4.0  # end card fades in this long after the last word, and holds this long

# The edit, in recording time: (where this shot starts, what it shows). A string is a face shot (crop name); a pair is
# the footage range played under it, sped or slowed to fit. Each shot runs until the next one starts. "low": the footage's
# own words sit where the captions go, so the captions drop lower for that shot.
EDL = [
    (0.00, "mid"),             # Just because you're using
    (1.58, (1.80, 3.45)),      # Claude doesn't necessarily mean you're AI native - the robot: no system, no agents...
    (4.49, (3.50, 6.40)),      # That's like saying a coffee shop is a tech company because it has a website
    (8.68, "tight"),           # To understand what being AI native actually means,
    (11.52, (7.45, 10.45)),    # we need to look at three different layers: people, agents and context.
    (16.20, (10.65, 12.35)),   # Let's start with the people. - "People sit at the top."
    (18.40, (12.40, 14.45)),   # So instead of doing everything yourself, - "job is no longer about actually doing"
    (20.80, (14.55, 17.45), "low"),  # your role is to define the strategy, make decisions - Strategy, Taste
    (23.85, "mid"),            # and ensure the quality of the work.
    (26.00, (17.45, 20.45)),   # You can think yourself as a manager and your AI agents as a team. - "you're the manager"
    (32.05, (20.95, 23.95)),   # Now when it comes to agents, most people - middle layer, "Agents"
    (34.98, (23.95, 26.95), "low"),  # give them a single skill and expect them to handle everything - "think that's it"
    (38.00, (26.95, 32.45)),   # but what makes them more effective is connecting multiple skills ... - the skill chain
    (62.81, (44.95, 47.95)),   # But for any of this to work efficiently, your agent needs context. - "context"
    (67.45, (47.95, 52.35)),   # You can think of context as your agent's memory ... - memory folder, read / write
    (75.25, "tight"),          # You don't even need a complicated system to get started.
    (78.50, (52.35, 54.85)),   # A few well-organized text files can be enough - the .md files
    (81.55, (54.85, 56.35)),   # and when you bring these three layers together, - the stack builds
    (84.07, "mid"),            # you start to understand the difference between simply
    (86.75, (56.40, 60.04)),   # using AI and actually becoming AI native. - "using AI", "AI native"
]
# 9:16 crops of the 1620x1080 take (w, h, x, y); the face sits around x 640-710 throughout
CROPS = {"mid": (608, 1080, 376, 0), "tight": (528, 939, 416, 24)}
GRADE = "eq=contrast=1.05:saturation=0.93,colorbalance=rs=-0.03:bs=0.02:rm=-0.02:bm=0.02"
ENC = ["-c:v", "libx264", "-preset", "medium", "-crf", "16", "-pix_fmt", "yuv420p", "-r", str(FPS), "-g", "60", "-an"]


def run(*cmd, **kw):
    return subprocess.run([str(c) for c in cmd], check=True, **kw)


def read_wav(path):
    with wave.open(path) as w:
        assert w.getsampwidth() == 2 and w.getframerate() == SR, path
        return np.frombuffer(w.readframes(w.getnframes()), "<i2").astype(np.float64).reshape(-1, w.getnchannels()) / 32768


def write_wav(path, x):
    x = x.reshape(len(x), -1)
    with wave.open(path, "wb") as w:
        w.setnchannels(x.shape[1])
        w.setsampwidth(2)
        w.setframerate(SR)
        w.writeframes((np.clip(x, -1, 1) * 32767).astype("<i2").tobytes())


# 1. their voice without the room (cached), and word timings from it (cached)
if not os.path.exists(VOC):
    with tempfile.TemporaryDirectory() as tmp:
        run("ffmpeg", "-v", "error", "-y", "-i", REC, "-vn", "-ac", "2", "-ar", "44100", "-af", "volume=14dB", f"{tmp}/rec.wav")
        run(sys.executable, "-m", "demucs", "--two-stems=vocals", "-n", "htdemucs", "-o", tmp, f"{tmp}/rec.wav")
        run("ffmpeg", "-v", "error", "-y", "-i", f"{tmp}/htdemucs/rec/vocals.wav", "-ac", "1", "-ar", SR, VOC)
# "Just because" opens the take far quieter than the rest (under mic-handling noise) and the full-take split all but
# erased it; split again on its own with the opening lifted 19 dB (x9) so Demucs hears it as voice
HEAD, HEAD_VOC = 0.95, A("voice/recording-vocals-head.wav")
if not os.path.exists(HEAD_VOC):
    with tempfile.TemporaryDirectory() as tmp:
        lift = f"volume='if(lt(t,{HEAD}),9,if(lt(t,{HEAD + 0.2}),9-8*(t-{HEAD})/0.2,1))':eval=frame"
        run("ffmpeg", "-v", "error", "-y", "-t", 3, "-i", REC, "-vn", "-ac", "2", "-ar", "44100", "-af", f"volume=14dB,{lift}", f"{tmp}/head.wav")
        run(sys.executable, "-m", "demucs", "--two-stems=vocals", "-n", "htdemucs", "-o", tmp, f"{tmp}/head.wav", capture_output=True)
        run("ffmpeg", "-v", "error", "-y", "-i", f"{tmp}/htdemucs/head/vocals.wav", "-ac", "1", "-ar", SR, HEAD_VOC)
# pauses, measured on the raw take (its room noise floor makes the threshold reliable)
err = subprocess.run(["ffmpeg", "-v", "info", "-i", REC, "-vn", "-af", "silencedetect=n=-38dB:d=0.18", "-f", "null", "-"],
                     capture_output=True, text=True).stderr
sil = []
for a, b in zip(map(float, re.findall(r"silence_start: ([\d.]+)", err)), map(float, re.findall(r"silence_end: ([\d.]+)", err))):
    if sil and a - sil[-1][1] < 0.06:
        sil[-1][1] = b
    else:
        sil.append([a, b])
# The room noise hides soft word endings, so a raw-take pause can start inside a word ("people" trails off ~0.1 s past
# where the raw take goes quiet, and shortening that pause clipped it). Each pause is narrowed to run from where the clean
# voice first goes really quiet to where it last is before the next word: word tails and onsets stay whole, a breath
# in between still goes with the pause.
_v = read_wav(VOC)[:, 0]
_fr = int(0.02 * SR)
_vdb = 20 * np.log10(np.sqrt((_v[:len(_v) // _fr * _fr].reshape(-1, _fr) ** 2).mean(1)) + 1e-9)


def quietest(a, b):
    ks = [k for k in range(int(a / 0.02), min(int(b / 0.02), len(_vdb))) if _vdb[k] < -48]
    return [max(ks[0] * 0.02, a), min((ks[-1] + 1) * 0.02, b)] if ks else [a, a]


sil = [quietest(a, b) for a, b in sil]


def transcribe(clips):
    """whisper.cpp word by word -> per clip [(text, start, end)]; one run, the model loads once."""
    run("whisper-cli", "-m", WHISPER, "-ml", "1", "-sow", "-oj", "-np", *[x for c in clips for x in ("-f", c)], capture_output=True)
    return [[(s["text"].strip(), s["offsets"]["from"] / 1000, s["offsets"]["to"] / 1000)
             for s in json.load(open(c + ".json", encoding="utf-8", errors="replace"))["transcription"] if s["text"].strip()]
            for c in clips]


if not os.path.exists(WORDS):
    # Text from one pass over the whole take; timings from short pause-to-pause clips, because whisper's long-form word
    # times drift by up to ~1 s after pauses. Words the clips heard differently sit between their matched neighbours.
    key = lambda s: re.sub(r"[^a-z0-9]", "", s.lower())  # noqa: E731
    cuts = [0.0] + [(a + b) / 2 for a, b in sil if b - a >= 0.2 and (a + b) / 2 < SPEECH_END] + [SPEECH_END]
    spans = [(a, b) for a, b in zip(cuts, cuts[1:]) if b - a > 0.3]
    with tempfile.TemporaryDirectory() as tmp:
        clips = [f"{tmp}/all.wav"] + [f"{tmp}/{i:02d}.wav" for i in range(len(spans))]
        run("ffmpeg", "-v", "error", "-y", "-i", REC, "-vn", "-ac", "1", "-ar", "16000", "-t", SPEECH_END, clips[0])
        for (a, b), c in zip(spans, clips[1:]):
            run("ffmpeg", "-v", "error", "-y", "-i", clips[0], "-ss", f"{a:.3f}", "-to", f"{b:.3f}", c)
        full, *parts = transcribe(clips)
    heard = [(key(t), a0 + s, a0 + e) for (a0, _), part in zip(spans, parts) for t, s, e in part if key(t)]
    times = [None] * len(full)
    sm = difflib.SequenceMatcher(None, [key(t) for t, _, _ in full], [h[0] for h in heard], autojunk=False)
    for blk in sm.get_matching_blocks():
        for k in range(blk.size):  # a match far from where the long pass heard the word is the wrong "and"/"to"
            if abs(heard[blk.b + k][1] - full[blk.a + k][1]) <= 1.2:
                times[blk.a + k] = heard[blk.b + k][1:]
    last = -1.0
    for k, tk in enumerate(times):  # and times only move forward
        if tk is not None and tk[0] < last:
            times[k] = None
        elif tk is not None:
            last = tk[0]
    i = 0
    while i < len(full):  # unmatched runs: spread over the gap between their neighbours, by letter count
        if times[i] is not None:
            i += 1
            continue
        j = i
        while j < len(full) and times[j] is None:
            j += 1
        hi = times[j][0] if j < len(full) else SPEECH_END
        lo = min(times[i - 1][1], hi) if i else 0.0
        n = np.cumsum([0] + [len(key(t)) + 1 for t, _, _ in full[i:j]])
        for k in range(i, j):
            times[k] = (lo + (hi - lo) * n[k - i] / n[-1], lo + (hi - lo) * n[k - i + 1] / n[-1])
        i = j
    json.dump([[t, round(a, 3), round(b, 3)] for (t, _, _), (a, b) in zip(full, times)], open(WORDS, "w"), indent=0)
words = json.load(open(WORDS))
# A word can't start in silence: where a stamp lands in (or just before) a quiet stretch of the clean voice, the word
# starts when the quiet ends, and the words after it keep their order. Fixes captions that ran ahead into a pause.
err = subprocess.run(["ffmpeg", "-v", "info", "-i", VOC, "-af", "silencedetect=n=-42dB:d=0.12", "-f", "null", "-"],
                     capture_output=True, text=True).stderr
quiet = list(zip(map(float, re.findall(r"silence_start: ([\d.]+)", err)), map(float, re.findall(r"silence_end: ([\d.]+)", err))))
prev = -1.0
for w in words:
    for q0, q1 in ([] if w[1] < HEAD + 0.2 else quiet):
        if w[1] - 0.05 <= q0 <= w[1] + 0.6 * (w[2] - w[1]) or q0 <= w[1] < q1:
            w[1] = max(w[1], q1)
    w[1] = max(w[1], prev + 0.05)
    w[2] = max(w[2], w[1] + 0.08)
    prev = w[1]

# 2. kept ranges: long pauses shortened (not the one after the last word), the cuts taken out
half = KEEP_PAUSE / 2
removed = sorted([(a + half, b - half) for a, b in sil if b - a >= 0.2 and b < SPEECH_END - 0.05] + CUTS + [(g, g) for g, _ in GAPS])  # (g, g) splits a piece there
merged = []
for a, b in removed:
    if merged and a <= merged[-1][1]:
        merged[-1][1] = max(merged[-1][1], b)
    else:
        merged.append([a, b])
kept, t = [], 0.0
for a, b in merged:
    if a > t:
        kept.append((t, min(a, SPEECH_END)))
    t = max(t, b)
kept.append((t, SPEECH_END))
kept = [(a, b) for a, b in kept if b > a]


def snap(b):
    """Move a shot change into the nearest pause, if one is close: cuts land between words."""
    if any(abs(b - c) < 1e-6 for cut in CUTS for c in cut):
        return b
    near = [(a, c) for a, c in sil if a - 0.3 <= b <= c + 0.3]
    if not near:
        return b
    a, c = min(near, key=lambda s: max(s[0] - b, 0, b - s[1]))
    return a + half if c - a >= 0.2 else (a + c) / 2


slow_at = snap(SLOW_AT)  # in the pause before "using", so the change of pace falls between pieces


def src_len(t):
    """Recording time -> seconds of audio kept before it, added pauses included (at their pre-speed-up length)."""
    return sum(min(t, b) - a for a, b in kept if t > a) + sum(d * SPEED for g, d in GAPS if t > g)


def out(t):
    """Recording time -> edit time."""
    return src_len(min(t, slow_at)) / SPEED + max(src_len(t) - src_len(slow_at), 0)


last_word = max(w[2] for w in words if w[1] < SPEECH_END)
END = out(last_word) + END_GAP
TOTAL = END + CARD
starts = [snap(shot[0]) for shot in EDL]
frames = [round(out(s) * FPS) for s in starts] + [round(TOTAL * FPS)]
assert all(b > a for a, b in zip(frames, frames[1:])), "a shot has no frames"

# 3. the voice
x = read_wav(VOC)[:, 0]
head = read_wav(HEAD_VOC)[:, 0]
n0, n1 = int(HEAD * SR), int((HEAD + 0.2) * SR)
undo = np.concatenate([np.full(n0, 4 / 9), np.linspace(4 / 9, 1, n1 - n0)])  # x9 in, x4 kept: the opening sits with the rest
opening = head[:n1] * undo
k = int(0.02 * SR)  # a short crossfade into the full-take stem
opening[-k:] = opening[-k:] * np.linspace(1, 0, k) + x[n1 - k:n1] * np.linspace(0, 1, k)
x[:n1] = opening
for i, (w0, w1, l0, l1, lift, keep) in enumerate(RESPLIT):
    path = A(f"voice/recording-vocals-resplit{i}.wav")
    t = np.arange(int((w1 - w0) * SR)) / SR + w0
    curve = lambda db: 10 ** (db * np.clip(np.minimum((t - l0 + 0.1) / 0.1, (l1 + 0.1 - t) / 0.1), 0, 1) / 20)  # noqa: E731
    if not os.path.exists(path):
        with tempfile.TemporaryDirectory() as tmp:
            # decoded whole, then sliced by sample: the take's audio starts 78 ms into the file, and seeking shifts it
            run("ffmpeg", "-v", "error", "-y", "-i", REC, "-vn", "-ac", "1", "-ar", SR, "-af", "volume=14dB", f"{tmp}/all.wav")
            win = read_wav(f"{tmp}/all.wav")[int(w0 * SR):int(w0 * SR) + len(t), 0] * curve(lift)
            write_wav(f"{tmp}/w.wav", np.stack([win, win], 1))
            run("ffmpeg", "-v", "error", "-y", "-i", f"{tmp}/w.wav", "-ar", "44100", f"{tmp}/w44.wav")
            run(sys.executable, "-m", "demucs", "--two-stems=vocals", "-n", "htdemucs", "--shifts", "4", "-o", tmp, f"{tmp}/w44.wav",
                capture_output=True)
            run("ffmpeg", "-v", "error", "-y", "-i", f"{tmp}/htdemucs/w44/vocals.wav", "-ac", "1", "-ar", SR, path)
    y = read_wav(path)[:len(t), 0] / curve(lift) * curve(keep)
    s0, s1 = int((l0 - 0.15 - w0) * SR), int((l1 + 0.15 - w0) * SR)  # spliced a little wider than the word
    seg, k = y[s0:s1], int(0.03 * SR)
    seg[:k] = seg[:k] * np.linspace(0, 1, k) + x[int(w0 * SR) + s0:int(w0 * SR) + s0 + k] * np.linspace(1, 0, k)
    seg[-k:] = seg[-k:] * np.linspace(1, 0, k) + x[int(w0 * SR) + s1 - k:int(w0 * SR) + s1] * np.linspace(0, 1, k)
    x[int(w0 * SR) + s0:int(w0 * SR) + s1] = seg
fade = int(0.006 * SR)
ramp = np.linspace(0, 1, fade)
tone = x[int(8.16 * SR):int(8.58 * SR)]  # room tone: the quiet after "website."
pieces = sorted([(a, 1, x[int(a * SR):int(b * SR)].copy()) for a, b in kept]
                + [(g, 0, np.resize(tone, int(d * SPEED * SR))) for g, d in GAPS])  # a pause goes before the piece it opens
pieces = [(a, p) for a, _, p in pieces]
for _, p in pieces:
    p[:fade] *= ramp
    p[-fade:] *= ramp[::-1]
# Demucs already took the room out, so no extra denoiser; gentle compression and a fixed gain (no riding loudness levels)
VOICE = ",".join(["highpass=f=80", "equalizer=f=250:t=q:w=1:g=-2", "equalizer=f=3500:t=q:w=1.2:g=2",
                  "deesser=i=0.25", "acompressor=threshold=-20dB:ratio=2.5:attack=10:release=150:makeup=1.5"])
with tempfile.TemporaryDirectory() as tmp:
    write_wav(f"{tmp}/fast.wav", np.concatenate([p for a, p in pieces if a < slow_at]))
    run("ffmpeg", "-v", "error", "-y", "-i", f"{tmp}/fast.wav", "-af", f"atempo={SPEED}", f"{tmp}/fast2.wav")
    joined = np.concatenate([read_wav(f"{tmp}/fast2.wav")[:, 0]] + [p for a, p in pieces if a >= slow_at])
    write_wav(f"{tmp}/joined.wav", joined)
    run("ffmpeg", "-v", "error", "-y", "-i", f"{tmp}/joined.wav", "-af", VOICE, f"{tmp}/eq.wav")
    lufs = float(re.findall(r"I:\s+(-?[\d.]+) LUFS", subprocess.run(
        ["ffmpeg", "-v", "info", "-i", f"{tmp}/eq.wav", "-af", "ebur128", "-f", "null", "-"], capture_output=True, text=True).stderr)[-1])
    run("ffmpeg", "-v", "error", "-y", "-i", f"{tmp}/eq.wav", "-af", f"volume={-17 - lufs:.2f}dB,alimiter=limit=0.89:level=false",
        "-ar", SR, "-ac", "1", A("voice/narration.wav"))

# 4. the picture: one file per shot, then joined without re-encoding
# The take's audio starts 0.078 s into the file (its own start_time), and all the times here are on the audio's clock;
# face shots read the picture that far later so the lips stay in sync.
AV = float(subprocess.check_output(["ffprobe", "-v", "error", "-select_streams", "a:0", "-show_entries", "stream=start_time",
                                    "-of", "csv=p=0", REC]))
rec_fps = 30
with tempfile.TemporaryDirectory() as tmp:
    names = []
    for i, ((_, what, *_), s, e) in enumerate(zip(EDL, starts, starts[1:] + [SPEECH_END])):
        n, name = frames[i + 1] - frames[i], f"{tmp}/{i:02d}.mp4"
        hold = f"tpad=stop_mode=clone:stop={n},trim=end_frame={n},setpts=PTS-STARTPTS"
        if isinstance(what, str):  # face: the same kept pieces as the voice, so the lips stay in sync
            parts = [(max(a, s), min(b, e)) for a, b in kept if min(b, e) > max(a, s)]
            assert not any(s < g < e for g, _ in GAPS), "an added pause would freeze their face mid-shot"
            ins = [arg for a, b in parts for arg in ("-ss", f"{a + AV:.3f}", "-t", f"{b - a:.3f}", "-i", REC)]
            w, h, cx, cy = CROPS[what]
            fc = "".join(f"[{k}:v]setpts=(PTS-STARTPTS)/{SPEED if a < slow_at else 1}[p{k}];" for k, (a, _) in enumerate(parts))
            fc += "".join(f"[p{k}]" for k in range(len(parts))) + f"concat=n={len(parts)}:v=1:a=0,"
            fc += f"crop={w}:{h}:{cx}:{cy},scale=1080:1920:flags=lanczos,{GRADE},unsharp=5:5:0.5,fps={FPS},{hold}[v]"
            run("ffmpeg", "-v", "error", "-y", *ins, "-filter_complex", fc, "-map", "[v]", *ENC, name)
            label = f"face {what}"
        else:
            f0, f1 = what
            dur = (frames[i + 1] - frames[i]) / FPS if i + 1 < len(EDL) else out(last_word) - out(s)
            rate = (f1 - f0) / dur
            run("ffmpeg", "-v", "error", "-y", "-ss", f"{f0:.3f}", "-t", f"{f1 - f0:.3f}", "-i", A("video/footage.mp4"),
                "-vf", f"setpts=(PTS-STARTPTS)/{rate:.4f},fps={FPS},{hold}", *ENC, name)
            label = f"footage {f0:5.2f}-{f1:5.2f} x{rate:.2f}"
        names.append(name)
        print(f"{i:02d} rec {s:6.2f}  edit {frames[i] / FPS:6.2f}-{frames[i + 1] / FPS:6.2f}  {label}")
    with open(f"{tmp}/list.txt", "w") as f:
        f.writelines(f"file '{p}'\n" for p in names)
    run("ffmpeg", "-v", "error", "-y", "-f", "concat", "-safe", "0", "-i", f"{tmp}/list.txt", "-c", "copy",
        "-movflags", "+faststart", A("video/edit.mp4"))

# 5. sound: only the house glass sweeps. No music bed: the reference's (a Demucs split) still carried a ghost of its
# narrator under the speaker's voice, and the user asked for it gone (2026-12-10)
rng = np.random.default_rng(7)


def fft_filter(x, lo=None, hi=None, slope=6.0):
    f = np.fft.rfftfreq(len(x), 1 / SR)
    g = np.ones_like(f)
    if lo:
        g *= 1 / (1 + (lo / np.maximum(f, 1)) ** slope)
    if hi:
        g *= 1 / (1 + (f / hi) ** slope)
    return np.fft.irfft(np.fft.rfft(x) * g, len(x))


def glass_sweep(dur=0.7, amp=0.09):
    """The house transition sound (as in scripts/sfx.py): band-passed air sweeping up, faint shimmer."""
    n = int(dur * SR)
    t = np.arange(n) / SR
    p = t / dur
    noise = rng.standard_normal(n)
    bands = [fft_filter(noise, lo=lo, hi=hi, slope=8) for lo, hi in ((1800, 3500), (3500, 6500), (6500, 11000))]
    wts = [np.clip(1 - abs(p * 2 - k), 0, 1) for k in range(3)]
    air = sum(wk * bk for wk, bk in zip(wts, bands))
    ph = 2 * np.pi * np.cumsum(2600 + 2200 * p) / SR
    shimmer = 0.06 * (np.sin(ph) + 0.5 * np.sin(1.5 * ph + 1.3))
    return amp * (air / (np.std(air) + 1e-9) * 0.25 + shimmer) * np.sin(np.pi * t / dur) ** 2


sweeps = np.zeros((int(TOTAL * SR), 2))
# soft into "agents" and "context" (starting on the cut, not over the word before it), fuller into the end card
for at, amp in ((out(32.05), 0.05), (out(62.81), 0.05), (END, 0.09)):
    g = glass_sweep(amp=amp)
    s = max(int(at * SR), 0)
    sweeps[s:s + len(g)] += g[:len(sweeps) - s, None]
write_wav(A("sfx/sweeps.wav"), sweeps)

# 6. captions: their words on the edit's clock, a few words at a time. Not shown since 2026-12-11 (the user had them
#    removed); index.html only reads window.EDIT from this file, the caption data stays for if they come back
FIX = {"cloud": "Claude", "means": "mean", "bail": "well"}


def spoken(c0, c1):
    """The speech inside a cut: from the end of the pause it starts in to the start of the pause it ends in (word times
    near a pause are rough, so judging a word by the cut's own edges drops the "next." / "But" either side of it)."""
    for a, b in sil:
        if a <= c0 <= b:
            c0 = b
        if a <= c1 <= b:
            c1 = a
    return c0, c1



ws = []
for text, a, b in words:
    if a >= SPEECH_END or any(c0 <= (a + b) / 2 < c1 for c0, c1 in (spoken(*c) for c in CUTS)):
        continue
    key = re.sub(r"[^a-z]", "", text.lower())
    if key in FIX and (key != "means" or ws and ws[-1][0].lower().startswith("necessarily")):
        text = re.sub(key, FIX[key], text, flags=re.I)
    if ws and ws[-1][0].lower() == "well" and key == "organized":
        ws[-1][0] = "well-" + text
        continue
    ws.append([text, round(out(a), 3), round(out(b), 3)])
chunks, cur = [], []
for i, w in enumerate(ws):
    cur.append(w)
    nxt = ws[i + 1] if i + 1 < len(ws) else None
    sentence = re.search(r"[.?!]$", w[0]) or nxt and nxt[0][:1].isupper() and nxt[0] not in ("AI", "I", "Claude")
    soft = re.search(r"[,:;]$", w[0]) or nxt and nxt[1] - w[2] > 0.15  # a comma or a pause: break if the line has some words
    clause = nxt and nxt[0].lower() in ("that's", "we", "but", "then", "which", "most", "between", "your")
    full_line = nxt and len(" ".join(c[0] for c in cur + [nxt])) > 28
    brk = (not nxt or sentence or len(cur) >= 5 or full_line or soft and len(cur) >= 3
           or clause and len(cur) >= 2)
    if brk and nxt and not sentence and len(cur) < 7 and (w[0] in ("AI", "a", "an", "the", "of", "to", "is", "be")):
        brk = False  # don't leave "the" / "AI" hanging at the end of a line
    if brk:
        end = min(nxt[1], w[2] + 0.6) if nxt else w[2] + 0.5
        chunks.append([cur[0][1], round(end, 3), [[re.sub(r"[.,:;]+$", "", c[0]), c[1]] for c in cur]])
        cur = []
with open(A("captions.js"), "w") as f:
    f.write("// Written by scripts/edit.py: the edit's timing and the caption words (text, start s).\n")
    f.write(f"window.EDIT = {{ end: {END:.3f}, total: {TOTAL:.3f} }};\n")
    f.write("window.CAPTIONS = " + json.dumps(chunks, separators=(",", ":")) + ";\n")
    low = [[frames[i] / FPS, frames[i + 1] / FPS] for i, shot in enumerate(EDL) if shot[2:] == ("low",)]
    f.write(f"window.CAP_LOW = {json.dumps(low)};\n")

# 7. the composition's clip lengths follow the edit
html = open(os.path.join(ROOT, "index.html")).read()
with wave.open(A("voice/narration.wav")) as w:
    VO = w.getnframes() / w.getframerate()
for el, start, dur in (("root", 0, TOTAL), ("cut", 0, TOTAL), ("end", END, CARD), ("vo", 0, VO),
                       ("sweeps", 0, TOTAL)):
    html, n = re.subn(rf'(id="{el}"[^>]*? data-start=")[\d.]+(" data-duration=")[\d.]+', rf"\g<1>{start:.3f}\g<2>{dur:.3f}", html)
    assert n == 1, el
open(os.path.join(ROOT, "index.html"), "w").write(html)
print(f"speech {out(last_word):.2f} s, end card {END:.2f} s, total {TOTAL:.2f} s, {len(chunks)} caption chunks")
