"""Cuts the user's 7:13 pm take (assets/talk/raw.mov) into the film and writes voice, footage, score, sound effects and captions.

Audio is the clock: the take itself, hook included, cleaned by Apple's voice isolation (assets/talk/voice-clean.wav, from
scripts/clean_voice.py; it removes the background bumps the earlier Demucs stem, voice-isolated.wav, let through). One clause is
re-said by their cloned voice under an illustration (scripts/clone_lines.py): the "not" of "not every business" cannot be
heard in the take. Cut points are raw-footage seconds measured on the silences. The picture comes from assets/talk/wide.mp4,
the take widened to full screen by scripts/reframe.py (run that first). Cue times and lengths are written back into index.html.
Run:  ~/.venvs/voiceclone/bin/python scripts/edit.py        (numpy + ffmpeg)
Voice chain and instruments adapted from tectsoft-ai-apps-2026/scripts/score.py.
"""
import json, os, re, subprocess, tempfile, wave
import numpy as np

SR, FPS = 48000, 30
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
P = lambda *a: os.path.join(ROOT, *a)
TMP = tempfile.mkdtemp()
rng = np.random.default_rng(20261214)


def ff(*a): subprocess.run(["ffmpeg", "-v", "error", "-y", *a], check=True)


def read_wav(path):
    tmp = os.path.join(TMP, "r.wav"); ff("-i", path, "-ac", "1", "-ar", str(SR), "-c:a", "pcm_s16le", tmp)
    with wave.open(tmp) as w: return np.frombuffer(w.readframes(w.getnframes()), "<i2").astype(float) / 32768


def write(path, x, peak_db=None):
    assert np.isfinite(x).all()
    if peak_db is not None: x = x / (np.abs(x).max() + 1e-9) * 10 ** (peak_db / 20)
    with wave.open(path, "wb") as w:
        w.setnchannels(1 if x.ndim == 1 else 2); w.setsampwidth(2); w.setframerate(SR)
        w.writeframes((np.clip(x.T, -1, 1) * 32767).astype("<i2").tobytes())


def lufs(x, target):
    t = os.path.join(TMP, "l.wav"); write(t, x)
    e = subprocess.run(["ffmpeg", "-hide_banner", "-i", t, "-af", "loudnorm=print_format=json", "-f", "null", "-"], capture_output=True, text=True).stderr
    return x * 10 ** ((target - float(json.loads(e[e.rindex("{"):e.rindex("}") + 1])["input_i"])) / 20)


def tempo(x, r):
    a, b = os.path.join(TMP, "a.wav"), os.path.join(TMP, "b.wav"); write(a, x); ff("-i", a, "-af", f"atempo={r}", b); return read_wav(b)


# ---------- the cut ----------
SPEED, CLONE_SPEED = 1.18, 1.06         # 1.18: the pace the user settled on for their own takes
fr = lambda t: round(t * FPS) / FPS     # every edit sits on a frame
SEGS = [  # raw start, raw end, beat of silence before it
    (1.733, 13.367, 0.00),    # What if people could manage their entire fitness routine through one app? So right now people use different apps for their diet, workouts, running and health tracking.
    (13.500, 17.400, 0.15),    # But imagine having all of these features in one platform.
    (17.700, 26.733, 0.10),    # So from personalized fitness plans ... understands each user routine.
    (31.033, 44.300, 0.12),    # but the idea is to build something ... TECTSOFT can help turn your idea into reality.
    (44.533, 47.233, 0.20),    # So let's build something meaningful.
]
LIFT = [(33.68, 33.95, 1.35), (35.70, 35.92, 1.35), (42.88, 43.12, 1.35)]  # "you(r)", which the user likes stressed

vox = read_wav(P("assets/talk/voice-clean.wav"))
speech = np.concatenate([vox[int(a * SR):int(b * SR)] for a, b, *_ in SEGS]); g = lufs(speech, -20)
vox *= np.abs(g).max() / np.abs(speech).max()
for a, b, k in LIFT:
    i, j, r = int(a * SR), int(b * SR), int(.02 * SR); e = np.full(j - i, k); e[:r] = np.linspace(1, k, r); e[-r:] = np.linspace(k, 1, r); vox[i:j] *= e
