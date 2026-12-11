"""Lane 244 - a content-based page index from line fingerprints.

K-EXT-12 recorded that the PDF page order is not the community page order and
that band counting collapses a dense rune page into one band.  That blocks
K-OPEN-06, K-OPEN-11 and K-OPEN-14, which all need to address a position on a
master page.

The transcription already carries the fingerprint: krisyotam_runes.txt uses '/'
for a line break and '%' for a page slot, so every page gives a vector of line
lengths in runes.  The masters give the same vector in ink: the horizontal
extent of each printed line.  If the two profiles match under one scale factor
per page, the pages can be identified by content.

Step 1 (this script) is the diagnostic the earlier failure needed: do line bands
separate at all once the threshold is relative to the row's own ink instead of
an absolute pixel count?
"""
import os
import sys

import numpy as np
import pymupdf

LP = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PDF = os.path.join(os.path.dirname(os.path.dirname(LP)), "ext", "LiberPrimus.pdf")
RUNES = "ᚠᚢᚦᚩᚱᚳᚷᚹᚻᚾᛁᛄᛇᛈᛉᛋᛏᛒᛖᛗᛚᛝᛟᛞᚪᚫᚣᛠᛡᛢᛣᛥᛦᛧᛨᚴᛅ"
RSET = set(RUNES)
DPI = 200


def page_gray(idx):
    doc = pymupdf.open(PDF)
    pm = doc[idx].get_pixmap(dpi=DPI, colorspace=pymupdf.csGRAY)
    a = np.frombuffer(pm.samples, dtype=np.uint8).reshape(pm.height, pm.width)
    doc.close()
    return a


def bands(a, thr=150, rel=0.06, smooth=5):
    """Rows of print: a band is a run of rows whose ink exceeds a relative floor."""
    ink = (a < thr).sum(axis=1).astype(float)
    k = np.ones(smooth) / smooth
    sm = np.convolve(ink, k, mode="same")
    peak = np.percentile(sm[sm > 0], 90) if (sm > 0).any() else 0
    floor = max(rel * peak, 1.0)
    on = sm > floor
    out = []
    i = 0
    while i < len(on):
        if on[i]:
            j = i
            while j < len(on) and on[j]:
                j += 1
            if j - i >= 8:  # ignore speckle rows
                out.append((i, j))
            i = j
        else:
            i += 1
    return out, ink, floor


def line_widths(a, rows, thr=150, gap=8):
    """Horizontal ink extent per band: total columns touched and the first/last column."""
    res = []
    for y0, y1 in rows:
        cols = (a[y0:y1] < thr).any(axis=0)
        idx = np.flatnonzero(cols)
        if not len(idx):
            res.append((0, 0, 0))
            continue
        # split into column runs to drop the margin speckle
        runs, start = [], idx[0]
        for k in range(1, len(idx)):
            if idx[k] - idx[k - 1] > gap:
                runs.append((start, idx[k - 1]))
                start = idx[k]
        runs.append((start, idx[-1]))
        runs = [r for r in runs if r[1] - r[0] >= 6]
        if not runs:
            res.append((0, 0, 0))
            continue
        w = runs[-1][1] - runs[0][0]
        res.append((w, runs[0][0], runs[-1][1]))
    return res


def corpus_pages():
    raw = open(os.path.join(LP, "data", "krisyotam_runes.txt"), encoding="utf-8").read()
    pages = []
    for seg in raw.split("%"):
        lines = []
        for line in seg.split("/"):
            n = sum(1 for c in line if c in RSET)
            if n:
                lines.append(n)
        pages.append(lines)
    return pages


def main():
    pages = corpus_pages()
    print("== corpus line profiles (segment: n lines, lengths) ==")
    for i, L in enumerate(pages):
        if sum(L) >= 40:
            print(f"  seg {i:2d}: {len(L):2d} lines, runes {sum(L):4d}, {L}")

    print("\n== PDF band diagnostic ==")
    for idx in (66, 67, 68, 49, 33, 56):
        a = page_gray(idx)
        rows, ink, floor = bands(a)
        ws = line_widths(a, rows)
        print(f"  pdf {idx+1}: {len(rows)} bands, floor {floor:.1f}, "
              f"widths {[w for w, _, _ in ws]}")
        print(f"            band heights {[y1 - y0 for y0, y1 in rows]}")


if __name__ == "__main__":
    main()
