"""Edits the user's own talking-head take into the film, then writes the voice, the footage, an original score and the sound effects.

Audio is the clock. assets/talk/raw.mov (the user's recording) is transcribed with whisper, and her voice is isolated
from the room with Demucs. The delivery is re-paced the way someone explaining would speak: a pause after every sentence
and clause, mid-phrase hesitations closed. On camera a pause only ever runs a little slower (never a jump cut or a
frozen face); held frames and cuts happen while an illustration covers her. The one line whisper could not make out
("Although ChatGPT ...") is re-said in her cloned voice over the chart (scripts/clone_line.py). For a shorter cut the
Singapore/US sentence is dropped and the whole edit plays 25 % quicker. Every cut, caption and in-scene cue lands on the
spoken words; T, the caption groups, each scene's timing and the film length are written back into index.html.
Writes assets/talk/talk.mp4 (cropped, muted), assets/voice/narration.wav (her voice, re-paced and toned),
assets/music/score.wav, assets/sfx/sfx.wav and ../../TectSoft_AI_Apps_2026_Captions.srt.
Run:  ~/.venvs/voiceclone/bin/python scripts/score.py      (numpy only; any python with numpy works)
Sound helpers adapted from tectsoft-app-idea/scripts/score.py (glass sweep = the user's preferred transition sound).
"""

import json
import math
import os
import re
import subprocess
import tempfile
import wave

import numpy as np

SR = 48000
FPS = 30
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RAW = os.path.join(ROOT, "assets/talk/raw.mov")
WHISPER_MODEL = os.path.expanduser("~/.cache/hyperframes/whisper/models/ggml-small.en.bin")
rng = np.random.default_rng(20261210)
TMP = tempfile.mkdtemp()


def ff(*args):
    subprocess.run(["ffmpeg", "-v", "error", "-y", *args], check=True)


def read_wav(path, rate):
    with wave.open(path) as w:
        assert w.getsampwidth() == 2 and w.getframerate() == rate, path
        return np.frombuffer(w.readframes(w.getnframes()), "<i2").astype(np.float64).reshape(-1, w.getnchannels()).mean(axis=1) / 32768


def write(path, x, peak_db=None):
    """peak_db=None writes the signal at its own level (the voice is loudness-normalised separately)."""
    assert np.isfinite(x).all()
    if peak_db is not None:
        x = x / (np.max(np.abs(x)) + 1e-9) * 10 ** (peak_db / 20)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    ch = 1 if x.ndim == 1 else 2
    with wave.open(path, "wb") as w:
        w.setnchannels(ch)
        w.setsampwidth(2)
        w.setframerate(SR)
        w.writeframes((np.clip(x.T if ch == 2 else x, -1, 1) * 32767).astype("<i2").tobytes())
    print("wrote", path)


# the audio stream starts 64 ms after the video: pad it to t=0 so wav time == footage time
ALIGN = "aresample=async=1:first_pts=0"
snap = lambda t: int(round(t * FPS))  # seconds -> frame; every edit sits on a frame, so picture and voice stay locked
SPF = SR // FPS  # audio samples per video frame

# ---------- words (whisper) and pauses (energy) in raw footage time ----------
# The script she read, as a decoding hint: whisper then spells "a16z", "ChatGPT", "write code" right (her accent made it
# hear "the charge equity", "try it"). DTW token times (flash attention off) do not drift the way segment times do;
# they sit ~0.25 s into each word (measured against the pauses' ends), so a word starts at t_dtw - 0.25.
SCRIPT = (
    "If you're building an AI app in 2026, you need to watch this. I recently came across an interesting article from a16z that shows how quickly "
    "the AI market is evolving in 2026. They ranked the top 100 AI apps based on what people actually use. Surprisingly, Singapore ranks at the "
    "top in AI usage per person, while the US ranks 20th. People are no longer using AI just for conversations. They're using it to create "
    "content, write code, and turn their ideas into actual products. Although ChatGPT remains the most popular AI application, other AI platforms "
    "are quickly gaining popularity. We're also seeing a shift in how people use AI for creative purposes. Beyond generating images, they're now "
    "creating videos, voiceovers, and even music. Another major development is the rise of AI agents. Instead of just answering questions, they "
    "can actually perform tasks for you. So, if you're planning to build an AI app, here are four questions you should ask yourself before getting started."
)
DTW_LAG = 0.25


def dtw_words(wav16, prompt):
    """[(text, t_dtw)] per word; a token without a leading space continues the word before it."""
    out = os.path.join(TMP, "words")
    hint = ["--prompt", prompt] if prompt else []
    subprocess.run(["whisper-cli", "-m", WHISPER_MODEL, "-f", wav16, "-dtw", "small.en", "-nfa", *hint, "-ojf", "-of", out, "-np"], check=True, capture_output=True)  # fmt: skip
    toks = []
    for seg in json.load(open(out + ".json"))["transcription"]:
        for tk in seg["tokens"]:
            if tk["text"].startswith("[_"):
                continue
            if tk["text"].startswith(" ") or not toks:
                toks.append([tk["text"].strip(), tk["t_dtw"] / 100])
            else:
                toks[-1][0] += tk["text"]
    assert toks and all(t >= 0 for _, t in toks), "whisper returned no DTW word times"
    return toks


