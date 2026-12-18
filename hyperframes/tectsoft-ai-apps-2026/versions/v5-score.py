"""Lays Elena's phrases out on the timeline, then writes the narration, an original score and the sound effects.

Audio is the clock: scene cuts and in-scene cues come from the phrase lengths (assets/voice/phrases.json) and from
whisper word times inside each phrase. The cue table T, every scene's data-start/data-duration and the film length are
written back into index.html, so picture and sound cannot drift apart.
Writes assets/voice/narration.wav, assets/music/score.wav, assets/sfx/sfx.wav and ../../TectSoft_AI_Apps_2026_Captions.srt.
Run:  ~/.venvs/voiceclone/bin/python scripts/score.py      (numpy only; any python with numpy works)
Sound helpers adapted from tectsoft-app-idea/scripts/score.py (glass sweep = the user's preferred transition sound).
"""

import json
import os
import re
import subprocess
import tempfile
import wave

import numpy as np

SR = 48000
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
WHISPER_MODEL = os.path.expanduser("~/.cache/hyperframes/whisper/models/ggml-small.en.bin")
rng = np.random.default_rng(20261210)
meta = json.load(open(os.path.join(ROOT, "assets/voice/phrases.json")))
# The placeholder voice is sped up to the brisk pace the user will record at; set TEMPO = 1.0 for the user's own takes.
TEMPO = 1.15
D = [meta[f"{i:02d}"]["dur"] / TEMPO for i in range(len(meta))]
assert len(D) == 8


def word_times(i):
    """Start time of each word whisper hears in phrase i, as [(word, start s)]."""
    with tempfile.TemporaryDirectory() as tmp:
        w16 = os.path.join(tmp, "p.wav")
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", os.path.join(ROOT, f"assets/voice/phrases/{i:02d}.wav"), "-ar", "16000", "-ac", "1", w16], check=True)
        out = subprocess.run(["whisper-cli", "-m", WHISPER_MODEL, "-f", w16, "-ml", "1", "-sow", "-np"], check=True, capture_output=True, text=True).stdout
    res = []
    for m in re.finditer(r"\[(\d+):(\d+):([\d.]+) --> [^\]]+\]\s+(\S+)", out):
        res.append((re.sub(r"[^a-z0-9]", "", m.group(4).lower()), (int(m.group(1)) * 3600 + int(m.group(2)) * 60 + float(m.group(3))) / TEMPO))
    return res


def at_word(i, word, nth=0):
    hits = [t for w, t in word_times(i) if w == word]
    assert len(hits) > nth, f"word {word!r} not heard in phrase {i}"
    return S[i] + hits[nth]


# ---------- layout: phrase starts (S) and scene cuts ----------
LEAD = 0.3  # a scene cut lands this long before its first phrase
S = [0.0] * 8
S[0] = 0.45
S[1] = S[0] + D[0] + 0.3
S[2] = S[1] + D[1] + 0.3
S[3] = S[2] + D[2] + 0.45  # let "only twentieth" land
S[4] = S[3] + D[3] + 0.3
create = S[4] + D[4] + 0.05  # straight on after "the race is on": no hold (the chips arrive during the line)
S[5] = create + LEAD
S[6] = S[5] + D[5] + 0.75  # "music" is the last word: its card needs a beat on screen
CLICK = S[6] + word_times(6)[[w for w, _ in word_times(6)].index("do")][1]
TASK_GAP = 0.35  # agent tasks tick one after another after the click
ask = max(S[6] + D[6] + 0.3, CLICK + 2.7)  # the last task ("Works in your tools") stays ~1.7 s
S[7] = ask + LEAD
TICK_GAP, TICK_READ = 0.65, 0.4  # a question arrives every TICK_GAP s and is ticked TICK_READ s later
ticks = ask + 0.35
last_tick = ticks + 3 * TICK_GAP + TICK_READ
DUR = round(max(last_tick + 2.0, S[7] + D[7] + 1.2), 2)  # the checklist is the last frame: all four ticked, music rings out

