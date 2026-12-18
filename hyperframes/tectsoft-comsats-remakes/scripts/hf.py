"""Shared pieces for the COMSATS remake reels: project scaffold, media links, TECTSOFT end card.

Each reel's build script calls write_project(...) with its own markup, CSS and GSAP code; this writes
<reel>/index.html plus the HyperFrames project files and hard-links the media it uses into <reel>/assets.
"""
import json, os, re, shutil

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
MEDIA = os.path.join(ROOT, "media")
BRAND = os.path.join(ROOT, "..", "tectsoft-growth-calling", "assets", "images")
FONTS = os.path.join(ROOT, "fonts")
W, H = 1080, 1920

FONT_FACES = {
    "Fraunces": "Fraunces.ttf",
    "Cinzel": "Cinzel.ttf",
    "Gochi Hand": "GochiHand.ttf",
}


def link(src, dst):
    os.makedirs(os.path.dirname(dst), exist_ok=True)
    if os.path.exists(dst):
        os.remove(dst)
    os.link(src, dst)


def media_refs(html):
    """Every assets/... path the page uses."""
    return sorted(set(re.findall(r"assets/[A-Za-z0-9_./-]+\.(?:jpg|png|mp4|wav|ttf)", html)))


ENDCARD_CSS = """
#end { position: absolute; inset: 0; z-index: 50; background: linear-gradient(180deg, #0b2547 0%, #06162b 55%, #040d1c 100%); }
#end .in { position: absolute; left: 0; right: 0; top: 760px; display: flex; flex-direction: column; align-items: center; }
#ec-mark { width: 190px; height: auto; }
#ec-word { width: 560px; height: auto; margin-top: 34px; clip-path: inset(0 100% 0 0); }
#ec-rule { width: 420px; height: 3px; background: #3c94dd; margin-top: 44px; transform-origin: 50% 50%; }
#ec-url { margin-top: 40px; font: 500 46px/1 "Inter", sans-serif; color: #ffffff; letter-spacing: 0.01em; height: 56px; }
#ec-caret { display: inline-block; width: 3px; height: 46px; background: #3c94dd; margin-left: 4px; vertical-align: -6px; }
#ec-mail { margin-top: 18px; font: 400 34px/1 "Inter", sans-serif; color: #d5e2f1; letter-spacing: 0.02em; }
"""


def endcard_html(start, dur):
    return f"""
    <div id="end" class="clip" data-start="{start}" data-duration="{dur}" data-track-index="40">
      <div class="in">
        <img id="ec-mark" src="assets/brand/tectsoft-mark.png" alt="TECTSOFT logo mark" />
        <img id="ec-word" src="assets/brand/tectsoft-wordmark.png" alt="TECTSOFT" />
        <div id="ec-rule"></div>
        <div id="ec-url"><span id="ec-urltxt"></span><span id="ec-caret"></span></div>
        <div id="ec-mail">hello@tectsoft.com</div>
      </div>
    </div>"""


def endcard_js(start, dur):
    """Mark settles, wordmark wipes in, rule draws, URL types; everything lands well before the cut."""
    fast = dur < 2.2
    k = 0.55 if fast else 0.8
    return f"""
      (() => {{
        const E = {start}, K = {k};
        tl.fromTo("#ec-mark", {{ scale: 0.88, opacity: 0 }}, {{ scale: 1, opacity: 1, duration: 0.35 * K, ease: "power3.out" }}, E + 0.05);
        tl.to("#ec-word", {{ clipPath: "inset(0 0% 0 0)", duration: 0.45 * K, ease: "power3.inOut" }}, E + 0.25 * K);
        tl.fromTo("#ec-rule", {{ scaleX: 0 }}, {{ scaleX: 1, duration: 0.35 * K, ease: "power3.out" }}, E + 0.55 * K);
        tl.fromTo("#ec-mail", {{ opacity: 0 }}, {{ opacity: 1, duration: 0.3 * K }}, E + 0.7 * K);
        const URL = "tectsoft.com";
        let t = E + 0.6 * K;
        for (let i = 1; i <= URL.length; i++) {{ tl.set("#ec-urltxt", {{ textContent: URL.slice(0, i) }}, t); t += 0.045 * K; }}
        tl.to("#ec-caret", {{ opacity: 0, duration: 0.01, repeat: 3, yoyo: true, repeatDelay: 0.22 }}, t + 0.1);
      }})();"""