key_of = lambda text: re.sub(r"[^a-z0-9]", "", text.lower())
w16 = os.path.join(TMP, "w16.wav")
ff("-i", RAW, "-vn", "-ac", "1", "-ar", "16000", "-af", ALIGN, w16)
toks = dtw_words(w16, SCRIPT)
assert len(toks) > 150
WORDS = []  # (key, text, start, end) in raw footage seconds
for k, (text, t) in enumerate(toks):
    start = max(t - DTW_LAG, WORDS[-1][2] + 0.05 if WORDS else 0.0)
    end = toks[k + 1][1] - DTW_LAG if k + 1 < len(toks) else t + 0.4
    WORDS.append((key_of(text), text, start, max(end, start + 0.05)))

x16 = read_wav(w16, 16000)
H = 320  # 20 ms frames
n = len(x16) // H
env = 20 * np.log10(np.sqrt((x16[: n * H].reshape(n, H) ** 2).mean(axis=1)) + 1e-9)
low = env < np.percentile(env, 10) + 6  # room tone sits ~15 dB under the voice
GAPS, i = [], 0
while i < n:
    j = i
    while j < n and low[j]:
        j += 1
    if j - i >= 7:
        GAPS.append((i * 0.02, j * 0.02))
    i = max(j, i + 1)
loud = np.flatnonzero(~low)
onset, offset = loud[0] * 0.02, (loud[-1] + 1) * 0.02


def w(word, nth=0):
    hits = [k for k, (key, *_rest) in enumerate(WORDS) if key == word]
    assert len(hits) > nth, f"whisper did not hear {word!r} x{nth + 1}"
    return hits[nth]


# the face is on screen from its first word until the word that cuts away to an illustration
FACE_WORDS = [
    (0, w("from")),  # "If you're building an AI app in 2026, you need to watch this. So I recently came across an interesting article" | from a16z
    (w("people", 1), w("theyre")),  # "People are no longer using AI for conversations," | they are using it to create...
    (w("were"), w("beyond")),  # "We are also seeing a shift in how people use AI for creative purposes" | beyond generating images
    (w("another"), w("instead")),  # "Another major development is the rise of AI agents." | Instead of just answering...
    (w("so", 1), w("here")),  # "So if you're planning to build an AI app," | here are the 4 questions
]

# ---------- her voice, isolated from the room by Demucs (no "underwater" denoise artefacts); cached, it is the slow step ----------
VOC = os.path.join(ROOT, "assets/talk/voice-isolated.wav")
if not os.path.exists(VOC):
    raw44 = os.path.join(TMP, "raw44.wav")
    ff("-i", RAW, "-vn", "-ac", "1", "-ar", "44100", "-af", ALIGN, raw44)
    subprocess.run([os.path.expanduser("~/.venvs/demucs/bin/demucs"), "-n", "htdemucs", "--two-stems", "vocals", "-o", TMP, raw44], check=True, capture_output=True)  # fmt: skip
    ff("-i", os.path.join(TMP, "htdemucs/raw44/vocals.wav"), "-ac", "1", "-ar", str(SR), VOC)
vox = read_wav(VOC, SR)

# ---------- the delivery: the user asked to sound like someone explaining, not reading - pauses where a teacher takes them ----------
PAUSE = {".": 0.5, "?": 0.5, ",": 0.25}  # after a sentence / a clause
HESITATION = 0.1  # a mid-phrase gap of 0.15 s or more closes to this (keeps the phrase flowing)
# (word, nth time it is said) -> pause after it; None leaves it as spoken
OVERRIDE = {("a16z", 0): None, ("this", 0): 0.45, ("so", 0): None, ("so", 1): None, ("videos", 0): 0.2, ("voiceovers", 0): 0.2}
# "Although ChatGPT remains ..." is re-said in her cloned voice (scripts/clone_line.py): whisper heard "charge apity" for
# ChatGPT. It plays over the subscriber chart, so there are no lips to match.
PATCH = (w("although"), w("well", 0))
CLONE = os.path.join(ROOT, "assets/voice/clone/chatgpt-line.wav")
# For a shorter cut (the user's ask) the least app-related point goes: "...actually use, | and surprisingly, Singapore ranks
# at the top in AI usage per person, while US ranks at the 20th. | People are no longer..." (and its map scene).
CUT = (w("use"), w("people", 1))
SPEED = 1.25  # and everything plays 25 % quicker (the user found 1.05, then 1.15 slow): her voice through atempo (pitch kept), the picture by dropping frames

occ, seen = [], {}
for key, *_r in WORDS:
    occ.append(seen.get(key, 0))
    seen[key] = occ[-1] + 1


def kind_of(i):
    """Where the boundary after word i sits: entering / leaving / inside a face stretch, or between illustrations."""
    for f, c in FACE_WORDS:
        if i + 1 == f:
            return "entry"
        if i + 1 == c:
            return "exit"
        if f <= i and i + 1 < c:
            return "inside"
    return "free"


VALLEYS = []  # opened pauses: (word before, raw time, level dB) - each should sit in a silence (< -42 dB)
skip = lambda i: PATCH[0] <= i < PATCH[1] or CUT[0] < i < CUT[1]  # inside the re-said line / the dropped sentence
TARGET = {}
for i in range(len(WORDS) - 1):
    t = OVERRIDE.get((WORDS[i][0], occ[i]), PAUSE.get(WORDS[i][1][-1], HESITATION))
    if not skip(i) and t is not None:
        TARGET[i] = t


