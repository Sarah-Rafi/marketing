"""One-off generator: writes compositions/search.html in the nude / isometric look.
Usage: python3 build_search.py <project dir>. Keeps every beat of the light-blue timeline (versions/light-blue)."""
import re
import sys

PROJ = sys.argv[1]
old = open(f"{PROJ}/versions/light-blue/compositions/search.html").read()
script = old[old.index("  <script>"): old.index("</template>")]

# ── Palette: nude neutrals + soft brights. No darks.
INK, INK2, INK3 = "#3b2f28", "#8c7b6e", "#a8988b"
CORAL, TERRA, MUSTARD, SAGE, BLUSH, DUSTY, PEACH, LILAC = "#e9875f", "#e07a5f", "#f0c05a", "#9cc08e", "#e8b4a8", "#4c6fa6", "#f4d9c6", "#b8a9d9"

# ── Isometric projection for the street scene (svg 1080 x 658, placed at y 1262).
U, OX, OY = 54, 470, 185
def P(gx, gy, z=0):
    return (OX + (gx - gy) * 0.866 * U, OY + (gx + gy) * 0.5 * U - z * U)
def poly(pts, fill, extra=""):
    return f'<polygon points="{" ".join(f"{x:.1f},{y:.1f}" for x, y in pts)}" fill="{fill}"{extra} />'
def quad_front(gx0, gy1, s0, s1, z0, z1, fill, extra=""):  # rectangle on a front face (plane gy = gy1)
    return poly([P(gx0 + s0, gy1, z0), P(gx0 + s1, gy1, z0), P(gx0 + s1, gy1, z1), P(gx0 + s0, gy1, z1)], fill, extra)
def quad_right(gx1, gy0, s0, s1, z0, z1, fill):  # rectangle on a right face (plane gx = gx1)
    return poly([P(gx1, gy0 + s0, z0), P(gx1, gy0 + s1, z0), P(gx1, gy0 + s1, z1), P(gx1, gy0 + s0, z1)], fill)

def shop(gx0, gy0, w, d, h, top, front, right, awn, win, door="#b98b6e", awn2="#fffaf4"):
    gx1, gy1 = gx0 + w, gy0 + d
    out = [
        poly([P(gx1, gy0, 0), P(gx1, gy1, 0), P(gx1, gy1, h), P(gx1, gy0, h)], right),
        poly([P(gx0, gy1, 0), P(gx1, gy1, 0), P(gx1, gy1, h), P(gx0, gy1, h)], front),
        poly([P(gx0, gy0, h), P(gx1, gy0, h), P(gx1, gy1, h), P(gx0, gy1, h)], top),
        # parapet lip
        poly([P(gx0, gy1, h), P(gx1, gy1, h), P(gx1, gy1, h + 0.12), P(gx0, gy1, h + 0.12)], top),
        poly([P(gx1, gy0, h), P(gx1, gy1, h), P(gx1, gy1, h + 0.12), P(gx1, gy0, h + 0.12)], right),
    ]
    out += shop_face(gx0, gy0, w, d, h, awn, win, door, awn2)
    return out

def shop_face(gx0, gy0, w, d, h, awn, win, door, awn2="#fffaf4"):
    gx1, gy1 = gx0 + w, gy0 + d
    out = [
        quad_front(gx0, gy1, 0.22, 0.85, 0.55, 1.25, win, ' stroke="#ffffff" stroke-width="3"'),
        quad_front(gx0, gy1, w - 0.85, w - 0.22, 0.55, 1.25, win, ' stroke="#ffffff" stroke-width="3"'),
        quad_front(gx0, gy1, w / 2 - 0.22, w / 2 + 0.22, 0, 1.05, door),
        quad_right(gx1, gy0, 0.5, d - 0.5, 0.65, 1.25, win),
    ]
    n = 8  # striped awning across the front
    for k in range(n):
        s0 = 0.1 + (w - 0.2) * k / n
        s1 = 0.1 + (w - 0.2) * (k + 1) / n
        out.append(poly([P(gx0 + s0, gy1, 1.6), P(gx0 + s1, gy1, 1.6), P(gx0 + s1, gy1 + 0.35, 1.38), P(gx0 + s0, gy1 + 0.35, 1.38)], awn if k % 2 == 0 else awn2))
    return out

def person(pid, gx, gy, body, skin):
    x, y = P(gx, gy)
    return (f'<g transform="translate({x:.1f},{y:.1f})"><g id="{pid}">'
            f'<ellipse cx="0" cy="0" rx="9" ry="4" fill="rgba(90,60,40,0.16)" />'
            f'<rect x="-7" y="-24" width="14" height="22" rx="7" fill="{body}" />'
            f'<circle cx="0" cy="-31" r="7" fill="{skin}" /></g></g>')