T = dict(
    rank=S[1] - LEAD,
    geo=S[2] - LEAD,
    uses=S[3] - LEAD,
    lead=S[4] - LEAD,
    create=create,
    doing=S[6] - LEAD,
    ask=ask,
    resolve=last_tick,
    dur=DUR,
    chart=0.9,
    w_sg=at_word(2, "singapore"),
    w_us=at_word(2, "us"),
    burst=at_word(3, "people"),
    w_create=at_word(3, "creating"),
    w_code=at_word(3, "coding"),
    w_done=at_word(3, "getting"),
    w_video=at_word(5, "video"),
    w_voice=at_word(5, "voice"),
    w_music=at_word(5, "music"),
    w_answer=at_word(6, "answer"),
    w_doing=CLICK,
    task_gap=TASK_GAP,
    ticks=ticks,
    tick_gap=TICK_GAP,
    tick_read=TICK_READ,
)
T = {k: round(v, 2) for k, v in T.items()}
seams = [T[k] for k in ("rank", "geo", "uses", "lead", "create", "doing", "ask")]
assert seams == sorted(seams) and T["resolve"] < T["dur"], T
assert T["geo"] < T["w_sg"] < T["w_us"] < T["uses"] < T["burst"] < T["w_create"] < T["w_code"] < T["w_done"] < T["lead"] < T["create"]
assert T["create"] < T["w_video"] < T["w_voice"] < T["w_music"] < T["doing"] < T["w_answer"] < T["w_doing"] < T["ask"]
assert T["w_doing"] - T["doing"] > 1.2, "the chat needs time to show its answer before the click"

# ---------- write the cue table, scene timings and length back into index.html ----------
html_path = os.path.join(ROOT, "index.html")
html = open(html_path).read()
html = re.sub(r"const T = \{.*?\};", "const T = " + json.dumps(T).replace('"', "") + ";", html, count=1)
SCENES = dict(chrome=(0, DUR), s1=(0, T["rank"]), s2=(T["rank"], T["geo"]), s3=(T["geo"], T["uses"]), s4=(T["uses"], T["lead"]), s5=(T["lead"], T["create"]), s6=(T["create"], T["doing"]), s7=(T["doing"], T["ask"]), s8=(T["ask"], DUR))
for sid, (a, b) in SCENES.items():
    html, n = re.subn(rf'(id="{sid}" class="[^"]*clip"[^>]*?data-start=")[\d.]+(" data-duration=")[\d.]+"', rf"\g<1>{a:g}\g<2>{round(b - a, 2):g}" + '"', html)
    assert n == 1, sid
html, n = re.subn(r'(data-composition-id="main" data-start="0" data-duration=")[\d.]+"', rf'\g<1>{DUR:g}"', html)
assert n == 1
html, n = re.subn(r'(<audio id="\w+" class="clip" src="[^"]+" data-start="0" data-duration=")[\d.]+"', rf'\g<1>{DUR:g}"', html)
assert n == 3
open(html_path, "w").write(html)
print("T =", T)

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


def read_mono(path):
    with wave.open(path) as w:
        assert w.getsampwidth() == 2 and w.getframerate() == SR, path
        return np.frombuffer(w.readframes(w.getnframes()), "<i2").astype(np.float64).reshape(-1, w.getnchannels()).mean(axis=1) / 32768


def write(path, x, peak_db):
    assert np.isfinite(x).all()
    x = x / (np.max(np.abs(x)) + 1e-9) * 10 ** (peak_db / 20)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    ch = 1 if x.ndim == 1 else 2
    with wave.open(path, "wb") as w:
        w.setnchannels(ch)
        w.setsampwidth(2)
        w.setframerate(SR)
        w.writeframes((np.clip(x.T if ch == 2 else x, -1, 1) * 32767).astype("<i2").tobytes())
    print("wrote", path)