def longest(lo, hi, after, before=1e9):
    c = [g for g in GAPS if lo < g[0] < hi and g[0] >= after and g[1] <= min(before, offset)]  # never the silence after her last word
    return max(c, key=lambda g: g[1] - g[0]) if c else None


# 1. sentence and clause ends first, in order: each claims the longest silence around it. (Whisper can place the word
#    before a long pause up to 0.7 s late - it put "products" after its own pause - so the window reaches back 0.4 s.)
last_end, GAP = 0.0, {}
for i in sorted(TARGET):
    if WORDS[i][1][-1] not in PAUSE:
        continue
    g = longest(WORDS[i][2] - 0.4, WORDS[i + 1][2] + 0.3, last_end)
    if i == CUT[0]:  # the dropped sentence: from the silence after "use" to the silence before "People"
        g2 = longest(WORDS[CUT[1] - 1][2] - 0.4, WORDS[CUT[1]][2] + 0.3, last_end)
        CUT_GAPS = (g, g2)
        g = (g[0], g2[1])
    if g is None:  # no silence at a sentence/clause end: open one at the quietest point before the next word
        # whisper's start can be early or late by ~0.15 s: search both sides, or the pause lands before a word's last sound
        lo_ = int((WORDS[i + 1][2] - 0.15) / 0.02)
        v = max((lo_ + int(np.argmin(env[lo_ : lo_ + 18]))) * 0.02, last_end)
        VALLEYS.append((WORDS[i][1], round(v, 2), round(float(env[int(v / 0.02)]), 1)))
        g = (v, v)
    GAP[i] = g
    last_end = g[1]
# 2. then mid-phrase hesitations, only in the silences left between them, and never on camera (that would be a jump cut)
for i in sorted(TARGET):
    if i in GAP or kind_of(i) == "inside":
        continue
    after = max([GAP[j][1] for j in GAP if j < i], default=0.0)
    before = min([GAP[j][0] for j in GAP if j > i], default=1e9)
    g = longest(WORDS[i][2] + 0.1, WORDS[i + 1][2] + 0.2, after, before)
    if g and g[1] - g[0] >= 0.15:
        GAP[i] = g
BOUNDS = {}  # word index -> (gap start frame, gap end frame, target frames, kind)
for i in sorted(GAP):
    k = "patch-in" if i == PATCH[0] - 1 else kind_of(CUT[1] - 1 if i == CUT[0] else i)
    BOUNDS[i] = (snap(GAP[i][0]), snap(GAP[i][1]), round(TARGET[i] * FPS), k)
assert all(BOUNDS[a][1] <= BOUNDS[b][0] for a, b in zip(sorted(BOUNDS), sorted(BOUNDS)[1:])), "pauses out of order"

fade = np.linspace(0, 1, int(0.006 * SR))


def clip(A, B):
    """Her isolated voice for raw frames [A, B), faded at both ends so no edit clicks."""
    seg = vox[A * SPF : B * SPF].copy()
    seg = np.concatenate([seg, np.zeros((B - A) * SPF - len(seg))])
    if len(seg) > 2 * len(fade):
        seg[: len(fade)] *= fade
        seg[-len(fade) :] *= fade[::-1]
    return seg


SRC, AUD, MAP = [], [], []  # output frame -> source frame; audio per piece; (raw a, raw b, film a, film b) in frames
SEAMF, PIECES = {}, []


def emit(src, aud, maps):
    assert len(aud) == len(src) * SPF, (len(aud), len(src))
    SRC.extend(src)
    AUD.append(aud)
    MAP.extend(maps)


def fit(x, frames):
    return np.concatenate([x, np.zeros(max(0, frames * SPF - len(x)))])[: frames * SPF]