def bubble(bid, x, y, icon, col, bg):
    return (f'<g transform="translate({x:.1f},{y:.1f})"><g id="{bid}">'
            f'<circle r="18" fill="{bg}" stroke="{col}" stroke-width="3" />'
            f'<use href="#{icon}" x="-10" y="-10" width="20" height="20" fill="{col}" /></g></g>')

def pin(pid, x, y, col):
    return (f'<g transform="translate({x:.1f},{y:.1f})"><g id="{pid}">'
            f'<path d="M0 0 C-6 -10 -18 -18 -18 -32 A18 18 0 1 1 18 -32 C18 -18 6 -10 0 0 Z" fill="{col}" stroke="#ffffff" stroke-width="3" />'
            f'<circle cx="0" cy="-32" r="7" fill="#ffffff" /></g></g>')

def tree(gx, gy):
    x, y = P(gx, gy)
    return (f'<rect x="{x - 3:.1f}" y="{y - 22:.1f}" width="6" height="22" rx="3" fill="#b98b6e" />'
            f'<circle cx="{x:.1f}" cy="{y - 34:.1f}" r="17" fill="#a9c79b" /><circle cx="{x - 6:.1f}" cy="{y - 39:.1f}" r="7" fill="#c3dbb6" />')

G0, G1, D0, D1 = 0, 9, 0, 6
iso = []
# ground slab
iso.append(poly([P(G1, D0, 0), P(G1, D1, 0), P(G1, D1, -0.45), P(G1, D0, -0.45)], "#dcc6af"))
iso.append(poly([P(G0, D1, 0), P(G1, D1, 0), P(G1, D1, -0.45), P(G0, D1, -0.45)], "#e6d3bf"))
iso.append(poly([P(G0, D0), P(G1, D0), P(G1, D1), P(G0, D1)], "#f1e4d4"))
# sidewalk + road + dashes
iso.append(poly([P(G0, 3.0), P(G1, 3.0), P(G1, 3.6), P(G0, 3.6)], "#f8efe5"))
iso.append(poly([P(G0, 3.6), P(G1, 3.6), P(G1, 5.2), P(G0, 5.2)], "#e2d0bd"))
for k in range(9):
    iso.append(poly([P(0.3 + k, 4.36), P(0.8 + k, 4.36), P(0.8 + k, 4.44), P(0.3 + k, 4.44)], "#fbf5ee"))
# shops: two rivals (peach, sage) and yours (blush; grey until optimised)
iso.append('<g id="shopA">' + "".join(shop(0.5, 0.6, 2.4, 2.4, 2.0, "#f9e7da", PEACH, "#e9c3a8", TERRA, "#ffe7a8")) + "</g>")
iso.append('<g id="shopB">' + "".join(shop(3.3, 0.6, 2.4, 2.4, 2.4, "#e3eed9", "#cfe0c3", "#b9d0aa", MUSTARD, "#ffe7a8")) + "</g>")
gx_y = 6.2
iso.append('<g id="y-glow">' + f'<ellipse cx="{P(7.4, 3.3)[0]:.1f}" cy="{P(7.4, 3.3)[1]:.1f}" rx="120" ry="46" fill="rgba(233,135,95,0.35)" />' + "</g>")
iso.append('<g id="shopY">' + "".join(shop(gx_y, 0.6, 2.4, 2.4, 2.0, "#ece6e1", "#e1d9d2", "#d3c9c0", "#cfc5bb", "#d9cfc6", "#c4b8ad", "#ece6e1"))
           + '<g id="y-on">' + "".join(shop(gx_y, 0.6, 2.4, 2.4, 2.0, "#f9e9e6", "#f2d3cd", "#e5bcb4", CORAL, "#ffe7a8")) + "</g></g>")
iso.append(tree(0.15, 3.3))
iso.append(tree(2.95, 3.3))
iso.append(tree(5.95, 3.3))
# people: three on the street from the start (walk into the rivals), three come to you after the climb
PEOPLE = [("p1", 0.8, 4.7, CORAL, "#e9c2a6"), ("p2", 2.6, 4.9, DUSTY, "#c99a7a"), ("p3", 5.9, 4.5, MUSTARD, "#8d6449"),
          ("p4", 8.7, 4.8, SAGE, "#e9c2a6"), ("p5", 8.2, 5.0, LILAC, "#c99a7a"), ("p6", 4.8, 4.9, TERRA, "#e9c2a6")]
