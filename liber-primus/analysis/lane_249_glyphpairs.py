"""Lane 249 - count adjacent identical glyphs on a printed page, by bitmap.

The transcription of page 45.jpg (segment 46) holds exactly one doublet in 270
runes, the ᛖᛖ of ...ᚦᚱᛖᛖᚣᛋ....  K-OPEN-14 asks whether the page really prints one
pair or whether the transcription merged the others away.  A merged doublet is
visible: two identical glyphs side by side.

So: segment the page into glyph components, and for every pair of neighbours in
reading order compare their bitmaps.  Two printings of the same rune correlate
strongly; two different runes do not.  This needs no templates and no OCR.

Calibration: page 45.jpg should give one strong adjacent pair (the E E) if the
transcription is faithful, and about 0.034 x 270 = 9 if the page prints the
doubles the deficit says were lost.
"""
import os

import numpy as np
from PIL import Image
from scipy import ndimage

CACHE = os.environ.get("LP_PAGES", "/tmp/lp_pages")
LP = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
THR = 150


def bands(a, rel=0.05, min_h=30):
    ink = (a < THR).sum(axis=1).astype(float)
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


def glyphs(a, y0, y1):
    """Components that are glyph-sized, in reading order."""
    m = a[y0:y1] < THR
    lab, n = ndimage.label(m)
    objs = ndimage.find_objects(lab)
    out = []
    for i, o in enumerate(objs, 1):
        if o is None:
            continue
        h = o[0].stop - o[0].start
        w = o[1].stop - o[1].start
        if h < 40 or w < 6:          # dash markers and speckle drop out
            continue
        sub = (lab[o] == i).astype(np.float32)
        out.append((o[1].start, (h, w), sub))
    out.sort(key=lambda t: t[0])
    return out


def sim(b1, b2):
    """Similarity of two glyph bitmaps, resized to a common 32x24 grid."""
    def fix(b, shape=(32, 24)):
        img = Image.fromarray((b * 255).astype(np.uint8)).resize(
            (shape[1], shape[0]), Image.BILINEAR)
        v = np.asarray(img, dtype=np.float32).ravel()
        v = v - v.mean()
        s = v.std()
        return v / s if s > 0 else v
    return float(fix(b1) @ fix(b2) / 768.0)


def main():
    raw = open(os.path.join(LP, "data", "krisyotam_runes.txt"), encoding="utf-8").read()
    segs = raw.split("%")
    for label in (45, 46, 47):
        a = np.asarray(Image.open(os.path.join(CACHE, "%02d.jpg" % label)).convert("L"),
                       dtype=np.uint8)
        rows = bands(a)
        total_pairs = 0
        hits = []
        for li, (y0, y1) in enumerate(rows, 1):
            gs = glyphs(a, y0, y1)
            for k in range(len(gs) - 1):
                w1, w2 = gs[k][1][1], gs[k + 1][1][1]
                if w1 > 60 or w2 > 60:
                    continue
                total_pairs += 1
                s = sim(gs[k][2], gs[k + 1][2])
                if s > 0.80:
                    hits.append((round(s, 3), li, k, gs[k][0], w1, w2))
        n_runes = sum(1 for c in segs[label + 1] if c in
                      "ᚠᚢᚦᚩᚱᚳᚷᚹᚻᚾᛁᛄᛇᛈᛉᛋᛏᛒᛖᛗᛚᛝᛟᛞᚪᚫᚣᛠᛡᛢᛣᛥᛦᛧᛨᚴᛅ")
        dbl = sum(1 for i in range(len(segs[label + 1]) - 1)
                  if segs[label + 1][i] == segs[label + 1][i + 1])
        hits.sort(reverse=True)
        print(f"== {label}.jpg: {len(rows)} lines, {total_pairs} adjacent glyph pairs compared, "
              f"{len(hits)} with similarity > 0.80; transcription has {dbl} doublets in {n_runes} runes")
        for h in hits[:14]:
            print(f"   sim {h[0]:.3f} line {h[1]} pair #{h[2]} x={h[3]} widths {h[4]},{h[5]}")


if __name__ == "__main__":
    main()
