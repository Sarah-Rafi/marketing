"""Muted Bauhaus wallpaper tile (seeded) -> assets/images/wallpaper.svg. Run: python3 scripts/wallpaper.py"""
import os, random

R = random.Random(20261203)
C, N = 120, 4  # cell size, cells per tile side
BG = ["#ECE4D6", "#ECE4D6", "#E3D8C6"]
INK = ["#B98A72", "#97A58E", "#C8A867", "#8A9DAF", "#A88E96", "#D2BFA3"]
out = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{C*N}" height="{C*N}" viewBox="0 0 {C*N} {C*N}">']
for r in range(N):
    for c in range(N):
        x, y = c * C, r * C
        out.append(f'<rect x="{x}" y="{y}" width="{C}" height="{C}" fill="{R.choice(BG)}"/>')
        col, kind = R.choice(INK), R.choice(["q", "q", "h", "dot", "none"])
        if kind == "q":  # quarter circle anchored in a corner
            cx, cy = x + R.choice([0, C]), y + R.choice([0, C])
            out.append(f'<clipPath id="k{r}{c}"><rect x="{x}" y="{y}" width="{C}" height="{C}"/></clipPath>'
                       f'<circle cx="{cx}" cy="{cy}" r="{C}" fill="{col}" clip-path="url(#k{r}{c})"/>')
        elif kind == "h":  # half circle on the bottom edge
            out.append(f'<path d="M{x} {y+C} A{C/2} {C/2} 0 0 1 {x+C} {y+C} Z" fill="{col}"/>')
        elif kind == "dot":
            out.append(f'<circle cx="{x+C/2}" cy="{y+C/2}" r="{C*0.3}" fill="{col}"/>')
out.append("</svg>")
root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
open(os.path.join(root, "assets/images/wallpaper.svg"), "w").write("".join(out))
print("wrote wallpaper.svg")