def font_faces(css_and_html):
    out = []
    for fam, f in FONT_FACES.items():
        if f'"{fam}"' in css_and_html:
            out.append(f'@font-face {{ font-family: "{fam}"; src: url("assets/fonts/{f}"); font-weight: 100 900; }}')
    return "\n".join(out)


def write_project(name, *, dur, body, css="", js="", audio="", w=W, h=H, endcard=None, bg="#000"):
    """endcard=(start, dur) adds the TECTSOFT end card on top."""
    d = os.path.join(ROOT, name)
    os.makedirs(d, exist_ok=True)
    if endcard:
        body += endcard_html(*endcard)
        css += ENDCARD_CSS
        js += endcard_js(*endcard)
    if audio:
        body += f'\n    <audio id="music" class="clip" src="assets/audio/{audio}" data-start="0" data-duration="{dur}" data-track-index="60" data-volume="1"></audio>'
    faces = font_faces(css + body)
    html = f"""<!doctype html>
<html lang="en">
  <head>
    <meta charset="UTF-8" />
    <meta name="viewport" content="width={w}, height={h}" />
    <script src="https://cdn.jsdelivr.net/npm/gsap@3.15.0/dist/gsap.min.js"></script>
    <style>
      {faces}
      * {{ margin: 0; padding: 0; box-sizing: border-box; }}
      html, body {{ width: {w}px; height: {h}px; overflow: hidden; background: {bg}; }}
      #root {{ position: relative; width: 100%; height: 100%; overflow: hidden; background: {bg}; }}
      .full {{ position: absolute; left: 0; top: 0; width: {w}px; height: {h}px; object-fit: cover; }}
      {css}
    </style>
  </head>
  <body>
    <div id="root" data-composition-id="main" data-start="0" data-duration="{dur}" data-width="{w}" data-height="{h}">
{body}
    </div>
    <script>
      window.__timelines = window.__timelines || {{}};
      const tl = gsap.timeline({{ paused: true }});
{js}
      window.__timelines["main"] = tl;
    </script>
  </body>
</html>
"""
    with open(os.path.join(d, "index.html"), "w") as fh:
        fh.write(html)
    # project files, same as the other TECTSOFT reels
    json.dump({"$schema": "https://hyperframes.heygen.com/schema/hyperframes.json",
               "registry": "https://raw.githubusercontent.com/heygen-com/hyperframes/main/registry",
               "paths": {"blocks": "compositions", "components": "compositions/components", "assets": "assets"},
               "media": {"autoProxy": True}, "authoringSkill": "hyperframes"},
              open(os.path.join(d, "hyperframes.json"), "w"), indent=2)
    json.dump({"id": name, "name": name, "createdAt": "2026-12-18T00:00:00.000Z"}, open(os.path.join(d, "meta.json"), "w"), indent=2)
    json.dump({"name": name, "private": True, "type": "module", "scripts": {
        "dev": "npx --yes hyperframes@0.9.39 preview", "check": "npx --yes hyperframes@0.9.39 check",
        "render": "npx --yes hyperframes@0.9.39 render", "publish": "npx --yes hyperframes@0.9.39 publish"}},
              open(os.path.join(d, "package.json"), "w"), indent=2)
    # media: wipe and re-link only what the page uses
    shutil.rmtree(os.path.join(d, "assets"), ignore_errors=True)
    for ref in media_refs(html):
        rel = ref[len("assets/"):]
        top, rest = rel.split("/", 1)
        src = {"photos": os.path.join(MEDIA, "photos", rest), "clips": os.path.join(MEDIA, "clips", rest),
               "cutouts": os.path.join(MEDIA, "cutouts", rest), "brand": os.path.join(BRAND, rest),
               "fonts": os.path.join(FONTS, rest), "audio": os.path.join(ROOT, "refs", rest),
               "gen": os.path.join(MEDIA, "gen", rest)}[top]
        link(src, os.path.join(d, "assets", rel))
    return d
