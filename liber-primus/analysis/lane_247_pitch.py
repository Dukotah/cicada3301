"""Lane 247 - glyph count per line from the letter pitch, without segmentation.

Counting connected components does not calibrate (EXP-242-GLYPH, and the 300 dpi
sweep of lane 247 is no better).  A count that avoids segmentation: the ink of a
printed line is a comb, so the column-ink profile of one line autocorrelates at
the letter pitch.  Glyphs in the line then follow from the line's ink width,
which is measured directly and does not depend on splitting glyphs.

Calibration: on a prose page the printed count should equal the transcribed rune
count if the transcription is faithful.  A systematic excess is the merge that
K-OPEN-14 hypothesises, and its size is the +360 runes the deficit implies.
"""
import os
import sys

import numpy as np
from PIL import Image

CACHE = os.environ.get("LP_PAGES", "/tmp/lp_pages")
LP = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RUNES = "ᚠᚢᚦᚩᚱᚳᚷᚹᚻᚾᛁᛄᛇᛈᛉᛋᛏᛒᛖᛗᛚᛝᛟᛞᚪᚫᚣᛠᛡᛢᛣᛥᛦᛧᛨᚴᛅ"
RSET = set(RUNES)


def gray(name):
    return np.asarray(Image.open(os.path.join(CACHE, name)).convert("L"), dtype=np.uint8)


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


def line_extent(a, y0, y1, thr=150, gap=18):
    cols = (a[y0:y1] < thr).sum(axis=0)
    idx = np.flatnonzero(cols)
    if not len(idx):
        return 0, 0, None
    runs, start = [], idx[0]
    for k in range(1, len(idx)):
        if idx[k] - idx[k - 1] > gap:
            runs.append((start, idx[k - 1]))
            start = idx[k]
    runs.append((start, idx[-1]))
    runs = [r for r in runs if r[1] - r[0] >= 8]
    if not runs:
        return 0, 0, None
    prof = cols[runs[0][0]:runs[-1][1] + 1].astype(float)
    return runs[-1][1] - runs[0][0], len(runs), prof


def pitch_of(prof, lo=60, hi=220):
    p = prof - prof.mean()
    ac = np.correlate(p, p, mode="full")[len(p) - 1:]
    if ac[0] <= 0:
        return None
    seg = ac[lo:hi]
    if not len(seg):
        return None
    k = lo + int(np.argmax(seg))
    return k, ac[k] / ac[0]


def corpus_pages():
    raw = open(os.path.join(LP, "data", "krisyotam_runes.txt"), encoding="utf-8").read()
    out = []
    for seg in raw.split("%"):
        lines = [sum(1 for c in line if c in RSET) for line in seg.split("/")]
        out.append([n for n in lines if n])
    return out


def main():
    pages = corpus_pages()
    # prose pages whose ink lines separate cleanly (label 45 = pdf 46 etc.)
    for label, seg in ((33, 34), (45, 46), (46, 47), (47, 48), (48, 49)):
        name = "%02d.jpg" % label
        a = gray(name)
        rows = bands(a)
        ws, pitches, quals = [], [], []
        for y0, y1 in rows:
            w, ngaps, prof = line_extent(a, y0, y1)
            if prof is None or w < 200:
                continue
            ws.append(w)
            pr = pitch_of(prof)
            if pr:
                pitches.append(pr[0])
                quals.append(pr[1])
        if not ws:
            print(f"  {name}: no bands")
            continue
        d = float(np.median(pitches)) if pitches else 0
        est = [w / d + 1 for w in ws] if d else []
        txt = pages[seg]
        print(f"  {name} (seg {seg}): {len(rows)} bands, {len(ws)} usable, "
              f"pitch {d:.1f} (quality {np.median(quals):.2f}), "
              f"printed glyphs ~{sum(est):.0f} vs transcribed {sum(txt)} "
              f"-> ratio {sum(est)/max(sum(txt),1):.3f}")
        print(f"      per line printed ~{[round(e) for e in est]}")
        print(f"      per line transcribed  {txt}")


if __name__ == "__main__":
    main()
