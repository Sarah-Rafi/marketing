"""Cut the real app logos out of a16z's two Top-50 charts (the article's own graphics) as transparent PNGs.

Both charts are 2000x1267: 5 columns x 10 rows under a header; a cell's logo sits right of its rank number.
Each crop's beige cell background is removed by un-compositing against that background (alpha from colour distance),
so anti-aliased edges stay clean on white cards. Also copies the two charts and a crop of the adoption map.
Run:  ~/.venvs/faceswap/bin/python -I scripts/logos.py <dir with the downloaded a16z images>
"""

import os
import sys

import cv2
import numpy as np

SRC = sys.argv[1]
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "assets/images/logos")
os.makedirs(OUT, exist_ok=True)

COL_X, COL_W, ROW_Y, ROW_H = [62, 437, 812, 1187, 1562], 375, 177, 93
WEB = dict(chatgpt=1, gemini=2, canva=3, deepseek=4, grok=5, claude=6, perplexity=8, notion=9, suno=15, capcut=17, grammarly=18, lovable=21, elevenlabs=29, cursor=41, midjourney=43, manus=44, klingai=45, veed=46, genspark=47)
MOBILE = dict(picsart=6, edge=8, metaai=21, copilot=23, photomath=27, pixverse=40, papago=43)


def cut(img, rank):
    c, r = (rank - 1) // 10, (rank - 1) % 10
    x0, y0 = COL_X[c] + 86, ROW_Y + r * ROW_H + 6
    cell = img[y0 : y0 + ROW_H - 12, x0 : COL_X[c] + COL_W - 6].astype(np.float64)
    border = np.concatenate([cell[0], cell[-1], cell[:, 0], cell[:, -1]])
    bg = np.median(border, axis=0)
    dist = np.sqrt(((cell - bg) ** 2).sum(axis=2))
    alpha = np.clip((dist - 6) / 90, 0, 1)
    ys, xs = np.where(alpha > 0.08)
    assert len(xs), f"empty cell for rank {rank}"
    sl = (slice(max(ys.min() - 2, 0), ys.max() + 3), slice(max(xs.min() - 2, 0), xs.max() + 3))
    a = alpha[sl][..., None]
    rgb = np.clip(bg + (cell[sl] - bg) / np.maximum(a, 1e-3), 0, 255)
    return np.dstack([rgb, a * 255]).round().astype(np.uint8)


for name, src, table in (("web", "Top-Gen-AI-Web-Top-50-List-v2.png", WEB), ("mobile", "Top-Gen-AI-Apps-Top-50-List.jpg", MOBILE)):
    img = cv2.imread(os.path.join(SRC, src), cv2.IMREAD_COLOR)
    assert img is not None and img.shape[:2] == (1267, 2000), (src, None if img is None else img.shape)
    for logo, rank in table.items():
        out = cut(img, rank)
        cv2.imwrite(os.path.join(OUT, f"{logo}.png"), out)
        print(f"{name:6} #{rank:<2} {logo:12} {out.shape[1]}x{out.shape[0]}")
    # the chart itself, as published (trim the outer margin + disclaimer, keep header, grid and source line)
    cv2.imwrite(os.path.join(ROOT, f"assets/images/top50-{name}.jpg"), img[60:1180, 55:1945], [cv2.IMWRITE_JPEG_QUALITY, 90])

geo = cv2.imread(os.path.join(SRC, "Where-in-the-world-is-AI-adoption-happening.png"), cv2.IMREAD_COLOR)
assert geo is not None and geo.shape[:2] == (1802, 2000)
cv2.imwrite(os.path.join(ROOT, "assets/images/adoption-map.jpg"), geo[340:1320, 70:1930], [cv2.IMWRITE_JPEG_QUALITY, 90])
print("wrote charts + map")
