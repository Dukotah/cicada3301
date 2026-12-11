#!/usr/bin/env python3
"""Lane 159 -- a segmentation-free glyph census, so the nine pages the band detector could not read get read.

Lanes 148/153/154 verified the transcription where the row-band detector reproduced the canonical line structure:
14 of the 23 plain pages, 3 787 runes, labels agreeing 3 787/3 787 leave-one-page-out.  The other nine failed for
diagnosed reasons (`p27` illustration fragments bridge rows, `p32/p36/p37` short canonical lines yield no band,
`p33` clip, `p38/p40` off-by-one, `p39` reshuffled cells).  All of those are failures of *band detection*, not of the
glyphs, so this lane removes band detection instead of patching it per page:

  * ink = grey < 128, connected components at 8-connectivity;
  * keep components whose height is glyph-sized (the corpus prints at a tight 114-115 px) -- which throws out
    illustration fragments, rules and JPEG specks;
  * a component wider than 1.6 glyph widths is two glyphs touching: it is counted but marked unresolvable;
  * rows are formed by clustering component centres, and cells ordered left to right.

Classification is nearest centroid over 64x64 aspect-preserved bitmaps, built leave-one-page-out from the pages whose
labels are already verified.  The gate is the same one the earlier lanes used: the classifier must reproduce the
transcription of the held-out verified page at >= 0.99 before the nine pages are read at all.

Usage: python3 lane_glyph_census.py <pages_dir> [--pages 26,27,32] [--npx 64]
"""
from __future__ import annotations

import glob
import json
import os
import sys
from collections import Counter, defaultdict

import numpy as np
from PIL import Image
from scipy import ndimage

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import lane_glyph_identity as L  # noqa: E402

VERIFIED = [28, 29, 30, 31, 34, 35, 41, 42, 43, 44, 45, 46, 47, 48]
TARGETS = [26, 27, 32, 33, 36, 37, 38, 39, 40]
H_LO, H_HI = 100, 130
W_LO, W_HI = 20, 115
MIN_AREA = 400
ROW_TOL = 60.0
WIDE = 1.6