FILM, parts, t = [], [], 0.0   # FILM: (raw a, raw b, film a, film b)
fade = np.linspace(0, 1, int(.012 * SR))
clause = read_wav(P("assets/voice/clone/not-every.wav"))
CL0, CL1 = 0.14, 2.66   # where speech starts and ends in the clip
clause = tempo(lufs(clause[int((CL0 - .02) * SR):int((CL1 + .04) * SR)], -20), CLONE_SPEED)
for a, b, beat in SEGS:
    if a == 31.033:   # "Of course, not every business needs every feature," (cloned) goes in front, over the feature picker
        t = PICK = fr(t + 0.40); parts.append((t, clause)); t += len(clause) / SR
    t = fr(t + beat); s = vox[int(a * SR):int(b * SR)].copy(); s[:len(fade)] *= fade; s[-len(fade):] *= fade[::-1]
    parts.append((t, tempo(s, SPEED))); FILM.append((a, b, t, t + (b - a) / SPEED)); t = FILM[-1][3]


def E(raw):
    """Raw footage seconds -> film seconds."""
    for a, b, fa, fb in FILM:
        if a <= raw <= b: return fa + (raw - a) / SPEED
    raise ValueError(raw)


T = dict(
    five=E(3.50), swap=E(5.22), one=E(5.60), sep=E(7.00), w_apps=E(8.10), w_diet=E(9.70), w_work=E(10.75), w_run=E(11.40), w_health=E(12.02),
    f2=FILM[1][2], plat=E(15.95), w_plat=E(16.50), f2b=FILM[2][2], plan=E(17.95), meal=E(19.70), prog=E(20.75), ai=E(22.45), w_und=E(24.95),
    pick=PICK, w_not=PICK + 0.42, w_every=PICK + 1.62, f3=FILM[3][2], w_serve=E(33.30), w_cust=E(33.97), w_coach=E(36.20), w_gym=E(37.95), w_ent=E(39.40),
    real=E(41.56), w_turn=E(42.65), w_real=E(43.70), end=FILM[4][2], w_build=E(45.00),
)
T["dur"] = DUR = fr(FILM[-1][3] + 2.4)
T = {k: round(v, 2) for k, v in T.items()}
assert list(T.values()) == sorted(T.values()), T
print(T)

N = int(DUR * SR)
voice = np.zeros(N)
for at, s in parts: i = int(at * SR); voice[i:i + len(s)] += s[:N - i]
TONE = ("highpass=f=90,equalizer=f=180:t=q:w=1:g=1.5,equalizer=f=420:t=q:w=1.2:g=-2.5,equalizer=f=3200:t=q:w=1.2:g=2.5,"
        "highshelf=f=9000:g=2,deesser=i=0.35,acompressor=threshold=-24dB:ratio=3:attack=8:release=160:makeup=2,alimiter=limit=0.85")
a, b = os.path.join(TMP, "t1.wav"), os.path.join(TMP, "t2.wav")
write(a, voice); ff("-i", a, "-af", TONE, b); voice = lufs(np.resize(read_wav(b), N), -16)
voice = np.tanh(voice / .9) * .9
write(P("assets/voice/narration.wav"), voice)

# ---------- footage: the speaker is on screen the whole film ----------
# talk.mp4: the widened take, cut like the voice. person.webm: the same with the speaker's alpha (matte.mp4 from reframe.py),
# laid over the illustrations that pass behind them. Under the cloned clause runs their own take of that line, sped up to fit;
# after the last word it holds on one frame under the end card.
W, H, SW = 1080, 1920, 1620; LAST = 1418   # frame size; width of wide.mp4; the hold: 47.27 s, just after the last word (later the colleague rule in reframe.py cuts the scarf)
SHOTS = FILM + [(27.20, 31.00, PICK, PICK + len(clause) / SR)]


def shot(t):
    """Film seconds -> raw frame. Between shots the nearest one runs on."""
    a, b, fa, fb = min(SHOTS, key=lambda f: max(f[2] - t, t - f[3], 0))
    return min(round((a + (t - fa) * (b - a) / (fb - fa)) * FPS), LAST)