iso += [person(*p) for p in PEOPLE]
# icon bubbles above roofs, empty bubble, pins
ICONS = [("i-ph", "#5e9e6e", "#eaf4e6"), ("i-cu", "#4c7fc0", "#e6eef8"), ("i-pe", "#d9694a", "#fbe9e2")]
# One row of bubbles per shop, nudged apart so neighbouring rows never touch; each shop's pin sits above its row.
ROW = {}
for name, gxm, h, dx, dy in (("A", 1.7, 2.0, -28, -74), ("B", 4.5, 2.4, 28, -58), ("Y", 7.4, 2.0, 0, -62)):
    cx, cy = P(gxm, 1.8, h)
    ROW[name] = (cx + dx, cy + dy)
    for k, (ic, col, bg) in enumerate(ICONS):
        iso.append(bubble(f"b{name}{k + 1}", cx + dx + (k - 1) * 44, cy + dy - (6 if k == 1 else 0), ic, col, bg))
cx, cy = P(7.4, 1.8, 2.0)
iso.append(f'<g transform="translate({cx:.1f},{cy - 62:.1f})"><g id="y-empty"><circle r="24" fill="#fbf5ee" stroke="#c4b8ad" stroke-width="3" stroke-dasharray="6 6" /></g></g>')
for name, col in (("A", TERRA), ("B", TERRA), ("Y", CORAL)):
    x, y = ROW[name]
    iso.append(pin(f"pin{name}", x, y - 34, col))
ISO_SVG = '<svg id="iso" viewBox="0 0 1080 658" data-layout-ignore>' + "".join(iso) + "</svg>"

# small floating cubes for the top band (decoration only)
def cube(cx, cy, s, top, left, right):
    h = s * 0.866
    return (poly([(cx, cy - s), (cx + h, cy - s / 2), (cx, cy), (cx - h, cy - s / 2)], top)
            + poly([(cx - h, cy - s / 2), (cx, cy), (cx, cy + s), (cx - h, cy + s / 2)], left)
            + poly([(cx + h, cy - s / 2), (cx, cy), (cx, cy + s), (cx + h, cy + s / 2)], right))
TOP_SVG = ('<svg id="tops" viewBox="0 0 1080 200" data-layout-ignore>' + cube(96, 110, 34, "#f9e2d6", "#f1c9b5", "#e7b49d")
           + cube(170, 62, 18, "#fbefcc", "#f3d98f", "#ebc86a") + cube(986, 120, 30, "#e6f0de", "#cfe2c2", "#b9d0aa")
           + cube(918, 58, 16, "#ece6f6", "#d6ccef", "#c3b5e6") + "</svg>")

# ── Result cards: realistic but fictional businesses.
TOPS = {k: (k - 1) * 136 for k in range(1, 11)} | {11: 1450, 12: 1586, 13: 1722, 15: 1994, 16: 2130}
BIZ = {1: ("Brightway Services", "brightway.co"), 2: ("Nova Home Care", "novahome.com"), 3: ("Urban Fix Co.", "urbanfix.com"),
       4: ("Peak Pro Team", "peakpro.co"), 5: ("Maple &amp; Main", "maplemain.com"), 6: ("Swift Local", "swiftlocal.com"),
       7: ("Harbor Experts", "harborexperts.com"), 8: ("Cedar Works", "cedarworks.co"), 9: ("Sunline Studio", "sunline.studio"),
       10: ("Northside Help", "northsidehelp.com"), 11: ("Oak Street Co.", "oakstreet.co"), 12: ("Lumen Services", "lumen.services"),
       13: ("Fern &amp; Field", "fernfield.com"), 15: ("Coastal Care", "coastalcare.co"), 16: ("Willow Crew", "willowcrew.com")}
