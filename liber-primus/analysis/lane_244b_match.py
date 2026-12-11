"""Lane 244b - match PDF pages to corpus segments by their line fingerprint.

The transcription carries, for every page, the vector of line lengths in runes
('/' is a line break, '%' a page slot).  The masters carry the same vector in
ink: the horizontal extent of each printed line.  A page and its segment share
the vector up to one scale factor, so the pages can be identified by content --
which is the index K-EXT-12 says does not exist and K-OPEN-06 / -11 / -14 need.

Merged bands (two printed lines whose ink touches) are split by height.
"""
import json
import os

import numpy as np
import pymupdf

LP = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PDF = os.path.join(os.path.dirname(os.path.dirname(LP)), "ext", "LiberPrimus.pdf")
RUNES = "ᚠᚢᚦᚩᚱᚳᚷᚹᚻᚾᛁᛄᛇᛈᛉᛋᛏᛒᛖᛗᛚᛝᛟᛞᚪᚫᚣᛠᛡᛢᛣᛥᛦᛧᛨᚴᛅ"
RSET = set(RUNES)
DPI = 200
OUT = os.path.join(LP, "analysis", "lane_244_profile.json")


def bands(a, thr=150, rel=0.06, smooth=5, min_h=8):
    ink = (a < thr).sum(axis=1).astype(float)
    sm = np.convolve(ink, np.ones(smooth) / smooth, mode="same")
    peak = np.percentile(sm[sm > 0], 90) if (sm > 0).any() else 0.0
    on = sm > max(rel * peak, 1.0)
    out, i = [], 0
    while i < len(on):
        if on[i]:
            j = i
            while j < len(on) and on[j]:
                j += 1
            if j - i >= min_h:
                out.append((i, j))
            i = j
        else:
            i += 1
    return out


def line_extent(a, y0, y1, thr=150, gap=10):
    cols = (a[y0:y1] < thr).any(axis=0)
    idx = np.flatnonzero(cols)
    if not len(idx):
        return 0
    runs, start = [], idx[0]
    for k in range(1, len(idx)):
        if idx[k] - idx[k - 1] > gap:
            runs.append((start, idx[k - 1]))
            start = idx[k]
    runs.append((start, idx[-1]))
    runs = [r for r in runs if r[1] - r[0] >= 6]
    if not runs:
        return 0
    return int(runs[-1][1]) - int(runs[0][0]), int(runs[0][0])


def page_profile(a):
    rows = bands(a)
    if not rows:
        return []
    hs = np.array([y1 - y0 for y0, y1 in rows], dtype=float)
    med = float(np.median(hs))
    lines = []
    for (y0, y1), h in zip(rows, hs):
        n = max(1, int(round(h / med))) if med > 0 else 1
        if n == 1:
            ext = line_extent(a, y0, y1)
            lines.append((ext[0] if isinstance(ext, tuple) else 0, h))
        else:
            step = (y1 - y0) / n
            for k in range(n):
                sy = int(y0 + k * step)
                ey = int(y0 + (k + 1) * step)
                ext = line_extent(a, sy, ey)
                lines.append((ext[0] if isinstance(ext, tuple) else 0, step))
    return lines


def corpus_pages():
    raw = open(os.path.join(LP, "data", "krisyotam_runes.txt"), encoding="utf-8").read()
    pages = []
    for seg in raw.split("%"):
        lines = [sum(1 for c in line if c in RSET) for line in seg.split("/")]
        lines = [n for n in lines if n]
        pages.append(lines)
    return pages


def residual(w, n):
    """Normalised mismatch between a width vector and a rune-count vector."""
    if len(w) < 3 or len(w) != len(n):
        return None
    W, N = np.array(w, float), np.array(n, float)
    if N.sum() <= 0 or (N == 0).any():
        return None
    s = W.sum() / N.sum()
    pred = s * N
    return float(np.abs(W - pred).sum() / W.sum())


def main():
    doc = pymupdf.open(PDF)
    prof = {}
    for i in range(doc.page_count):
        pm = doc[i].get_pixmap(dpi=DPI, colorspace=pymupdf.csGRAY)
        a = np.frombuffer(pm.samples, dtype=np.uint8).reshape(pm.height, pm.width)
        lines = page_profile(a)
        prof[i] = {"n": len(lines), "w": [w for w, _ in lines],
                   "left": [l for l, _ in lines], "h": [round(h, 1) for _, h in lines]}
    doc.close()
    json.dump(prof, open(OUT, "w", encoding="utf-8"), indent=1)
    pages = corpus_pages()

    print("== best segment for each PDF page (prose pages only, >=6 lines) ==")
    print(f"{'pdf':>4} {'lines':>5} {'w_sum':>7}  best-3 (seg: residual)")
    for i in sorted(prof):
        p = prof[i]
        ws = p["w"]
        if p["n"] < 6 or sum(ws) < 500:
            continue
        cands = []
        for j, n in enumerate(pages):
            r = residual(ws, n)
            if r is not None:
                cands.append((r, j))
        cands.sort()
        top = ", ".join(f"{j}:{r:.3f}" for r, j in cands[:3])
        print(f"{i+1:4d} {p['n']:5d} {sum(ws):7d}  {top}")

    print("\n== do the two last pages fall where they should? (seg 55, seg 56) ==")
    for seg in (55, 56):
        n = pages[seg]
        hits = []
        for i in sorted(prof):
            ws = prof[i]["w"]
            r = residual(ws, n)
            if r is not None:
                hits.append((r, i + 1))
        hits.sort()
        print(f"  seg {seg} ({len(n)} lines {n}): "
              + ", ".join(f"pdf {i} r={r:.3f}" for r, i in hits[:5]))


if __name__ == "__main__":
    main()
