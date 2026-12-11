"""Lane 271: read the dot constellations as a channel, starting from AN END.

K-EXT-15 reports isolated round marks away from the text on five pages, with
pages 24 and 40 sharing their five x positions exactly.  Page 73 (AN END) is now
fully decrypted (K-COR-34), so it is the page where the meaning of the dots can be
recovered first: whatever rule the dots obey there can then be applied to the
unsolved pages.

This lane measures, for a set of page images:
  - every isolated blob below the text block (centroid, size, normalized x/y),
  - the rune grid of the text (line bands, glyph columns),
so a dot can be tested as a column index into a line, and a line index.
No interpretation is assumed: the geometry is dumped.
"""
import json
import os
import sys

import numpy as np
from PIL import Image

PAGES = sys.argv[1:] or ["73.jpg"]
OUT = "/mnt/c/Users/Admin/.vibe/scratch/be5a1e5c-82de-4162-b54e-4323cdf2c74a/repo/liber-primus/analysis/pageimg"
SRC = "/tmp/lp_pages"


def blobs(mask):
    """connected components of a boolean mask, 4-neighbour, iterative"""
    h, w = mask.shape
    lab = np.zeros((h, w), dtype=np.int32)
    cur = 0
    out = []
    ys, xs = np.nonzero(mask)
    stack = []
    seen = np.zeros_like(mask)
    for y0, x0 in zip(ys, xs):
        if seen[y0, x0]:
            continue
        cur += 1
        stack = [(y0, x0)]
        seen[y0, x0] = True
        comp = []
        while stack:
            y, x = stack.pop()
            comp.append((y, x))
            for dy, dx in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                ny, nx = y + dy, x + dx
                if 0 <= ny < h and 0 <= nx < w and mask[ny, nx] and not seen[ny, nx]:
                    seen[ny, nx] = True
                    stack.append((ny, nx))
        comp = np.array(comp)
        out.append({
            "n": len(comp),
            "y": float(comp[:, 0].mean()), "x": float(comp[:, 1].mean()),
            "y0": int(comp[:, 0].min()), "y1": int(comp[:, 0].max()),
            "x0": int(comp[:, 1].min()), "x1": int(comp[:, 1].max()),
        })
    return out


def analyse(name):
    im = Image.open(os.path.join(SRC, name)).convert("L")
    a = np.array(im)
    H, W = a.shape
    dark = a < 128
    # text rows: rows with many dark pixels
    rowsum = dark.sum(axis=1)
    textrows = rowsum > 40
    # find the last long run of text rows
    bands = []
    i = 0
    while i < H:
        if textrows[i]:
            j = i
            while j < H and textrows[j]:
                j += 1
            bands.append((i, j))
            i = j
        else:
            i += 1
    bands = [b for b in bands if b[1] - b[0] > 15]
    last = bands[-1] if bands else (0, 0)
    # dots: isolated round blobs, in the lower part of the page, modest size
    comps = blobs(dark)
    dots = []
    for c in comps:
        hh = c["y1"] - c["y0"] + 1
        ww = c["x1"] - c["x0"] + 1
        if c["n"] < 200 or c["n"] > 20000:
            continue
        if not (0.7 <= hh / max(ww, 1) <= 1.4):
            continue
        fill = c["n"] / (hh * ww)
        if fill < 0.55:
            continue
        if c["y"] < last[1] + 10:
            continue
        dots.append({"x": round(c["x"] / W, 4), "y": round(c["y"] / H, 4),
                     "px": (round(c["x"], 1), round(c["y"], 1)), "side": int(round((hh + ww) / 2)),
                     "fill": round(fill, 2)})
    dots.sort(key=lambda d: d["x"])
    return {"file": name, "size": [W, H], "text_bands": bands[-8:],
            "text_block": {"x0": int(np.nonzero(dark.any(axis=0))[0].min()),
                           "x1": int(np.nonzero(dark.any(axis=0))[0].max())},
            "dots": dots}


def main():
    out = [analyse(n) for n in PAGES]
    print(json.dumps(out, ensure_ascii=False, indent=1))
    with open(os.path.join(OUT, "lane_271_dots.json"), "w", encoding="utf-8") as fh:
        json.dump(out, fh, ensure_ascii=False, indent=1)
    return 0


if __name__ == "__main__":
    sys.exit(main())