def follow():
    """Left edge of the 1080 px window per raw frame: keeps the crown of the head in the middle, like a slow camera operator."""
    m = np.frombuffer(subprocess.run(["ffmpeg", "-v", "error", "-i", P("assets/talk/matte.mp4"), "-vf", "crop=1620:320:0:480,scale=405:80", "-f", "rawvideo", "-pix_fmt", "gray", "-"],
                                     capture_output=True, check=True).stdout, "uint8").reshape(-1, 80, 405) > 128
    c = np.full(len(m), np.nan)
    for f, a in enumerate(m):
        ys = np.flatnonzero(a.any(1))
        if len(ys) and ys[0] + 10 < 80: xs = np.flatnonzero(a[ys[0] + 10]); c[f] = (xs[0] + xs[-1]) * 2   # 40 px below the crown
    ok = ~np.isnan(c); c = np.interp(np.arange(len(c)), np.flatnonzero(ok), c[ok])
    k = np.exp(-np.arange(-60, 61) ** 2 / (2 * 20 ** 2)); c = np.convolve(np.pad(c, 60, mode="edge"), k / k.sum(), "valid")
    return (np.clip(c - W / 2, 0, SW - W) // 2 * 2).astype(int)


CX = follow()


def cut(src, dst, *codec):
    enc = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "yuv420p", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-", *codec, dst], stdin=subprocess.PIPE)
    dec, at, buf, full = None, -1, None, SW * H * 3 // 2
    for n in range(round(DUR * FPS)):
        want = shot(n / FPS)
        if dec is None or want < at or want > at + 60:
            if dec: dec.kill()
            dec = subprocess.Popen(["ffmpeg", "-v", "quiet", "-ss", f"{max(want - .25, 0) / FPS:.4f}", "-i", src, "-an", "-pix_fmt", "yuv420p", "-f", "rawvideo", "-"], stdout=subprocess.PIPE); at = want - 1
        while at < want: buf = dec.stdout.read(full); at += 1
        assert len(buf) == full, (n, want)
        f, x = np.frombuffer(buf, "uint8"), CX[want]; y, u, v = f[:SW * H].reshape(H, SW), f[SW * H:SW * H * 5 // 4].reshape(H // 2, SW // 2), f[SW * H * 5 // 4:].reshape(H // 2, SW // 2)
        enc.stdin.write(y[:, x:x + W].tobytes() + u[:, x // 2:x // 2 + W // 2].tobytes() + v[:, x // 2:x // 2 + W // 2].tobytes())
    enc.stdin.close(); assert enc.wait() == 0; dec.kill()


assert shot(DUR) == LAST and shot(PICK + .01) == round(27.2 * FPS) and len(CX) > LAST   # holds at the end; the clause shows its own take
BT709 = ["-colorspace", "bt709", "-color_primaries", "bt709", "-color_trc", "bt709", "-color_range", "tv"]
cut(P("assets/talk/wide.mp4"), P("assets/talk/talk.mp4"), "-c:v", "libx264", "-crf", "16", "-preset", "medium", "-g", "30", "-pix_fmt", "yuv420p", *BT709, "-movflags", "+faststart")
mat = os.path.join(TMP, "matte.mp4"); cut(P("assets/talk/matte.mp4"), mat, "-c:v", "libx264", "-crf", "8", "-pix_fmt", "yuv420p")
ff("-i", P("assets/talk/talk.mp4"), "-i", mat, "-filter_complex", "[1:v]format=gray[a];[0:v][a]alphamerge,format=yuva420p", "-c:v", "libvpx-vp9", "-pix_fmt", "yuva420p",
   "-crf", "28", "-b:v", "0", "-row-mt", "1", "-deadline", "good", "-cpu-used", "4", "-auto-alt-ref", "0", *BT709, P("assets/talk/person.webm"))

# ---------- music ----------
t_arr = lambda n: np.arange(n) / SR
midi = lambda n: 440.0 * 2 ** ((n - 69) / 12)


def filt(x, lo=None, hi=None, slope=6.0):
    X = np.fft.rfft(x); f = np.fft.rfftfreq(len(x), 1 / SR); g = np.ones_like(f)
    if hi: g *= 1 / np.sqrt(1 + (f / hi) ** slope)
    if lo: g *= 1 / np.sqrt(1 + (lo / np.maximum(f, 1e-3)) ** slope)
    return np.fft.irfft(X * g, len(x))


def place(buf, s, at, pan=0.0):
    i = int(at * SR); j = min(i + len(s), N)
    if j > i >= 0: buf[0, i:j] += s[:j - i] * np.sqrt(.5 * (1 - pan)); buf[1, i:j] += s[:j - i] * np.sqrt(.5 * (1 + pan))


def reverb(x, secs, wet):
    n = int(secs * SR); ir = filt(rng.standard_normal(n) * np.exp(-t_arr(n) * 6.4 / secs), hi=5000); ir /= np.sqrt((ir ** 2).sum())
    L = len(x) + n; return (1 - wet) * x + wet * np.fft.irfft(np.fft.rfft(x, L) * np.fft.rfft(ir, L), L)[:len(x)]


def epiano(f, dur, amp):
    t = t_arr(int(dur * SR)); x = np.sin(2 * np.pi * f * t + (1.6 * np.exp(-t * 5) + .25) * np.sin(2 * np.pi * f * t))
    return amp * x * np.minimum(t / .004, 1) * np.exp(-t * 1.3) * np.clip((dur - t) / .08, 0, 1)


def pad(fs, dur, amp, a=.5, r=.6):
    t = t_arr(int(dur * SR)); o = sum(np.sin(2 * np.pi * f * (1 + d) * t + rng.uniform(0, 6.28)) for f in fs for d in (-.003, 0, .0035))
    return amp * filt(o, hi=2200, slope=4) / (3 * len(fs)) * np.minimum(t / a, 1) * np.clip((dur - t) / r, 0, 1)


def pluck(f, dur, amp):
    t = t_arr(int(dur * SR)); return amp * sum(np.sin(2 * np.pi * f * k * t) * np.exp(-t * (4 + 3 * k)) / k ** 1.5 for k in range(1, 6)) * np.minimum(t / .003, 1)


def kick(amp): t = t_arr(int(.4 * SR)); return amp * np.sin(2 * np.pi * np.cumsum(46 + 95 * np.exp(-t * 32)) / SR) * np.exp(-t * 8)
def clap(amp): t = t_arr(int(.2 * SR)); return amp * filt(rng.standard_normal(len(t)), lo=1100, hi=6000) * np.exp(-t * 32)
def hat(amp): t = t_arr(int(.06 * SR)); return amp * filt(rng.standard_normal(len(t)), lo=6000, hi=13000) * np.exp(-t * 70)
def sub(f, dur, amp): t = t_arr(int(dur * SR)); return amp * (np.sin(2 * np.pi * f * t) + .3 * np.sin(4 * np.pi * f * t)) * np.minimum(t / .012, 1) * np.clip((dur - t) / .05, 0, 1)


BEAT = 60 / 116; BAR = 4 * BEAT   # upbeat, workout-ish; the groove drops in on "one", as the five apps become one
HIT, RES = T["one"], T["end"]
CH = [([57, 60, 64, 67], 45), ([53, 57, 60, 64], 41), ([60, 64, 67, 71], 48), ([55, 59, 62, 66], 43)]  # Am7 Fmaj7 Cmaj7 Gmaj7
music, drums, kicks = np.zeros((2, N)), np.zeros((2, N)), []
for k in range(-4, 60):   # bars counted from the hit, so one bar line lands exactly on it
    at = HIT + k * BAR; notes, root = CH[k % 4]
    if at + BAR <= 0 or at >= RES: continue
    s = max(at, 0); L = min(at + BAR, RES) - s
    place(music, pad([midi(m) for m in notes], L + .4, .06), s)
    for b in range(8):   # eighth notes
        tb = at + b * BEAT / 2
        if tb < 0 or tb >= RES - .05: continue
        place(music, pluck(midi(notes[[0, 2, 1, 3, 2, 1, 3, 2][b]] + 12), .6, .022 if k < 0 else .03), tb, -.35 + .7 * (b % 2))
        if k < 0: continue
        place(drums, hat(.02 if b % 2 else .012), tb, .3)
        if b in (0, 3, 4): place(drums, kick(.34), tb); kicks.append(tb)
        if b in (2, 6): place(drums, clap(.055), tb, .1)
        if b in (0, 3, 5, 6): place(music, sub(midi(root - 12), BEAT * .45, .11), tb)
        if b in (0, 3):
            for i, m in enumerate(notes): place(music, epiano(midi(m), 1.2, .026), tb + i * .01, -.2 + .12 * i)
FIN = [45, 57, 60, 64, 67, 71]
place(music, pad([midi(m) for m in FIN], DUR - RES, .08, a=.12, r=2.0), RES)
for i, m in enumerate(FIN[1:]): place(music, epiano(midi(m), 3.2, .04), RES + i * .03, -.2 + .1 * i)
place(music, sub(midi(33), 2.0, .11), RES); place(drums, kick(.34), RES)
t = t_arr(N); duck = np.ones(N)
for k in kicks: m = (t >= k) & (t < k + .35); duck[m] = np.minimum(duck[m], 1 - .28 * np.exp(-(t[m] - k) / .1))
box = lambda x, s: np.convolve(x, np.ones(int(s * SR)) / int(s * SR), mode="same")
env = box(np.abs(voice), .12); sp = box(np.clip(env / np.percentile(env[env > 1e-4], 60), 0, 1), .25)
music = (np.stack([reverb(c, 1.8, .25) for c in music]) * duck + drums) * (1 - .45 * sp) * np.minimum(t / .05, 1) * np.clip((DUR - t) / 1.8, 0, 1)
write(P("assets/music/score.wav"), music, -3)


# ---------- sfx: only the soft glass sweep, on scene changes ----------
def glass(dur, amp, up):
    n = int(dur * SR); t = t_arr(n); p = t / dur if up else 1 - t / dur; x = rng.standard_normal(n)
    air = sum(np.clip(1 - abs(p * 2 - k), 0, 1) * filt(x, lo=lo, hi=hi, slope=8) for k, (lo, hi) in enumerate(((1800, 3500), (3500, 6500), (6500, 11000))))
    ph = 2 * np.pi * np.cumsum(2600 + 2200 * p) / SR
    return amp * (air / (air.std() + 1e-9) * .25 + .06 * (np.sin(ph) + .5 * np.sin(1.5 * ph + 1.3))) * np.sin(np.pi * t / dur) ** 2


sfx = np.zeros((2, N))
for i, k in enumerate(("sep", "f2", "plat", "pick", "f3", "real", "end")): place(sfx, glass(.7, .05, i % 2 == 0), T[k] - .36, .3 if i % 2 else -.3)
write(P("assets/sfx/sfx.wav"), np.stack([reverb(c, .8, .15) for c in sfx]), -8)

# ---------- cues and lengths back into index.html ----------
html = open(P("index.html")).read()
def put(pat, rep):
    global html
    html, n = re.subn(pat, rep, html); assert n >= 1, pat
put(r"const T = \{.*?\};", "const T = " + json.dumps(T).replace('"', "") + ";")
put(r'(data-composition-id="main" data-start="0" data-duration=")[\d.]+', rf"\g<1>{DUR:.3f}")
put(r'(<audio id="\w+" class="clip" src="[^"]+" data-start="0" data-duration=")[\d.]+', rf"\g<1>{DUR:.3f}")
for sid, (x, y) in dict(talkv=(0, DUR), mev=(0, DUR), s0=(0, T["sep"]), s2=(T["plat"], T["pick"]), s3=(T["pick"], T["f3"]),
                        s5=(T["real"], T["end"]), s6=(T["end"], DUR)).items():
    put(rf'(id="{sid}" class="[^"]*clip"[^>]*? data-start=")[\d.]+(" data-duration=")[\d.]+', rf"\g<1>{x:.2f}\g<2>{y - x:.2f}")
open(P("index.html"), "w").write(html)

# ---------- captions file for upload ----------
ts = lambda x: f"00:00:{int(x):02d},{int(round(x % 1 * 1000)) % 1000:03d}"
CAP = [(.1, E(6.35), "What if people could manage their entire fitness routine through one app?"), (T["sep"], T["w_diet"], "So right now, people use different apps"),
       (T["w_diet"], FILM[0][3], "for their diet, workouts, running and health tracking."),
       (T["f2"], FILM[1][3], "But imagine having all of these features in one platform."), (FILM[2][2], T["prog"], "So from personalized fitness plans and meal reminders"),
       (T["prog"], T["ai"], "to progress tracking,"), (T["ai"], FILM[2][3], "and an AI-powered fitness assistant that understands each user's routine."),
       (T["pick"], T["f3"], "Of course, not every business needs every feature,"), (T["f3"], E(34.6), "but the idea is to build something that actually serves your customers."),
       (E(35.2), T["w_gym"], "So whether you are a fitness coach,"), (T["w_gym"], T["real"], "a gym owner or an entrepreneur with a fitness app idea,"),
       (T["real"], FILM[3][3], "TECTSOFT can help turn your idea into reality."), (T["end"], FILM[4][3], "So let's build something meaningful.")]
open(P("../../TectSoft_Fitness_One_App_Captions.srt"), "w").write("\n".join(f"{i}\n{ts(a)} --> {ts(b)}\n{x}\n" for i, (a, b, x) in enumerate(CAP, 1)))
print("length", DUR)