FAV = ["#e8a87c", "#9cc08e", "#f0c05a", "#d4a5a5", "#8fb3d9", "#c9b79c", "#b8a9d9", "#e59a8c", "#a3c4bc", "#e6b89c"]
SN = [70, 58, 76, 52, 66, 60, 72, 56, 64, 62, 68, 54, 74, 0, 58, 66]
STARS = {6: 4, 7: 3, 8: 4, 9: 3, 10: 4}
star = '<svg{c}><use href="#i-st" /></svg>'
slots = '<div class="slots"><span class="slot"><svg><use href="#i-ph" /></svg></span><span class="slot"><svg><use href="#i-cu" /></svg></span><span class="slot"><svg><use href="#i-pe" /></svg></span></div>'
cards = []
for k in range(1, 17):
    if k == 14:
        cards.append(
            '          <!-- Your business: starts at rank 14 on page 2, climbs to rank 1 at 27.2 s. -->\n'
            '          <div id="you" class="card" style="top: 1858px"><span id="ryou" class="rk">14</span><i class="fav" style="background: #e9875f">Y</i>'
            '<div class="ln"><span class="url">yourbusiness.com</span><span class="nm">Your business</span>'
            '<div class="stars">' + "".join(star.format(c="") for _ in range(5)) + "</div></div>"
            '<div id="you-site"><i></i><i style="width: 80%"></i><i style="width: 60%"></i></div>' + slots + "</div>")
        continue
    name, url = BIZ[k]
    rk = f'<span id="r{k}" class="rk">{k:02d}</span>' if k <= 13 else f'<span class="rk">{k:02d}</span>'
    third = ('<div class="stars">' + "".join(star.format(c=' class="on"' if i < STARS[k] else "") for i in range(5)) + "</div>") if k in STARS else f'<b class="sn" style="width: {SN[k - 1]}%"></b>'
    letter = re.sub(r"&amp;", "&", name)[0]
    cards.append(f'          <div id="c{k}" class="card" style="top: {TOPS[k]}px">{rk}<i class="fav" style="background: {FAV[k % len(FAV)]}">{letter}</i>'
                 f'<div class="ln"><span class="url">{url}</span><span class="tt">{name}</span>{third}</div>{slots}</div>')