# ---------- narration ----------
voice = np.zeros(N)
for i in range(8):
    src = os.path.join(ROOT, f"assets/voice/phrases/{i:02d}.wav")
    with tempfile.TemporaryDirectory() as tmp:
        fast = os.path.join(tmp, "fast.wav")
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", src, "-af", f"atempo={TEMPO}", "-ar", str(SR), "-ac", "1", fast], check=True)
        place(voice, read_mono(fast), S[i])
write(os.path.join(ROOT, "assets/voice/narration.wav"), voice, -1.0)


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


# ---------- music: 104 bpm e-piano groove in D, drums from the ranking on, resolve at the end card ----------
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
        if tb >= T["rank"] - 1e-6:
            if b in (0, 2):
                place(drums, kick(0.36), tb)
                kicks.append(tb)
            if b in (1, 3):
                place(drums, snap(0.055), tb, 0.1)
            for s in range(4):
                place(drums, shaker(0.013 if s % 2 else 0.021), tb + s * BEAT / 4, 0.35)
            place(music, sub(midi(root - 12 if root > 40 else root), BEAT * (0.9 if b % 2 == 0 else 0.45), 0.1), tb)
        if T["doing"] - 1e-6 <= tb < T["resolve"]:  # arpeggio lifts the "biggest shift" and the checklist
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
# the bed dips ~5 dB under Elena's voice (smoothed speech envelope), so every word sits on top
env = np.convolve(np.abs(voice), np.ones(int(0.12 * SR)) / int(0.12 * SR), mode="same")
speech = np.clip(env / (np.percentile(env[env > 1e-4], 60) + 1e-9), 0, 1)
speech = np.convolve(speech, np.ones(int(0.25 * SR)) / int(0.25 * SR), mode="same")
music = np.stack([reverb(music[0], 2.4, 0.3), reverb(music[1], 2.4, 0.3)]) * duck + drums
music *= 1 - 0.45 * speech
music *= np.minimum(t / 0.05, 1) * np.clip((DUR - t) / 2.5, 0, 1)

# ---------- sfx: a soft glass sweep at each seam, plus the few physical actions ----------
sfx = np.zeros((2, N))
for i, c in enumerate(seams):
    place(sfx, glass_sweep(0.7, 0.06, up=i % 2 == 0), c - 0.42, 0.3 if i % 2 else -0.3)
place(sfx, key_click(0.12), CLICK, 0.2)  # the cursor clicks "Do it for me"
for i in range(4):  # checklist ticks
    place(sfx, pluck(midi(79 + 3 * i), 0.6, 0.03), T["ticks"] + i * T["tick_gap"] + T["tick_read"], 0.2)
sfx = np.stack([reverb(sfx[0], 0.8, 0.15), reverb(sfx[1], 0.8, 0.15)])

write(os.path.join(ROOT, "assets/music/score.wav"), music, -3.0)
write(os.path.join(ROOT, "assets/sfx/sfx.wav"), sfx, -8.0)


# ---------- captions file for upload (spoken lines, as written on screen) ----------
def ts(x):
    return f"{int(x // 3600):02d}:{int(x % 3600 // 60):02d}:{int(x % 60):02d},{int(round(x % 1 * 1000)) % 1000:03d}"


CAPS = [
    "One of the trending articles of 2026 shows just how fast AI is taking over the market.",
    "a16z ranked the top 100 AI apps people actually use.",
    "Per person, Singapore uses AI the most. The US? Only twentieth.",
    "And it's not just chatbots anymore. People are creating, coding, and getting real work done.",
    "ChatGPT still leads, but the race is on.",
    "Creative AI has moved past images, into video, voice and music.",
    "And the biggest shift? AI agents that don't just answer. They do the work.",
    "So before you build an AI app, ask yourself four questions.",
]
srt = "\n".join(f"{i + 1}\n{ts(S[i])} --> {ts(S[i] + D[i] + 0.15)}\n{c}\n" for i, c in enumerate(CAPS))
open(os.path.join(ROOT, "../../TectSoft_AI_Apps_2026_Captions.srt"), "w").write(srt)
print("length", DUR, "s")