def components(path, npx=64):
    """Glyph-sized ink components of a page: (y, x, bitmap, wide?) in reading order.

    Two corrections matter and both were forced by measurement, not guessed: components that belong to one glyph
    print as *two* marks (a detached stroke), and two glyphs that touch print as *one* mark.  Without the first the
    reading order shifts by one and every comparison collapses to chance (measured: 0.0394, chance is 0.0345);
    without the second the same happens the other way.  So nearby marks are merged into one cell, and a cell much
    wider than the median is cut at its emptiest column and counted as two.
    """
    a = np.asarray(Image.open(path).convert("L"))
    ink = a < 128
    lab, n = ndimage.label(ink, structure=np.ones((3, 3)))
    objs = ndimage.find_objects(lab)
    raw = []
    for i, sl in enumerate(objs, 1):
        if sl is None:
            continue
        h = sl[0].stop - sl[0].start
        w = sl[1].stop - sl[1].start
        if not (H_LO <= h <= H_HI and W_LO <= w <= W_HI):
            continue
        sub = lab[sl] == i
        if int(sub.sum()) < MIN_AREA:
            continue
        raw.append([sl[0].start, sl[0].stop, sl[1].start, sl[1].stop, sub])
    if not raw:
        return []
    med_w = float(np.median([r[3] - r[2] for r in raw]))

    # merge marks that are horizontally adjacent and vertically overlapping: one glyph, two pieces
    raw.sort(key=lambda r: (r[0], r[2]))
    merged = []
    used = [False] * len(raw)
    for i, r in enumerate(raw):
        if used[i]:
            continue
        y0, y1, x0, x1 = r[0], r[1], r[2], r[3]
        mask = {i}
        changed = True
        while changed:
            changed = False
            for j, q in enumerate(raw):
                if used[j] or j in mask:
                    continue
                ov = min(y1, q[1]) - max(y0, q[0])
                hh = min(y1 - y0, q[1] - q[0])
                gap = max(q[2] - x1, x0 - q[3])
                if ov > 0.6 * hh and gap < max(14.0, 0.35 * med_w):
                    y0, y1 = min(y0, q[0]), max(y1, q[1])
                    x0, x1 = min(x0, q[2]), max(x1, q[3])
                    mask.add(j)
                    changed = True
        used[i] = True
        for j in mask:
            used[j] = True
        sub = np.zeros((y1 - y0, x1 - x0), dtype=bool)
        for j in mask:
            q = raw[j]
            sub[q[0] - y0:q[1] - y0, q[2] - x0:q[3] - x0] |= q[4]
        merged.append([y0, y1, x0, x1, sub])

    cells = []
    for y0, y1, x0, x1, sub in merged:
        w = x1 - x0
        pieces = []
        if w > 1.6 * med_w:
            ncut = int(round(w / med_w))
            ncut = max(2, ncut)
            col = sub.sum(axis=0)
            cuts = []
            for k in range(1, ncut):
                centre = int(w * k / ncut)
                lo, hi = max(1, centre - int(0.3 * w / ncut)), min(w - 1, centre + int(0.3 * w / ncut))
                if hi > lo:
                    cuts.append(lo + int(np.argmin(col[lo:hi])))
            edges = [0] + cuts + [w]
            for k in range(len(edges) - 1):
                pieces.append((x0 + edges[k], x0 + edges[k + 1], sub[:, edges[k]:edges[k + 1]]))
        else:
            pieces.append((x0, x1, sub))
        for px0, px1, psub in pieces:
            h, pw = psub.shape
            im = Image.fromarray((psub * 255).astype(np.uint8)).convert("L")
            s = max(h, pw)
            canvas = Image.new("L", (s, s), 0)
            canvas.paste(im, ((s - pw) // 2, 0))
            bm = np.asarray(canvas.resize((npx, npx), Image.BILINEAR)) > 127
            cells.append([(y0 + y1) / 2.0, (px0 + px1) / 2.0, bm, False])
    cells.sort(key=lambda k: k[0])
    rows, cur = [], [cells[0]]
    for k in cells[1:]:
        if k[0] - cur[-1][0] > ROW_TOL:
            rows.append(cur)
            cur = [k]
        else:
            cur.append(k)
    rows.append(cur)
    out = []
    for r in rows:
        r.sort(key=lambda k: k[1])
        out.extend(r)
    return out


def centroids(pages, exclude):
    """Per-rune mean bitmap over every page except `exclude`, using the transcription as the label source."""
    canon = L.canonical_lines()
    acc = defaultdict(list)
    for idx, cells in pages.items():
        if idx == exclude:
            continue
        labels = [l for l in canon[idx]]
        flat = "".join(labels)
        n = min(len(flat), len(cells))
        for k in range(n):
            if cells[k][3]:
                continue
            acc[flat[k]].append(cells[k][2])
    cents, counts = {}, {}
    for ch, arr in acc.items():
        m = np.mean(np.stack(arr).astype(np.float32), axis=0) > 0.5
        cents[ch] = m
        counts[ch] = len(arr)
    return cents, counts


def classify(bm, cents, cache):
    best, bestd = None, 1 << 30
    order = cache.setdefault("keys", sorted(cents))
    for ch in order:
        d = int(np.count_nonzero(bm != cents[ch]))
        if d < bestd:
            best, bestd = ch, d
    return best, bestd


def main():
    if len(sys.argv) < 2:
        print(__doc__)
        return 2
    pages_dir = sys.argv[1]
    npx = 64
    want = None
    args = sys.argv[2:]
    for i, x in enumerate(args):
        if x == "--pages":
            want = [int(v) for v in args[i + 1].split(",")]
        elif x == "--npx":
            npx = int(args[i + 1])
    canon = L.canonical_lines()

    files = {}
    for f in glob.glob(os.path.join(pages_dir, "p*.jpg")):
        idx = int("".join(c for c in os.path.basename(f) if c.isdigit()))
        if os.path.getsize(f) > 20000:
            files[idx] = f

    pages = {}
    for idx in VERIFIED + TARGETS:
        if idx not in files:
            print("p%d: no master held" % idx)
            continue
        cells = components(files[idx], npx=npx)
        pages[idx] = cells
        resolvable = sum(1 for c in cells if not c[3])
        print("p%d: %d glyphs isolated (%d merged/unresolvable), transcription %d runes"
              % (idx, len(cells), len(cells) - resolvable, sum(len(l) for l in canon[idx])))
    sys.stdout.flush()

    # gate: leave-one-page-out on the verified pages
    print("\ngate -- leave-one-page-out on the verified pages:")
    gate_ok, tot, agree = True, 0, 0
    for idx in VERIFIED:
        if idx not in pages:
            continue
        cents, _ = centroids({k: v for k, v in pages.items() if k in VERIFIED}, idx)
        flat = "".join(canon[idx])
        cells = [c for c in pages[idx] if not c[3]]
        n = min(len(flat), len(cells))
        a = 0
        cache = {}
        for k in range(n):
            ch, _ = classify(cells[k][2], cents, cache)
            a += int(ch == flat[k])
        tot += n
        agree += a
        print("  p%-3d %3d cells  agreement %.4f" % (idx, n, a / max(1, n)))
        if a / max(1, n) < 0.99:
            gate_ok = False
    print("  overall %d/%d = %.4f  -> gate %s" % (agree, tot, agree / max(1, tot), "PASS" if gate_ok else "FAIL"))
    if not gate_ok:
        print("GATE FAILED: the census does not reproduce the labels it was built on; no verdict on the nine pages.")
        return 2

    # the nine pages, classified against centroids built from all verified pages
    cents, counts = centroids({k: v for k, v in pages.items() if k in VERIFIED}, None)
    print("\ncentroids from %d subsets: %d distinct runes" % (len(VERIFIED), len(cents)))
    cache = {}
    out = {}
    for idx in TARGETS:
        if idx not in pages:
            continue
        cells = pages[idx]
        flat = "".join(canon[idx])
        pred = []
        for c in cells:
            if c[3]:
                pred.append("?")
            else:
                pred.append(classify(c[2], cents, cache)[0])
        ok = sum(1 for i in range(min(len(pred), len(flat))) if pred[i] == flat[i])
        n = min(len(pred), len(flat))
        out[idx] = dict(cells=len(cells), canonical=len(flat), agree=ok, n=n,
                        acc=round(ok / max(1, n), 4), pred="".join(pred))
        print("  p%-3d cells %3d  canonical %3d  agreement %3d/%3d = %.4f  %s"
              % (idx, len(cells), len(flat), ok, n, ok / max(1, n),
                 "MATCH" if len(cells) == len(flat) else "count differs by %+d" % (len(cells) - len(flat))))
        sys.stdout.flush()
    json.dump(out, open(os.path.join(HERE, "glyph_census.json"), "w", encoding="utf-8"), indent=1)
    print("\nwrote glyph_census.json")
    return 0


if __name__ == "__main__":
    sys.exit(main())