CSS = f"""  <style>
    #root {{
      position: absolute;
      inset: 0;
      overflow: hidden;
      font-family: "Inter", sans-serif;
      color: {INK};
      background-color: #f8f0e7;
      background-image: radial-gradient(#ead9c8 2px, transparent 2.5px), linear-gradient(180deg, #fbf5ee 0%, #f3e6d8 100%);
      background-size: 54px 54px, 100% 100%;
    }}
    #s-glow {{
      position: absolute;
      left: 60px;
      top: 120px;
      width: 960px;
      height: 700px;
      border-radius: 50%;
      background: radial-gradient(ellipse, rgba(232, 168, 124, 0.26) 0%, transparent 68%);
    }}
    #s-floor {{
      position: absolute;
      left: 40px;
      right: 40px;
      bottom: -120px;
      height: 700px;
      border-radius: 50%;
      background: radial-gradient(ellipse, rgba(156, 192, 142, 0.22) 0%, transparent 66%);
    }}
    #tops {{
      position: absolute;
      left: 0;
      top: 0;
      width: 1080px;
      height: 200px;
    }}
    #iso {{
      position: absolute;
      left: 0;
      top: 1262px;
      width: 1080px;
      height: 658px;
    }}
    /* A real-feeling (unbranded) browser + search page. */
    #panel {{
      position: absolute;
      left: 80px;
      top: 196px;
      width: 920px;
      height: 866px;
      border-radius: 34px;
      background: #fffdfa;
      border: 2px solid #eadccd;
      box-shadow: 0 30px 70px rgba(120, 80, 50, 0.16), 0 0 0 10px rgba(255, 253, 250, 0.45);
      overflow: hidden;
    }}
    #chrome {{
      position: absolute;
      left: 0;
      right: 0;
      top: 0;
      height: 56px;
      background: #f6ece2;
      border-bottom: 2px solid #eadccd;
      display: flex;
      align-items: center;
      gap: 12px;
      padding: 0 24px;
    }}
    #chrome i {{
      width: 16px;
      height: 16px;
      border-radius: 50%;
    }}
    #addr {{
      margin-left: 40px;
      width: 560px;
      height: 32px;
      border-radius: 16px;
      background: #fffaf4;
      border: 2px solid #eadccd;
      display: flex;
      align-items: center;
      gap: 10px;
      padding: 0 14px;
    }}
    #addr b {{
      display: block;
      height: 10px;
      border-radius: 5px;
      background: #e3d3c3;
    }}
    #sbar {{
      position: absolute;
      left: 30px;
      right: 30px;
      top: 72px;
      height: 92px;
      border-radius: 46px;
      background: #fffaf4;
      border: 2px solid #e6d6c6;
      box-shadow: 0 6px 18px rgba(120, 80, 50, 0.08);
      display: flex;
      align-items: center;
      gap: 22px;
      padding: 0 34px;
      font-size: 40px;
      font-weight: 500;
      color: {INK};
    }}
    #sbar > svg {{
      width: 40px;
      height: 40px;
      flex: none;
    }}
    #q-caret {{
      width: 4px;
      height: 46px;
      margin-left: -18px;
      background: {TERRA};
    }}
    #mic {{
      margin-left: auto;
    }}
    #tabs {{
      position: absolute;
      left: 52px;
      right: 30px;
      top: 178px;
      height: 52px;
      display: flex;
      gap: 34px;
      font-size: 28px;
      font-weight: 600;
      color: {INK2};
    }}
    #tabs span {{
      padding-top: 6px;
    }}
    #tabs .on {{
      color: {INK};
      border-bottom: 5px solid {TERRA};
    }}
    #view {{
      position: absolute;
      left: 0;
      right: 0;
      top: 238px;
      bottom: 0;
      overflow: hidden;
      border-top: 2px solid #f0e4d8;
      -webkit-mask-image: linear-gradient(to bottom, transparent 0, #000 22px, #000 88%, transparent 100%);
      mask-image: linear-gradient(to bottom, transparent 0, #000 22px, #000 88%, transparent 100%);
    }}
    #list {{
      position: absolute;
      left: 30px;
      top: 20px;
      width: 860px;
      height: 2300px;
      transform-origin: 50% 0;
    }}
    .card {{
      position: absolute;
      left: 0;
      width: 860px;
      height: 118px;
      border-radius: 24px;
      background: #ffffff;
      border: 2px solid #f0e4d8;
      box-shadow: 0 4px 12px rgba(120, 80, 50, 0.05);
      display: flex;
      align-items: center;
      gap: 20px;
      padding: 0 22px 0 20px;
      z-index: 1;
    }}
    .rk {{
      width: 48px;
      flex: none;
      font-weight: 800;
      font-size: 28px;
      color: #9a887a;
      font-variant-numeric: tabular-nums;
    }}
    .fav {{
      width: 52px;
      height: 52px;
      flex: none;
      border-radius: 50%;
      display: flex;
      align-items: center;
      justify-content: center;
      font-style: normal;
      font-weight: 800;
      font-size: 26px;
      color: #ffffff;
    }}
    .ln {{
      flex: 1;
      min-width: 0;
      display: flex;
      flex-direction: column;
      gap: 6px;
    }}
    .url {{
      font-size: 21px;
      color: {INK2};
      white-space: nowrap;
    }}
    .tt {{
      font-size: 28px;
      font-weight: 700;
      color: {DUSTY};
      white-space: nowrap;
    }}
    .sn {{
      display: block;
      height: 12px;
      border-radius: 6px;
      background: #efe4d9;
      margin-top: 4px;
    }}
    .stars {{
      display: flex;
      gap: 3px;
      height: 22px;
    }}
    .stars svg {{
      width: 22px;
      height: 22px;
      fill: #eadfd3;
    }}
    .stars svg.on {{
      fill: #f2b33d;
    }}
    .slots {{
      display: flex;
      gap: 12px;
      flex: none;
    }}
    .slot {{
      width: 54px;
      height: 54px;
      border-radius: 50%;
      border: 2px solid #eadccd;
      display: flex;
      align-items: center;
      justify-content: center;
    }}
    .slot svg {{
      width: 26px;
      height: 26px;
      opacity: 0;
    }}
    .slot:nth-child(1) svg {{
      fill: #5e9e6e;
    }}
    .slot:nth-child(2) svg {{
      fill: #4c7fc0;
    }}
    .slot:nth-child(3) svg {{
      fill: #d9694a;
    }}
    #you {{
      z-index: 3;
      border-color: {CORAL};
      background: #fff4ec;
    }}
    #you .nm {{
      font-weight: 800;
      font-size: 30px;
      color: {INK};
    }}
    #you-site {{
      width: 92px;
      height: 66px;
      flex: none;
      border-radius: 10px;
      background: #fbf1e8;
      border: 2px solid #ecd3c2;
      padding: 8px;
      display: flex;
      flex-direction: column;
      gap: 6px;
      opacity: 0;
    }}
    #you-site i {{
      display: block;
      height: 8px;
      border-radius: 4px;
      background: #e8d6c6;
    }}
    #you-site i:first-child {{
      height: 14px;
      background: {CORAL};
    }}
    #div {{
      position: absolute;
      left: 0;
      width: 860px;
      top: 1360px;
      height: 90px;
      display: flex;
      align-items: center;
      justify-content: center;
      z-index: 2;
    }}
    #div::before {{
      content: "";
      position: absolute;
      left: 0;
      right: 0;
      top: 44px;
      border-top: 2px dashed #e3d3c3;
    }}
    #div-pill {{
      position: relative;
      padding: 8px 34px;
      border-radius: 40px;
      background: #f6ece2;
      border: 2px solid #e6d6c6;
      font-weight: 800;
      font-size: 46px;
      letter-spacing: 0.14em;
      color: {INK2};
    }}
    /* Page 2 sits in the shade. */
    #c11,
    #c12,
    #c13,
    #c15,
    #c16 {{
      opacity: 0.45;
    }}
    #beam {{
      position: absolute;
      left: -40px;
      width: 940px;
      top: -40px;
      height: 1420px;
      border-radius: 40px;
      background: radial-gradient(ellipse at 50% 30%, rgba(240, 192, 90, 0.22) 0%, transparent 70%);
      z-index: 0;
      opacity: 0;
    }}
    #scan {{
      position: absolute;
      left: -10px;
      width: 880px;
      top: 1840px;
      height: 10px;
      border-radius: 5px;
      background: {CORAL};
      box-shadow: 0 0 26px 6px rgba(233, 135, 95, 0.4);
      z-index: 4;
      opacity: 0;
    }}
    /* "TECTSOFT can help / we optimize your website": mark + SEO chips over the top of the list. */
    #help {{
      position: absolute;
      left: 0;
      right: 0;
      top: 238px;
      height: 330px;
      display: flex;
      flex-direction: column;
      align-items: center;
      justify-content: center;
      gap: 30px;
      background: linear-gradient(to bottom, rgba(255, 253, 250, 0.97) 74%, rgba(255, 253, 250, 0));
      z-index: 3;
      opacity: 0;
    }}
    #help-mark {{
      height: 150px;
      padding: 20px 24px;
      border-radius: 32px;
      background: #0b2547;
    }}
    #chips {{
      display: flex;
      gap: 16px;
    }}
    .chip {{
      display: flex;
      align-items: center;
      gap: 12px;
      padding: 12px 26px 12px 14px;
      border-radius: 40px;
      background: #fff8f2;
      border: 2px solid #eadccd;
      box-shadow: 0 6px 16px rgba(120, 80, 50, 0.08);
      font-weight: 700;
      font-size: 34px;
      color: {INK};
      white-space: nowrap;
    }}
    .chip svg {{
      width: 38px;
      height: 38px;
    }}
    #s-out {{
      position: absolute;
      inset: 0;
      background: linear-gradient(180deg, #0b2547 0%, #06162b 55%, #040d1c 100%); /* = end card ground */
      z-index: 10;
      opacity: 0;
    }}
    #rip {{
      position: absolute;
      width: 120px;
      height: 120px;
      margin: -60px 0 0 -60px;
      border-radius: 50%;
      border: 4px solid {TERRA};
      z-index: 5;
      opacity: 0;
    }}
    #cur {{
      position: absolute;
      left: 0;
      top: 0;
      width: 64px;
      height: 64px;
      z-index: 6;
      opacity: 0;
    }}
  </style>
"""

