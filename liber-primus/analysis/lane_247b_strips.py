"""Lane 247b - cut line strips out of a published page image for a by-eye read.

Counting glyphs computationally has now failed three ways (EXP-242-GLYPH, the
300 dpi sweep, and the pitch estimate, whose autocorrelation quality is 0.15 and
whose counts land at 0.36-0.57 of the transcribed runes).  The remaining decisive
test for K-OPEN-14 is the cheap one: look at printed lines and count adjacent
identical glyphs by eye.  Under a faithful transcription a page of 270 runes at
the measured 0.678 % holds 1-2 doublets; under a merge it holds 8-9.

Writes strips to analysis/pageimg/strip_<label>_<line>.png
"""
import os

import numpy as np
from PIL import Image

CACHE = os.environ.get("LP_PAGES", "/tmp/lp_pages")
LP = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(LP, "analysis", "pageimg")


def bands(a, thr=150, rel=0.05, min_h=30):
    ink = (a < thr).sum(axis=1).astype(float)
    sm = np.convolve(ink, np.ones(7) / 7, mode="same")
    peak = np.percentile(sm[sm > 0], 90) if (sm > 0).any() else 0
    on = sm > max(rel * peak, 1.0)
    rows, i = [], 0
    while i < len(on):
        if on[i]:
            j = i
            while j < len(on) and on[j]:
                j += 1
            if j - i >= min_h:
                rows.append((i, j))
            i = j
        else:
            i += 1
    return rows


def main():
    os.makedirs(OUT, exist_ok=True)
    label = "45"
    im = Image.open(os.path.join(CACHE, label + ".jpg")).convert("L")
    a = np.asarray(im, dtype=np.uint8)
    rows = bands(a)
    print(f"{label}.jpg: {len(rows)} bands, heights {[y1-y0 for y0, y1 in rows]}")
    for k, (y0, y1) in enumerate(rows[:3]):
        pad = 12
        crop = im.crop((100, max(0, y0 - pad), 2350, min(im.height, y1 + pad)))
        crop = crop.resize((crop.width // 2, crop.height // 2), Image.LANCZOS)
        p = os.path.join(OUT, f"strip_{label}_{k+1}.png")
        crop.save(p)
        print(f"  wrote {p} ({crop.width}x{crop.height})")


if __name__ == "__main__":
    main()
