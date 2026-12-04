"""Re-text the reference reel: erase its burned-in text, draw ours, swap the end card, keep its audio.

Usage: python build.py <frames_dir> <out_frames_dir> <out.mp4>
  frames_dir  = PNGs extracted from assets/reference.mp4 (ffmpeg -i reference.mp4 %04d.png)
Needs: opencv-python-headless, numpy, pillow.
"""
import glob, os, subprocess, sys
import cv2, numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
FONT = os.path.join(HERE, "assets/Montserrat.ttf")
MARK = os.path.join(HERE, "assets/tectsoft-mark.png")
WORDMARK = os.path.join(HERE, "assets/tectsoft-wordmark.png")
W, H, SS = 720, 1280, 2  # SS = supersampling for crisp text

QUOTE = ['"Let\'s just give AI a prompt and launch the app.', "It'll take way less time.\""]
ITEMS = [
    "Business requirements analysis", "Process automation", "System architecture",
    "Database design", "Data migration", "UX research & wireframes", "UI design",
    "Front-end development", "Back-end development", "API development", "Integrations",
    "Third-party API integrations", "Authentication & security", "Payment gateway setup",
    "Cloud hosting & DevOps", "QA & automated testing", "Performance & load testing",
    "App Store & Play Store release", "Analytics & monitoring", "Maintenance & updates",
]
# Timeline (frames @30fps) measured from the reference
CLIENT_END, LIST_START, LIST_FULL, CARD_START = 90, 92, 178, 214
# The music opens with "Oooh" (frames 0-40) then "What's that?": the list slide starts on "What's that?".
SLIDE2 = 41  # 1.367s: quietest point between "Oooh" and "What's"
LIST_DONE = LIST_FULL  # all pills shown, same beat as the reference
CARD_AT = CARD_START  # output frame where the end card starts


def src_frame(j):
    """Reference frame (may be fractional) shown at output frame j. The CLIENT slide plays the opening footage.
    The list slide plays the list footage (opening frames would show a ghost of the erased CLIENT text), slowed
    while our list builds so the reference's own erased list never runs below ours, then at normal speed."""
    if j < SLIDE2:
        return j
    if j < LIST_DONE:
        return CLIENT_END + (j - SLIDE2) * (LIST_DONE - CLIENT_END) / (LIST_DONE - SLIDE2)
    return j

PILL_TOP, PILL_PITCH, PILL_H, PILL_FS = 152, 46, 35, 19


def font(size, wght):
    f = ImageFont.truetype(FONT, size * SS)
    f.set_variation_by_axes([wght])
    return f


# brand book (artifact CePDfDWmVTi9BetD89JpLC): Midnight Navy, Logo Blue, Ocean
NAVY, BLUE, OCEAN = (6, 22, 43), (10, 111, 206), (10, 42, 82)


def gradient(size, c0=BLUE, c1=OCEAN):
    """Horizontal Logo Blue -> Ocean fill."""
    w, h = size
    g = Image.new("RGBA", (w, h))
    d = ImageDraw.Draw(g)
    for x in range(w):
        u = x / max(1, w - 1)
        d.line([(x, 0), (x, h)], fill=tuple(round(c0[k] + (c1[k] - c0[k]) * u) for k in range(3)))
    return g