CHECK = '<svg viewBox="0 0 38 38"><circle cx="19" cy="19" r="19" fill="{c}" /><path d="M11 19.5 L16.5 25 L27 13.5" fill="none" stroke="#fff" stroke-width="4" stroke-linecap="round" stroke-linejoin="round" /></svg>'
MARKUP = f"""  <div id="root" data-composition-id="search" data-width="1080" data-height="1920" data-composition-variables="[{{&quot;id&quot;:&quot;query&quot;,&quot;type&quot;:&quot;string&quot;,&quot;label&quot;:&quot;Search query&quot;,&quot;default&quot;:&quot;best service near me&quot;}}]">
    <svg width="0" height="0" style="position: absolute">
      <symbol id="i-ph" viewBox="0 0 24 24"><path d="M6.6 10.8a15 15 0 0 0 6.6 6.6l2.2-2.2a1 1 0 0 1 1-.25c1.1.37 2.3.57 3.6.57a1 1 0 0 1 1 1V20a1 1 0 0 1-1 1A17 17 0 0 1 3 4a1 1 0 0 1 1-1h3.5a1 1 0 0 1 1 1c0 1.25.2 2.45.57 3.57a1 1 0 0 1-.25 1z" /></symbol>
      <symbol id="i-cu" viewBox="0 0 24 24"><path d="M5 2.5l14 8.2-6.2 1.6-2.6 6.2z" /></symbol>
      <symbol id="i-pe" viewBox="0 0 24 24"><circle cx="12" cy="7.5" r="4.5" /><path d="M3.5 21.5a8.5 8.5 0 0 1 17 0z" /></symbol>
      <symbol id="i-st" viewBox="0 0 24 24"><path d="M12 2l2.9 6.6 7.1.6-5.4 4.7 1.6 7L12 17.3 5.8 21l1.6-7L2 9.2l7.1-.6z" /></symbol>
    </svg>
    <div id="s-glow"></div>
    <div id="s-floor"></div>
    {TOP_SVG}
    <!-- Isometric street: two rivals on page one, your shop on page two (lights up once optimised). Drawn by an isometric projection, u = {U}px. -->
    {ISO_SVG}
    <div id="panel">
      <div id="chrome"><i style="background: #ee8b6e"></i><i style="background: #f0c05a"></i><i style="background: #9cc08e"></i>
        <div id="addr"><svg viewBox="0 0 30 34" width="14" height="16"><rect x="2" y="14" width="26" height="18" rx="4" fill="#b8a798" /><path d="M8 14 V10 a7 7 0 0 1 14 0 V14" fill="none" stroke="#b8a798" stroke-width="4" /></svg><b style="width: 62%"></b></div>
      </div>
      <div id="sbar">
        <svg viewBox="0 0 40 40"><circle cx="17" cy="17" r="11" fill="none" stroke="{INK2}" stroke-width="4" /><path d="M25 25 L35 35" stroke="{INK2}" stroke-width="4" stroke-linecap="round" /></svg>
        <span id="q-txt"></span><span id="q-caret"></span>
        <svg id="mic" viewBox="0 0 40 40"><rect x="14" y="5" width="12" height="20" rx="6" fill="{TERRA}" /><path d="M9 19 a11 11 0 0 0 22 0 M20 30 V35" fill="none" stroke="{SAGE}" stroke-width="3.5" stroke-linecap="round" /></svg>
      </div>
      <div id="tabs"><span class="on">All</span><span>Maps</span><span>Images</span><span>News</span></div>
      <div id="view" data-layout-allow-overflow data-layout-allow-overlap data-layout-allow-occlusion>
        <div id="list" data-layout-allow-overflow data-layout-allow-overlap>
          <div id="beam"></div>
{chr(10).join(cards)}
          <div id="div"><span id="div-pill">PAGE 2</span></div>
          <div id="scan"></div>
          <div id="rip"></div>
          <svg id="cur" viewBox="0 0 64 64"><path d="M14 6 L14 52 L26 41 L34 58 L42 54 L34 38 L50 38 Z" fill="{INK}" stroke="#ffffff" stroke-width="3.5" stroke-linejoin="round" /></svg>
        </div>
      </div>
      <div id="help">
        <img id="help-mark" src="assets/images/tectsoft-mark.png" alt="TECTSOFT logo mark" />
        <div id="chips">
          <div id="chip1" class="chip">{CHECK.format(c="#7fae70")}Keywords</div>
          <div id="chip2" class="chip">{CHECK.format(c="#e9a93a")}Site speed</div>
          <div id="chip3" class="chip">{CHECK.format(c=CORAL)}Mobile</div>
        </div>
      </div>
    </div>
    <div id="s-out"></div>
  </div>
"""

