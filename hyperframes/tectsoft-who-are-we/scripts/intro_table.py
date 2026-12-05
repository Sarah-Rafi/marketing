"""Turn the reference's measured intro frames (bg colour + "WHO ARE WE?" glyph box per frame) into the JS table in index.html.
Input: frames.json from measuring the reference at 1080x1920 (scale 3 from 360x640). Prints one JSON row per change:
[frame, bg (Y|K|W|G), text (0 none, 1 normal, 2 inverted), glyph width px, centre x, centre y]."""
import json, sys
rows = json.load(open(sys.argv[1]))[:96]

def bg_of(name):
    if name == "Y" or name.startswith("rgb(217"): return "Y"
    if name == "K" or name.startswith("rgb(0, 0"): return "K"
    if name == "W" or name.startswith("rgb(2"): return "W"
    return "G"

out, prev = [], None
for r in rows:
    i, bg = r[0], bg_of(r[1])
    if len(r) == 2:
        e = [i, bg, 0, 0, 0, 0]
    else:
        x0, x1, y0, y1, fg = r[2:]
        lum = sum(fg) / 3
        normal = {"Y": lum < 128, "K": lum > 128, "W": lum < 128, "G": lum > 128}[bg]
        if y0 == 0 or (x0 <= 1 and x1 >= 1076):  # box swallowed by a stray full-frame edge: use the neighbours' size
            e = [i, bg, 1 if normal else 2, None, 553.5, None]
        else:
            if x1 >= 1076 and x0 > 1: w = 2 * (553.5 - x0)  # clipped on the right: mirror the left edge about the text centre
            elif x0 <= 1 and x1 < 1076: w = 2 * (x1 - 553.5)
            else: w = x1 - x0
            e = [i, bg, 1 if normal else 2, round(w), round((x0 + x1) / 2 if x1 < 1076 else 553.5, 1), round((y0 + y1) / 2, 1)]
    out.append(e)
# fill unknown sizes from the nearest measured frames
for k, e in enumerate(out):
    if e[2] and e[3] is None:
        nb = [o for o in out[max(0, k - 4):k + 5] if o[2] and o[3]]
        e[3] = round(sum(o[3] for o in nb) / len(nb)); e[5] = round(sum(o[5] for o in nb) / len(nb), 1)
res = [e for k, e in enumerate(out) if k == 0 or e[1:] != out[k - 1][1:]]
print(json.dumps(res).replace("], [", "],\n["))