def retimed(A, B, aud):
    """A stretch whose picture is off screen (the re-said line): source frames spread over the new length."""
    out, o = len(aud) // SPF, len(SRC)
    emit([A + j * (B - A) // out for j in range(out)], aud, [(A, B, o, o + out)])
    return o, out


TRIM = "silenceremove=start_periods=1:start_threshold=-45dB,areverse,silenceremove=start_periods=1:start_threshold=-45dB,areverse"
cursor, head, tail = 0, snap(max(0.0, onset - 0.12)), snap(offset + 0.3)
cursor = head
for i in sorted(BOUNDS):
    A, B, Tf, k = BOUNDS[i]
    o = len(SRC)
    if i == PATCH[1]:  # everything from the pause before "Although" to this pause is the re-said line
        p = os.path.join(TMP, "clone.wav")
        ff("-i", CLONE, "-af", TRIM, "-ar", str(SR), "-ac", "1", p)
        c = read_wav(p, SR)
        vr = lambda x: np.sqrt(np.mean(x[np.abs(x) > 0.1 * np.abs(x).max()] ** 2))  # level of the voiced part
        c = c * vr(vox[cursor * SPF : A * SPF]) / vr(c)
        PATCH_AT = retimed(cursor, A, fit(c, math.ceil(len(c) / SPF)))
    else:
        emit(list(range(cursor, A)), clip(cursor, A), [(cursor, A, o, o + A - cursor)])
    o, G = len(SRC), B - A
    if k == "inside":
        Tf = max(Tf, G)  # never shorten a pause on camera
    if k == "inside" and G >= 3 and Tf <= 2.5 * G:  # on camera: let her real pause run a little slower instead of freezing it
        L1 = G // 2
        emit([A + j * G // Tf for j in range(Tf)], np.concatenate([clip(A, A + L1), np.zeros((Tf - G) * SPF), clip(A + L1, B)]), [(A, B, o, o + Tf)])
        PIECES.append((i, "slow", G, Tf))
    elif i == CUT[0]:  # the dropped sentence: her pause after "use", a held frame (off screen), her pause before "People"
        G1, G2 = snap(CUT_GAPS[0][1]) - A, B - snap(CUT_GAPS[1][0])
        L2 = min(4, G2, Tf)
        L1 = min(G1, Tf - L2)  # never past the first pause: her "and surprisingly..." stays out
        F = Tf - L1 - L2
        src = list(range(A, A + L1)) + [A + L1 - 1] * F + list(range(B - L2, B))
        emit(src, np.concatenate([clip(A, A + L1), np.zeros(F * SPF), clip(B - L2, B)]), [(A, A + L1, o, o + L1), (A + L1, B - L2, o + L1, o + L1 + F), (B - L2, B, o + L1 + F, o + Tf)])
        SEAMF[i] = o + L1 + F
        PIECES.append((i, "cut", G, Tf))
    else:
        keep = min(G, Tf)  # real pause frames kept; the rest of a longer pause is a held frame (off screen at a cut)
        L1 = {"exit": min(5, keep), "entry": keep - min(4, keep), "patch-in": keep}.get(k, keep // 2)  # patch-in: none of her next word leaks in
        L2, F = keep - L1, Tf - keep
        hold = min(A + L1, max(B - 1, A))
        src = list(range(A, A + L1)) + [hold] * F + list(range(B - L2, B))
        emit(src, np.concatenate([clip(A, A + L1), np.zeros(F * SPF), clip(B - L2, B)]), [(A, A + L1, o, o + L1), (A + L1, B - L2, o + L1, o + L1 + F), (B - L2, B, o + L1 + F, o + Tf)])
        SEAMF[i] = o + L1 + {"exit": 0, "entry": F}.get(k, F // 2)  # leave right after her last word / arrive just before her first
        PIECES.append((i, k, G, Tf))
    cursor = B
o = len(SRC)
emit(list(range(cursor, tail)), clip(cursor, tail), [(cursor, tail, o, o + tail - cursor)])
assert all(b >= a for a, b in zip(SRC, SRC[1:])), "source frames must run forward"
# quicker: voice through atempo, picture resampled (output frame n shows frame n * SPEED of the 1x edit)
v1, v2 = os.path.join(TMP, "v1.wav"), os.path.join(TMP, "v2.wav")
write(v1, np.concatenate(AUD))
ff("-i", v1, "-af", f"atempo={SPEED}", "-ar", str(SR), v2)
TOTAL = round(len(SRC) / SPEED)
SRC = [SRC[min(int(n * SPEED), len(SRC) - 1)] for n in range(TOTAL)]
VOICE = fit(read_wav(v2, SR), TOTAL)
TALK = round(TOTAL / FPS, 3)
assert all(b >= a for a, b in zip(SRC, SRC[1:])), "source frames must run forward"


def E(t):
    """Raw footage seconds -> film seconds."""
    f = t * FPS
    for ra, rb, fa, fb in MAP:
        if ra <= f < rb:
            return (fa + (f - ra) * (fb - fa) / (rb - ra)) / FPS / SPEED
        if f < ra:
            return fa / FPS / SPEED
    return TOTAL / FPS


def start_of(i):
    """Film time a word starts; whisper often starts a word inside the pause before it, so push it to the pause's end."""
    t = WORDS[i][2]
    for a, b in GAPS:
        if a <= t < b:
            t = b
            break
    return E(t)


def seam_at(i):
    """Film time of the cut onto word i: inside the pause before it, placed by who is on screen on either side."""
    return SEAMF[i - 1] / FPS / SPEED if i - 1 in SEAMF else E(WORDS[i][2]) - 0.08


# the re-said line's own word times (it has its own timing, not hers)
c16 = os.path.join(TMP, "c16.wav")
ff("-i", CLONE, "-af", TRIM, "-ar", "16000", "-ac", "1", c16)
ctoks = dtw_words(c16, None)  # no hint: given its own sentence as a hint, whisper hallucinates; unhinted it hears "chat GPT"
clone_at = lambda word: (PATCH_AT[0] / FPS + max(0.0, next(t for x, t in ctoks if key_of(x) == word) - DTW_LAG)) / SPEED

SEAM_WORDS = dict(art=w("from"), rank=w("they"), f3=FACE_WORDS[1][0], uses=FACE_WORDS[1][1], lead=w("although"), f4=FACE_WORDS[2][0], create=FACE_WORDS[2][1], f5=FACE_WORDS[3][0], doing=FACE_WORDS[3][1], f6=FACE_WORDS[4][0], ask=FACE_WORDS[4][1])
T = {k: seam_at(i) for k, i in SEAM_WORDS.items()}
TASK_GAP = 0.3  # agent tasks tick one after another after the click
TICK_GAP, TICK_READ = 0.5, 0.35  # a question arrives every TICK_GAP s and is ticked TICK_READ s later
T.update(
    chart=start_of(w("shows")),
    burst=start_of(w("create")) - 0.15,
    w_code=start_of(w("write")),
    w_done=start_of(w("turn")),
    w_gpt=clone_at("chat"),
    w_pop=clone_at("popular"),
    w_other=clone_at("other"),
    w_video=start_of(w("videos")),
    w_voice=start_of(w("voiceovers")),
    w_music=start_of(w("music")),
    w_answer=start_of(w("answering")),
    w_doing=start_of(w("actually", 1)),  # the cursor clicks "Do it for me" on "they can actually perform..."
    task_gap=TASK_GAP,
    ticks=start_of(w("four")),
    tick_gap=TICK_GAP,
    tick_read=TICK_READ,
    z_watch=start_of(w("watch")),
    z_so=start_of(w("so")),
    z_longer=start_of(w("longer")),
    z_shift=start_of(w("shift")),
    z_agents=start_of(w("agents")),
    z_build=start_of(w("build")),
)
T["w_create"] = max(start_of(w("content")), T["burst"] + 0.6)
T["resolve"] = T["ticks"] + 3 * TICK_GAP + TICK_READ  # the last tick: the music resolves on it
T["dur"] = DUR = round(max(T["resolve"] + 2.2, TALK + 1.0), 2)  # the checklist is the last frame
T = {k: round(v, 2) for k, v in T.items()}
DUR = T["dur"]
ORDER = ["art", "rank", "f3", "uses", "lead", "f4", "create", "f5", "doing", "f6", "ask", "resolve", "dur"]
assert [T[k] for k in ORDER] == sorted(T[k] for k in ORDER), T
assert T["art"] < T["chart"] < T["rank"], T
assert T["uses"] < T["burst"] < T["w_create"] < T["w_code"] < T["w_done"] < T["lead"] < T["w_gpt"] < T["w_pop"] < T["w_other"] < T["f4"], T
assert T["create"] < T["w_video"] < T["w_voice"] < T["w_music"] < T["f5"] and T["doing"] < T["w_answer"] < T["w_doing"] < T["f6"] < T["ask"] <= T["ticks"], T
assert T["w_doing"] - T["doing"] > 1.2, "the chat needs time to show its answer before the click"
assert T["f6"] - (T["w_doing"] + 3 * TASK_GAP + 0.35) > 0.5, "the last agent task needs a beat on screen"
FACES = [(0.0, T["art"]), (T["f3"], T["uses"]), (T["f4"], T["create"]), (T["f5"], T["doing"]), (T["f6"], T["ask"])]
src = np.array(SRC)
for a, b in FACES:
    fa, fb = round(a * FPS) + 1, round(b * FPS) - 1
    d = np.diff(src[fa:fb])
    assert (d <= 2).all(), f"jump cut inside the face stretch {a}-{b}"  # 2: a frame the speed-up drops
    runs = np.diff(np.flatnonzero(np.diff(np.r_[-1, src[fa:fb], -1]) != 0))
    assert runs.max() <= 3, f"a frozen frame shows inside the face stretch {a}-{b}"
    assert b - a >= 1.5, f"face stretch {a}-{b} too short to register"

# ---------- captions on the face stretches: phrases, the spoken word lights up ----------
FIX = {"were": "We are"}  # the hint script says "We're"; she says "We are"
# phrases, one or two lines each: "If you're building an AI app in 2026," | "you need to watch this." | "So, I recently came
# across an interesting article" ... (word counts per group, per face stretch)
CAP_SIZES = [[8, 5, 8], [8], [5, 8], [3, 6], [9]]
CAPS = []
for k, ((i0, i1), (fa, fb)) in enumerate(zip(FACE_WORDS, FACES)):
    groups, at = [], i0
    for size in CAP_SIZES[k]:
        groups.append(list(range(at, at + size)))
        at += size
    assert at == i1, f"face stretch {k}: caption sizes cover {at - i0} words, she says {i1 - i0}"
    starts = []
    for g in groups:  # word starts, kept in order and at least 0.1 s apart
        s = []
        for i in g:
            prev = s[-1] if s else (starts[-1][-1] if starts else fa)
            s.append(max(start_of(i), prev + 0.1, fa + 0.1))
        starts.append(s)
    while len(groups) > 1 and fb - 0.15 - starts[-1][0] < 0.45:  # a last word said as the face leaves joins the group before
        groups[-2:] = [groups[-2] + groups[-1]]
        starts[-2:] = [starts[-2] + starts[-1]]
    for gi, g in enumerate(groups):
        t0 = max(fa + 0.1, starts[gi][0] - 0.05)
        t1 = starts[gi + 1][0] - 0.05 if gi + 1 < len(groups) else fb - 0.15
        assert t1 - t0 >= 0.25, (g, t0, t1)
        words = [[FIX.get(WORDS[i][0], WORDS[i][1].rstrip(",.")), round(s, 2)] for i, s in zip(g, starts[gi])]
        CAPS.append([round(t0, 2), round(t1, 2), k, words])

print("pauses (word, kind, was -> now ms):", [(WORDS[i][1], k, round(G / FPS * 1000), round(Tf / FPS * 1000)) for i, k, G, Tf in PIECES])
print("opened pauses:", VALLEYS)
print("T =", T)
print("face stretches", FACES, "talk", TALK, "film", DUR)

# ---------- write the cue table, captions, scene timings and length back into index.html ----------
html_path = os.path.join(ROOT, "index.html")
html = open(html_path).read()
html, n = re.subn(r"const T = \{.*?\};", "const T = " + json.dumps(T).replace('"', "") + ";", html, count=1)
assert n == 1
html, n = re.subn(r"const CAPS = \[.*?\];", "const CAPS = " + json.dumps(CAPS, ensure_ascii=False) + ";", html, count=1)
assert n == 1
SCENES = dict(
    chrome=(0, DUR), caps=(0, DUR), talkv=(0, TALK),
    s1=(T["art"], T["rank"]), s2=(T["rank"], T["f3"]), s4=(T["uses"], T["lead"]), s5=(T["lead"], T["f4"]),
    s6=(T["create"], T["f5"]), s7=(T["doing"], T["f6"]), s8=(T["ask"], DUR),
)  # fmt: skip
for sid, (a, b) in SCENES.items():
    html, n = re.subn(rf'(id="{sid}" class="[^"]*clip"[^>]*?data-start=")[\d.]+(" data-duration=")[\d.]+"', rf"\g<1>{a:g}\g<2>{round(b - a, 3):g}" + '"', html)
    assert n == 1, sid
html, n = re.subn(r'(data-composition-id="main" data-start="0" data-duration=")[\d.]+"', rf'\g<1>{DUR:g}"', html)
assert n == 1
html, n = re.subn(r'(<audio id="\w+" class="clip" src="[^"]+" data-start="0" data-duration=")[\d.]+"', rf'\g<1>{DUR:g}"', html)
assert n == 3
open(html_path, "w").write(html)

# ---------- footage: each output frame is the source frame SRC names (cuts, held and slowed pauses), cropped to the face card ----------
FW, FH = 1000, 960
FS = FW * FH * 3 // 2  # one yuv420p frame
counts = np.bincount(src)
talk_mp4 = os.path.join(ROOT, "assets/talk/talk.mp4")
dec = subprocess.Popen(["ffmpeg", "-v", "quiet", "-i", RAW, "-an", "-vf", f"fps={FPS},crop=1126:1080:77:0,scale={FW}:{FH}:flags=lanczos,format=yuv420p", "-f", "rawvideo", "-"], stdout=subprocess.PIPE)  # fmt: skip
enc = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "yuv420p", "-s", f"{FW}x{FH}", "-r", str(FPS), "-i", "-",
                        "-c:v", "libx264", "-crf", "18", "-preset", "medium", "-g", str(FPS), "-pix_fmt", "yuv420p", "-movflags", "+faststart", talk_mp4], stdin=subprocess.PIPE)  # fmt: skip
written = 0
for k in range(len(counts)):
    buf = dec.stdout.read(FS)
    assert len(buf) == FS, f"footage ended at frame {k}"
    for _ in range(counts[k]):
        enc.stdin.write(buf)
    written += counts[k]
dec.stdout.close()
dec.kill()
enc.stdin.close()
assert enc.wait() == 0 and written == TOTAL, (written, TOTAL)
print("wrote", talk_mp4, written, "frames")

N = int(SR * DUR)


def t_arr(n):
    return np.arange(n) / SR


def midi(n):
    return 440.0 * 2 ** ((n - 69) / 12)


def fft_filter(x, lo=None, hi=None, slope=6.0):
    X = np.fft.rfft(x)
    f = np.fft.rfftfreq(len(x), 1 / SR)
    g = np.ones_like(f)
    if hi:
        g *= 1 / np.sqrt(1 + (f / hi) ** slope)
    if lo:
        g *= 1 / np.sqrt(1 + (lo / np.maximum(f, 1e-3)) ** slope)
    return np.fft.irfft(X * g, len(x))


def place(buf, sig, at, pan=0.0):
    i = int(at * SR)
    j = min(i + len(sig), buf.shape[-1])
    if j <= i:
        return
    if buf.ndim == 1:
        buf[i:j] += sig[: j - i]
        return
    buf[0, i:j] += sig[: j - i] * np.sqrt(0.5 * (1 - pan))
    buf[1, i:j] += sig[: j - i] * np.sqrt(0.5 * (1 + pan))


def reverb(x, secs=2.2, wet=0.28):
    n = int(secs * SR)
    t = t_arr(n)
    ir = fft_filter(rng.standard_normal(n) * np.exp(-t * 6.4 / secs), hi=5000)
    ir /= np.sqrt(np.sum(ir**2))
    L = len(x) + n
    y = np.fft.irfft(np.fft.rfft(x, L) * np.fft.rfft(ir, L), L)[: len(x)]
    return (1 - wet) * x + wet * y



# ---------- voice: her isolated voice, re-paced; a light broadcast chain (body, less boxiness, presence, air, de-ess,
# gentle compression), then -16 LUFS ----------
cut = os.path.join(TMP, "cut.wav")
write(cut, VOICE)
TONE = ("highpass=f=90,equalizer=f=180:t=q:w=1:g=1.5,equalizer=f=420:t=q:w=1.2:g=-2.5,equalizer=f=3200:t=q:w=1.2:g=2.5,"
        "highshelf=f=9000:g=2,deesser=i=0.35,acompressor=threshold=-24dB:ratio=3:attack=8:release=160:makeup=2")  # fmt: skip
toned = os.path.join(TMP, "toned.wav")
ff("-i", cut, "-af", TONE, "-ar", str(SR), toned)
meas = subprocess.run(["ffmpeg", "-hide_banner", "-i", toned, "-af", "loudnorm=I=-16:TP=-1.5:LRA=11:print_format=json", "-f", "null", "-"], capture_output=True, text=True).stderr
m = json.loads(meas[meas.rindex("{") : meas.rindex("}") + 1])
norm = os.path.join(TMP, "norm.wav")
ln = f"loudnorm=I=-16:TP=-1.5:LRA=11:measured_I={m['input_i']}:measured_TP={m['input_tp']}:measured_LRA={m['input_lra']}:measured_thresh={m['input_thresh']}:offset={m['target_offset']}:linear=true"
ff("-i", toned, "-af", ln, "-ar", str(SR), norm)
voice = np.zeros(N)
place(voice, read_wav(norm, SR), 0.0)
write(os.path.join(ROOT, "assets/voice/narration.wav"), voice)


# ---------- instruments ----------
def epiano(f, dur, amp=0.05):
    n = int(dur * SR)
    t = t_arr(n)
    idx = 1.6 * np.exp(-t * 5) + 0.25
    x = np.sin(2 * np.pi * f * t + idx * np.sin(2 * np.pi * f * t))
    x += 0.12 * np.sin(2 * np.pi * f * 7 * t) * np.exp(-t * 14)
    env = np.minimum(t / 0.004, 1) * np.exp(-t * 1.1) * np.clip((dur - t) / 0.08, 0, 1)
    return amp * x * (1 + 0.12 * np.sin(2 * np.pi * 4.6 * t)) * env


def pad(freqs, dur, amp=0.05, a=0.6, r=0.8):
    n = int(dur * SR)
    t = t_arr(n)
    out = np.zeros(n)
    for f in freqs:
        for det in (-0.003, 0.0, 0.0035):
            p = 2 * np.pi * f * (1 + det) * t + rng.uniform(0, 2 * np.pi)
            out += np.sin(p) + 0.3 * np.sin(2 * p) + 0.12 * np.sin(3 * p)
    out = fft_filter(out, hi=2200, slope=4)
    return amp * out / (3 * len(freqs)) * np.minimum(t / a, 1) * np.clip((dur - t) / r, 0, 1)


def kick(amp=0.5):
    t = t_arr(int(0.4 * SR))
    return amp * np.sin(2 * np.pi * np.cumsum(46 + 95 * np.exp(-t * 32)) / SR) * np.exp(-t * 8)


def snap(amp=0.09):
    t = t_arr(int(0.18 * SR))
    return amp * fft_filter(rng.standard_normal(len(t)), lo=1200, hi=6000) * np.exp(-t * 38)


def shaker(amp=0.02):
    t = t_arr(int(0.07 * SR))
    return amp * fft_filter(rng.standard_normal(len(t)), lo=5000, hi=12000) * np.sin(np.pi * t / t[-1]) ** 2


def sub(f, dur, amp=0.12):
    t = t_arr(int(dur * SR))
    return amp * (np.sin(2 * np.pi * f * t) + 0.25 * np.sin(4 * np.pi * f * t)) * np.minimum(t / 0.015, 1) * np.clip((dur - t) / 0.06, 0, 1)


def pluck(f, dur=0.8, amp=0.04):
    t = t_arr(int(dur * SR))
    return amp * sum(np.sin(2 * np.pi * f * k * t) * np.exp(-t * (4 + 3 * k)) / k**1.5 for k in range(1, 6)) * np.minimum(t / 0.003, 1)


def glass_sweep(dur=0.7, amp=0.08, up=True):
    n = int(dur * SR)
    t = t_arr(n)
    p = t / dur if up else 1 - t / dur
    x = rng.standard_normal(n)
    bands = [fft_filter(x, lo=lo, hi=hi, slope=8) for lo, hi in ((1800, 3500), (3500, 6500), (6500, 11000))]
    w = [np.clip(1 - abs(p * 2 - k), 0, 1) for k in range(3)]
    air = sum(wk * bk for wk, bk in zip(w, bands))
    ph = 2 * np.pi * np.cumsum(2600 + 2200 * p) / SR
    shimmer = 0.06 * (np.sin(ph) + 0.5 * np.sin(1.5 * ph + 1.3))
    return amp * (air / (np.std(air) + 1e-9) * 0.25 + shimmer) * np.sin(np.pi * t / dur) ** 2


def key_click(amp=0.12):
    t = t_arr(int(0.06 * SR))
    tick = fft_filter(rng.standard_normal(len(t)), lo=1500, hi=7000) * np.exp(-t * 350)
    return amp * (tick + 0.6 * np.sin(2 * np.pi * rng.uniform(170, 210) * t) * np.exp(-t * 90))


# ---------- music: 104 bpm e-piano groove in D; drums from the first illustration, arpeggio from the agents, resolve on the last tick ----------
BEAT = 60 / 104
BAR = 4 * BEAT
CHORDS = [([55, 59, 62, 66], 43), ([54, 57, 61, 64], 42), ([52, 55, 59, 62, 66], 40), ([57, 61, 64, 66], 45)]  # Gmaj7 F#m7 Em9 A6
music = np.zeros((2, N))
drums = np.zeros((2, N))
kicks = []
bar, at = 0, 0.0
while at < T["resolve"] - 1e-6:
    notes, root = CHORDS[bar % 4]
    length = min(BAR, T["resolve"] - at)
    place(music, pad([midi(m) for m in notes], length + 0.5, amp=0.065), at)
    for off, a in ((0.0, 0.04), (1.5 * BEAT, 0.025)):
        if at + off < T["resolve"] - 0.05:
            for k, m in enumerate(notes):
                place(music, epiano(midi(m), min(1.6, T["resolve"] - at - off + 0.4), a), at + off + k * 0.012, -0.2 + 0.1 * k)
    for b in range(4):
        tb = at + b * BEAT
        if tb >= T["resolve"] - 1e-6:
            break
        if tb >= T["art"] - 1e-6:
            if b in (0, 2):
                place(drums, kick(0.36), tb)
                kicks.append(tb)
            if b in (1, 3):
                place(drums, snap(0.055), tb, 0.1)
            for s in range(4):
                place(drums, shaker(0.013 if s % 2 else 0.021), tb + s * BEAT / 4, 0.35)
            place(music, sub(midi(root - 12 if root > 40 else root), BEAT * (0.9 if b % 2 == 0 else 0.45), 0.1), tb)
        if T["f5"] - 1e-6 <= tb < T["resolve"]:  # arpeggio lifts "the rise of AI agents" and the checklist
            seq = [notes[1] + 12, notes[2] + 12, notes[3] + 12, notes[2] + 12]
            for e in range(2):
                place(music, pluck(midi(seq[(b * 2 + e) % 4]), 0.7, 0.025), tb + e * BEAT / 2, -0.35 + 0.7 * ((b + e) % 2))
    bar += 1
    at += BAR
DMAJ9 = [50, 57, 62, 64, 66, 69]
place(music, pad([midi(m) for m in DMAJ9], DUR - T["resolve"], amp=0.085, a=0.15, r=3.5), T["resolve"])
for k, m in enumerate(DMAJ9[1:]):
    place(music, epiano(midi(m), 4.5, 0.042), T["resolve"] + k * 0.03, -0.2 + 0.1 * k)
place(music, sub(midi(38), 2.5, 0.11), T["resolve"])
place(drums, kick(0.36), T["resolve"])

t = t_arr(N)
duck = np.ones(N)
for k in kicks:
    m = (t >= k) & (t < k + 0.4)
    duck[m] = np.minimum(duck[m], 1 - 0.25 * np.exp(-(t[m] - k) / 0.11))
# the bed dips ~5 dB under the voice (smoothed speech envelope), so every word sits on top
env = np.convolve(np.abs(voice), np.ones(int(0.12 * SR)) / int(0.12 * SR), mode="same")
speech = np.clip(env / (np.percentile(env[env > 1e-4], 60) + 1e-9), 0, 1)
speech = np.convolve(speech, np.ones(int(0.25 * SR)) / int(0.25 * SR), mode="same")
music = np.stack([reverb(music[0], 2.4, 0.3), reverb(music[1], 2.4, 0.3)]) * duck + drums
music *= 1 - 0.45 * speech
music *= np.minimum(t / 0.05, 1) * np.clip((DUR - t) / 2.5, 0, 1)

# ---------- sfx: a soft glass sweep at each cut, plus the few physical actions ----------
SEAMS = [T[k] for k in ORDER[:12]]
sfx = np.zeros((2, N))
for i, c in enumerate(SEAMS):
    place(sfx, glass_sweep(0.7, 0.05, up=i % 2 == 0), c - 0.42, 0.3 if i % 2 else -0.3)
place(sfx, key_click(0.12), T["w_doing"], 0.2)  # the cursor clicks "Do it for me"
for i in range(4):  # checklist ticks
    place(sfx, pluck(midi(79 + 3 * i), 0.6, 0.03), T["ticks"] + i * T["tick_gap"] + T["tick_read"], 0.2)
sfx = np.stack([reverb(sfx[0], 0.8, 0.15), reverb(sfx[1], 0.8, 0.15)])

write(os.path.join(ROOT, "assets/music/score.wav"), music, -3.0)
write(os.path.join(ROOT, "assets/sfx/sfx.wav"), sfx, -8.0)


# ---------- captions file for upload: every sentence as spoken, whisper's mishearings corrected ----------
def ts(x):
    return f"{int(x // 3600):02d}:{int(x % 3600 // 60):02d}:{int(x % 60):02d},{int(round(x % 1 * 1000)) % 1000:03d}"


REPL = [("We're also", "We are also")]
cues, cur = [], []
for k, (key, text, a, b) in enumerate(WORDS):
    if CUT[0] < k < CUT[1]:
        continue
    cur.append(k)
    if text[-1] in ".?" or k == len(WORDS) - 1:
        cues.append(cur)
        cur = []
lines = []
for c in cues:
    txt = " ".join(WORDS[k][1] for k in c)
    for a, b in REPL:
        txt = txt.replace(a, b)
    lines.append((start_of(c[0]), min(E(WORDS[c[-1]][3]) + 0.15, TALK), txt))
lines = [(a, min(b, lines[i + 1][0] - 0.03) if i + 1 < len(lines) else b, txt) for i, (a, b, txt) in enumerate(lines)]  # no overlapping cues
srt = "\n".join(f"{i + 1}\n{ts(a)} --> {ts(b)}\n{txt}\n" for i, (a, b, txt) in enumerate(lines))
open(os.path.join(ROOT, "../../TectSoft_AI_Apps_2026_Captions.srt"), "w").write(srt)
print(srt)
print("length", DUR, "s")