# ── Timeline: same beats; colours moved to the nude palette.
for a, b in [("#2f7bff", TERRA), ("#eef4ff", "#fff6f0"), ("#e3e8f0", "#f0e4d8"), ("#dce3ee", "#e6d6c6"), ("#6b7486", INK2),
             ("#0f1b2d", INK), ("rgba(47,123,255,", "rgba(233,135,95,"), ("#f5b301", "#f2b33d")]:
    script = script.replace(a, b)
LIT_OLD = script[script.index("      const lit = (sel, at) =>"): script.index("      const tap = ")]
LIT_NEW = """      // Each contact icon has its own colour: calls sage, clicks blue, customers terracotta.
      const LIT = { 1: ["#5e9e6e", "#eaf4e6"], 2: ["#4c7fc0", "#e6eef8"], 3: ["#d9694a", "#fbe9e2"] };
      const lit = (sel, at) => {
        const [c, bg] = LIT[sel.match(/nth-child\\((\\d)\\)/)[1]];
        tl.to(sel, { borderColor: c, backgroundColor: bg, duration: 0.25, ease: "power2.out" }, at);
        tl.fromTo(sel + " svg", { opacity: 0, scale: 0.4 }, { opacity: 1, scale: 1, duration: 0.35, ease: "back.out(2.4)" }, at);
      };
"""
script = script.replace(LIT_OLD, LIT_NEW)