def shadowed_text(lines):
    """[(text, size, wght, center_y, colour)] -> RGBA overlay, text with a dark halo like the reference."""
    txt = Image.new("RGBA", (W * SS, H * SS))
    d = ImageDraw.Draw(txt)
    for s, size, wght, cy, col in lines:
        d.text((W * SS // 2, cy * SS), s, font=font(size, wght), fill=col, anchor="mm",
               stroke_width=2 * SS if col != "white" else SS,
               stroke_fill="white" if col != "white" else (20, 20, 20))  # dark-blue text needs a light edge
    halo = Image.new("RGBA", txt.size, (0, 0, 0, 0))
    halo.putalpha(txt.getchannel("A").filter(ImageFilter.GaussianBlur(4 * SS)).point(lambda a: min(255, a * 0.8)))
    return Image.alpha_composite(halo, txt).resize((W, H), Image.LANCZOS)


def pills(n):
    im = Image.new("RGBA", (W * SS, H * SS))
    d, f = ImageDraw.Draw(im), font(PILL_FS, 700)
    pad, dot, gap = 9 * SS, 18 * SS, 7 * SS
    badge = gradient((dot, dot))
    bmask = Image.new("L", (dot, dot), 0)
    ImageDraw.Draw(bmask).ellipse([0, 0, dot - 1, dot - 1], fill=255)
    for i, s in enumerate(ITEMS[:n]):
        cy = (PILL_TOP + i * PILL_PITCH + PILL_H / 2) * SS
        tw = d.textlength(s, font=f)
        x0 = W * SS / 2 - (pad + dot + gap + tw + pad) / 2
        d.rounded_rectangle([x0, cy - PILL_H * SS / 2, W * SS - x0, cy + PILL_H * SS / 2], radius=5 * SS, fill="white")
        bx, by = round(x0 + pad), round(cy - dot / 2)
        im.paste(badge, (bx, by), bmask)  # blue check badge
        d.line([(bx + dot * .27, by + dot * .52), (bx + dot * .44, by + dot * .68), (bx + dot * .74, by + dot * .34)],
               fill="white", width=round(2.2 * SS), joint="curve")
        d.text((x0 + pad + dot + gap, cy), s, font=f, fill=NAVY, anchor="lm")
    return im.resize((W, H), Image.LANCZOS)


URL, EMAIL = "tectsoft.com", "hello@tectsoft.com"
# End card timing, in frames from CARD_START. The reference card is silent, so ours runs longer than its 0.73s.
CARD_LEN, TYPE_AT, TYPE_STEP = 75, 8, 2
EMAIL_AT = TYPE_AT + len(URL) * TYPE_STEP + 4
BTN_AT = EMAIL_AT + 6
PLATE_FROM = CLIENT_END - CARD_LEN  # opening footage frames reused behind the card


def art_for_light_bg(path, width):  # logo artwork with its white parts turned navy, blue parts Logo Blue
    art = Image.open(path).convert("RGBA")
    art = art.resize((width * SS, round(art.height * width / art.width) * SS), Image.LANCZOS)
    px = np.array(art)
    white = (px[..., 0] > 200) & (px[..., 1] > 200) & (px[..., 2] > 200)
    px[white, :3] = NAVY
    px[~white, :3] = BLUE  # logo gradient -> solid Logo Blue (brand book: T and TECT only)
    return Image.fromarray(px)


def icon(kind, size):
    """Line icon in Logo Blue: 'globe' (website) or 'mail' (email)."""
    im = Image.new("RGBA", (size, size))
    d, lw, r = ImageDraw.Draw(im), round(size * 0.08), size / 2
    if kind == "globe":
        m = lw / 2
        d.ellipse([m, m, size - m, size - m], outline=BLUE, width=lw)
        d.ellipse([size * .3, m, size * .7, size - m], outline=BLUE, width=lw)
        for dy in (0, -r * .45, r * .45):  # equator + two latitude chords
            half = (r * r - dy * dy) ** .5 - lw
            d.line([(r - half, r + dy), (r + half, r + dy)], fill=BLUE, width=lw)
    else:
        top, bot = size * .2, size * .8
        d.rounded_rectangle([lw / 2, top, size - lw / 2, bot], radius=size * .1, outline=BLUE, width=lw)
        d.line([(lw, top + lw), (r, size * .52), (size - lw, top + lw)], fill=BLUE, width=lw, joint="curve")
    return im


def end_card_layers():
    """Static logo block + positions for the animated rows (all at SS scale)."""
    w, h = W * SS, H * SS
    im = Image.new("RGBA", (w, h))
    d = ImageDraw.Draw(im)

    def paste(path, width, y):
        art = art_for_light_bg(path, width)
        im.alpha_composite(art, ((w - art.width) // 2, y * SS))
        return y + art.height // SS

    cx = w // 2
    y = paste(MARK, 200, 330)
    y = paste(WORDMARK, 427, y + 37)
    y += 32
    im.alpha_composite(gradient((70 * SS, 3 * SS)), (cx - 35 * SS, y * SS))
    y += 25
    tag = "YOUR VISION. OUR TECHNOLOGY."
    tf = font(19, 600)
    spacing = 0.3 * 19 * SS
    widths = [d.textlength(ch, font=tf) for ch in tag]
    x = cx - (sum(widths) + spacing * (len(tag) - 1)) / 2
    for ch, cw in zip(tag, widths):  # letter-spaced caps
        d.text((x, (y + 10) * SS), ch, font=tf, fill=NAVY, anchor="lm")
        x += cw + spacing
    y += 20 + 72
    return im, y  # y = centre of the website row


def row(layer, kind, text, cy, f, full_text=None, caret=False):
    """Icon + text, centred on the *finished* text so typing grows rightwards without shifting."""
    d = ImageDraw.Draw(layer)
    isz, gap = 30 * SS, 12 * SS
    full_w = d.textlength(full_text or text, font=f)
    x0 = (W * SS - (isz + gap + full_w)) / 2
    layer.alpha_composite(icon(kind, isz), (round(x0), round(cy - isz / 2)))
    tx = x0 + isz + gap
    d.text((tx, cy), text, font=f, fill=NAVY, anchor="lm")
    if caret:
        cxp = tx + d.textlength(text, font=f) + 3 * SS
        d.rectangle([cxp, cy - 15 * SS, cxp + 3 * SS, cy + 15 * SS], fill=BLUE)


def faded(layer, a):
    layer.putalpha(layer.getchannel("A").point(lambda v: round(v * a)))
    return layer


def ease(c, at, n=6):  # 0..1 ease-out over n frames starting at frame `at`
    u = min(1.0, max(0.0, (c - at) / n))
    return 1 - (1 - u) ** 3


def card_frame(c, static, url_y):
    """End-card overlay for card frame c (0-based)."""
    w, h = W * SS, H * SS
    out = faded(static.copy(), min(1.0, (c + 1) / 4))
    if c >= TYPE_AT - 2:  # website row: icon first, then the URL types out
        n = max(0, min(len(URL), (c - TYPE_AT) // TYPE_STEP + 1))
        typing = n < len(URL)
        caret = typing or (c // 8) % 2 == 0  # solid while typing, then blinks
        layer = Image.new("RGBA", (w, h))
        row(layer, "globe", URL[:n], url_y * SS, font(28, 700), full_text=URL, caret=caret)
        out.alpha_composite(faded(layer, ease(c, TYPE_AT - 2, 3)))
    for at, dy, draw in (
        (EMAIL_AT, 50, lambda L, y: row(L, "mail", EMAIL, y, font(25, 600))),
        (BTN_AT, 112, None),
    ):
        a = ease(c, at)
        if a <= 0:
            continue
        layer = Image.new("RGBA", (w, h))
        y = (url_y + dy + 10 * (1 - a)) * SS  # small rise as it appears
        if draw:
            draw(layer, y)
        else:
            btn = gradient((374 * SS, 62 * SS))
            bm = Image.new("L", btn.size, 0)
            ImageDraw.Draw(bm).rounded_rectangle([0, 0, btn.width - 1, btn.height - 1], radius=9 * SS, fill=255)
            btn.putalpha(bm)
            layer.alpha_composite(btn, (w // 2 - btn.width // 2, round(y)))
            ImageDraw.Draw(layer).text((w // 2, y + 31 * SS), "TALK TO US TODAY", font=font(22, 800),
                                       fill="white", anchor="mm")
        out.alpha_composite(faded(layer, a))
    return out.resize((W, H), Image.LANCZOS)


FROST = (240, 248, 255)  # faint icy-blue wash over the footage


def frosted(bgr, k):
    """Footage made see-through: softened, then washed with FROST. k ramps 0..1 into the card."""
    soft = cv2.GaussianBlur(bgr, (0, 0), 1 + 3 * k)
    rgb = cv2.cvtColor(soft, cv2.COLOR_BGR2RGB).astype(np.float32)
    a = 0.66 * k
    rgb = rgb * (1 - a) + np.array(FROST, np.float32) * a
    return Image.fromarray(rgb.astype(np.uint8)).convert("RGBA")


def old_text_mask(g, i):
    m = np.zeros_like(g)
    if i < CLIENT_END:  # "CLIENT:" + quote block
        y0, y1, x0, x1, thr, k = 500, 700, 40, 680, 225, 9
    else:  # white pills
        y0, y1, x0, x1, thr, k = 130, 1000, 90, 630, 240, 5
    r = (g[y0:y1, x0:x1] >= thr).astype(np.uint8) * 255
    r = cv2.morphologyEx(r, cv2.MORPH_CLOSE, np.ones((15, 15), np.uint8))  # fill letters inside pills/strokes
    m[y0:y1, x0:x1] = cv2.dilate(r, np.ones((k, k), np.uint8))
    return m


def main(src, dst, out_mp4):
    os.makedirs(dst, exist_ok=True)
    frames = sorted(glob.glob(os.path.join(src, "*.png")))
    assert len(frames) > CARD_START, "reference frames missing"
    client = shadowed_text([("CLIENT:", 46, 800, 553, BLUE), (QUOTE[0], 25, 700, 624, "white"),
                            (QUOTE[1], 25, 700, 656, "white")])
    (static, url_y), pill_cache = end_card_layers(), {}
    step = (LIST_DONE - SLIDE2) / len(ITEMS)

    def clean(si):  # reference frame with its burned-in text erased
        bgr = cv2.imread(frames[si])
        m = old_text_mask(cv2.cvtColor(bgr, cv2.COLOR_BGR2GRAY), si)
        return cv2.inpaint(bgr, m, 7, cv2.INPAINT_TELEA) if m.any() else bgr

    cache = {}

    def clean_at(x):  # fractional frame: blend the two neighbours so slowed footage stays smooth
        a, u = int(x), x - int(x)
        for si in {a, min(a + 1, CARD_START - 1)}:
            if si not in cache:
                cache[si] = clean(si)
        return cache[a] if u < 1e-6 else cv2.addWeighted(cache[a], 1 - u, cache[min(a + 1, CARD_START - 1)], u, 0)

    for i in range(CARD_AT):
        bgr = clean_at(src_frame(i))
        out = Image.fromarray(cv2.cvtColor(bgr, cv2.COLOR_BGR2RGB)).convert("RGBA")
        if i < SLIDE2:
            out = Image.alpha_composite(out, client)
        else:
            n = min(len(ITEMS), int((i - SLIDE2) / step) + 1)
            if n not in pill_cache:
                pill_cache[n] = pills(n)
            out = Image.alpha_composite(out, pill_cache[n])
        out.convert("RGB").save(os.path.join(dst, f"{i:04d}.png"))
    for c in range(CARD_LEN):
        # the reference card has no footage: reuse the opening stretch, whose erased text was only thin strokes
        # (the list stretch has big erased patches that show through the frost)
        i = CARD_AT + c
        bg = frosted(clean(PLATE_FROM + c), min(1.0, (c + 1) / 6))
        Image.alpha_composite(bg, card_frame(c, static, url_y)).convert("RGB").save(os.path.join(dst, f"{i:04d}.png"))
    assert int((LIST_DONE - 1 - SLIDE2) / step) + 1 == len(ITEMS), "list must be complete by LIST_DONE"
    assert all(CLIENT_END <= src_frame(j) < CARD_START for j in range(SLIDE2, CARD_AT)), "list uses list footage"
    encode(dst, out_mp4)


def encode(frames_dir, out_mp4):
    """Frames + the reference's music (silent after the list, padded) + a soft key click per typed character."""
    total = (CARD_AT + CARD_LEN) / 30
    clicks = [(CARD_AT + TYPE_AT + k * TYPE_STEP) / 30 for k in range(len(URL))]
    graph = f"[1:a]apad=whole_dur={total}[m];"
    graph += f"[2:a]volume=0.5,asplit={len(clicks)}" + "".join(
        f"[k{k}]" for k in range(len(clicks))) + ";"
    graph += "".join(f"[k{k}]adelay={round(t * 1000)}:all=1[d{k}];" for k, t in enumerate(clicks))
    graph += "[m]" + "".join(f"[d{k}]" for k in range(len(clicks))) + f"amix=inputs={len(clicks) + 1}:normalize=0[a]"
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-framerate", "30", "-i", os.path.join(frames_dir, "%04d.png"),
                    "-i", os.path.join(HERE, "assets/reference.mp4"), "-i", os.path.join(HERE, "assets/key-press.mp3"),
                    "-filter_complex", graph, "-map", "0:v", "-map", "[a]", "-c:v", "libx264", "-crf", "17",
                    "-preset", "slow", "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "192k", "-t", str(total),
                    "-movflags", "+faststart", out_mp4], check=True)


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2], sys.argv[3])