ISO_TL = """      // ── Isometric street, in step with the story (times are the same narration words as above).
      const walk = (id, dx, dy, at, dur = 1.3) => {
        tl.to(id, { x: dx, y: dy, duration: dur, ease: "power1.inOut" }, at);
        tl.to(id, { opacity: 0, duration: 0.25, ease: "power1.in" }, at + dur - 0.2);
      };
      const pop = (ids, at, gap = 0) =>
        tl.fromTo(ids, { opacity: 0, scale: 0.3, transformOrigin: "50% 50%" }, { opacity: 1, scale: 1, duration: 0.4, ease: "back.out(2.4)", stagger: gap }, at);
      const drop = (id, at) => tl.fromTo(id, { opacity: 0, y: -70 }, { opacity: 1, y: 0, duration: 0.7, ease: "bounce.out" }, at);
      tl.set(["#bA1", "#bA2", "#bA3", "#bB1", "#bB2", "#bB3", "#bY1", "#bY2", "#bY3", "#y-empty", "#pinA", "#pinB", "#pinY", "#y-on", "#y-glow"], { opacity: 0 }, 0);
      tl.fromTo("#iso", { opacity: 0, y: 40 }, { opacity: 1, y: 0, duration: 0.7, ease: "power3.out" }, 1.2);
      tl.fromTo(["#shopA", "#shopB", "#shopY"], { y: 30 }, { y: 0, duration: 0.6, ease: "back.out(1.6)", stagger: 0.1 }, 1.35);
      tl.fromTo("#tops", { opacity: 0 }, { opacity: 1, duration: 0.8, ease: "power2.out" }, 0.4);
      // "your business" (9.2): your shop glows; "still invisible" (12.55): it greys out.
      tl.to("#y-glow", { opacity: 1, duration: 0.4, ease: "power2.out" }, 9.55);
      tl.to("#y-glow", { opacity: 0, duration: 0.6, ease: "power2.inOut" }, 12.55);
      tl.to("#shopY", { opacity: 0.5, duration: 0.7, ease: "power2.inOut" }, 12.55);
      // "Page one gets the calls, the clicks, the customers": people walk into the rivals; their bubbles pop.
      pop(["#bA1", "#bB1"], 14.6, 0.06);
      pop(["#bA2", "#bB2"], 15.12, 0.06);
      pop(["#bA3", "#bB3"], 15.68, 0.06);
      walk("#p1", ISO.p1A[0], ISO.p1A[1], 14.5);
      walk("#p2", ISO.p2B[0], ISO.p2B[1], 14.7);
      walk("#p3", ISO.p3B[0], ISO.p3B[1], 15.1);
      // "Page two gets nothing": an empty bubble over your shop shakes no.
      pop("#y-empty", 17.2);
      tl.to("#y-empty", { keyframes: { x: [0, -10, 10, -7, 7, 0] }, duration: 0.45, ease: "none" }, 17.4);
      tl.to("#y-empty", { opacity: 0, duration: 0.3, ease: "power2.in" }, 18.4);
      // "They're just easier to find": map pins drop on the rivals.
      drop("#pinA", 21.05);
      drop("#pinB", 21.2);
      // "We optimize your website": your shop comes back in colour.
      tl.to("#shopY", { opacity: 1, duration: 0.5, ease: "power2.out" }, 26.3);
      tl.to(["#y-on", "#y-glow"], { opacity: 1, duration: 0.5, ease: "power2.out" }, 26.3);
      // "moves up to page one, right where customers are already searching": a pin lands on you and people come in.
      drop("#pinY", 28.5);
      walk("#p4", ISO.p4Y[0], ISO.p4Y[1], 28.2);
      walk("#p5", ISO.p5Y[0], ISO.p5Y[1], 28.45);
      walk("#p6", ISO.p6Y[0], ISO.p6Y[1], 28.7);
      pop("#bY1", 29.2);
      pop("#bY2", 29.5);
      pop("#bY3", 29.8);

"""
# Walk deltas (screen px) from each person's start to the door of the shop they enter.
def delta(start, door):
    a, b = P(*start), P(*door)
    return [round(b[0] - a[0], 1), round(b[1] - a[1], 1)]
starts = {p[0]: (p[1], p[2]) for p in PEOPLE}
ISO_JS = "      const ISO = " + str({"p1A": delta(starts["p1"], (1.7, 3.15)), "p2B": delta(starts["p2"], (4.5, 3.15)), "p3B": delta(starts["p3"], (4.6, 3.15)),
                                      "p4Y": delta(starts["p4"], (7.5, 3.15)), "p5Y": delta(starts["p5"], (7.3, 3.15)), "p6Y": delta(starts["p6"], (7.4, 3.15))}).replace("'", '"') + ";\n"
script = script.replace("      // ── Out to the end card (31.1).", ISO_JS + ISO_TL + "      // ── Out to the end card (31.1).")
script = script.replace('tl.to(["#s-glow", "#s-floor"], { opacity: 0, duration: 0.35, ease: "power2.in" }, 30.7);',
                        'tl.to(["#s-glow", "#s-floor", "#iso", "#tops"], { opacity: 0, duration: 0.35, ease: "power2.in" }, 30.7);')
assert "ISO.p1A" in script and "LIT[" in script
open(f"{PROJ}/compositions/search.html", "w").write("<template>\n" + CSS + MARKUP + script + "</template>\n")
print("ok", len(cards), "cards")
