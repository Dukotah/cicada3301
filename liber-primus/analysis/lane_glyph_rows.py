#!/usr/bin/env python3
"""Lane 164 -- the nine unread pages, read: rows from components, cells from the proven segmenter.

Lane 153 verified the transcription exactly on 14 of the 23 plain pages; its nine failures were all failures of *band*
detection (illustration fragments bridging rows, short canonical lines under the ink threshold).  Lane 159 then showed
that glyph components locate the rows exactly -- 12 rows on p30 against 12 canonical lines, 11 on p27 against 11 -- but
that components cannot count cells, because a glyph may print as two marks and two glyphs may touch into one.

This lane keeps what worked on each side:

  rows   from glyph-sized connected components (exact where bands failed)
  cells  from `cell_bitmaps`, the column-run segmenter that already reproduces the transcription on 14 pages, including
         its rule for splitting a run wider than 60 px at the deepest valley (touching glyphs) and its dismissal of
         dots and dashes that are too short to be runes
  clip   the same contiguous-inked-column block about the page centre that lane 153 needed for illustrated pages

The gate is unchanged from lanes 153/154 because the claim is the same: reproduce the canonical per-line counts exactly
on the 14 pages that already pass, then read the nine.
"""
from __future__ import annotations

import json
import os
import sys
from collections import Counter, defaultdict

import numpy as np
from PIL import Image
from scipy import ndimage

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import lane_glyph_identity as L   # noqa: E402

VERIFIED = [28, 29, 30, 31, 34, 35, 41, 42, 43, 44, 45, 46, 47, 48]
TARGETS = [26, 27, 32, 33, 36, 37, 38, 39, 40]
H_LO, H_HI, W_LO, W_HI, MINA, ROW_TOL = 100, 130, 18, 200, 350, 45.0


def component_rows(ink):
    """Line bands from glyph-sized components: exact where ink-threshold band detection fails."""
    lab, n = ndimage.label(ink, structure=np.ones((3, 3)))
    objs = ndimage.find_objects(lab)
    ys = []
    for i, sl in enumerate(objs, 1):
        if sl is None:
            continue
        h = sl[0].stop - sl[0].start
        w = sl[1].stop - sl[1].start
        if not (H_LO <= h <= H_HI and W_LO <= w <= W_HI):
            continue
        if int((lab[sl] == i).sum()) < MINA:
            continue
        ys.append((sl[0].start + h / 2.0, sl[0].start, sl[0].stop))
    if not ys:
        return []
    ys.sort()
    groups, cur = [], [ys[0]]
    for y in ys[1:]:
        if y[0] - cur[-1][0] > ROW_TOL:
            groups.append(cur)
            cur = [y]
        else:
            cur.append(y)
    groups.append(cur)
    return [(min(c[1] for c in g) - 4, max(c[2] for c in g) + 4) for g in groups]


def text_clip(ink, bands):
    """Same rule as lane 153: the contiguous inked-column run containing the page centre."""
    prof = np.zeros(ink.shape[1], dtype=np.int64)
    for y0, y1 in bands:
        prof += ink[y0:y1, :].sum(axis=0)
    if prof.max() == 0:
        return None
    mask = prof > max(1, int(0.005 * prof.max()))
    runs, start = [], None
    for x, v in enumerate(mask):
        if v and start is None:
            start = x
        elif not v and start is not None:
            runs.append((start, x))
            start = None
    if start is not None:
        runs.append((start, len(mask)))
    mid = ink.shape[1] // 2
    hit = [r for r in runs if r[0] <= mid < r[1]]
    if not hit and runs:
        hit = [max(runs, key=lambda r: r[1] - r[0])]
    return hit[0] if hit else None


def cells_of_page(path):
    img = Image.open(path).convert("L")
    ink = np.asarray(img, dtype=np.uint8) < 128
    bands = component_rows(ink)
    xr = text_clip(ink, bands)
    lines = []
    for b in bands:
        cs = L.cell_bitmaps(ink, b, xr=xr)
        if len(cs) < 5:            # furniture, not a text line
            continue
        lines.append(cs)
    # A small ornament at the head of a page (p34, p35 carry two: 5 and 6 cells) is short and sits above the text, so a
    # short *leading* line is dropped.  Short lines inside or at the end of a page are real (p32 has a 7-rune closing
    # line, p39 a 5-rune one), so the rule is deliberately one-sided.
    while lines and len(lines[0]) < 8:
        lines.pop(0)
    while lines and len(lines[-1]) < 3:
        lines.pop()
    return lines


def main():
    pages_dir = sys.argv[1] if len(sys.argv) > 1 else "/mnt/c/Users/Admin/AppData/Local/Temp/rel"
    canon = L.canonical_lines()
    L.NPIX = 80

    out = {"counts": {}, "labels": {}}
    print("gate -- per-line counts on the pages already verified (must be exact):")
    gate_ok = True
    for idx in VERIFIED:
        f = os.path.join(pages_dir, "p%d.jpg" % idx)
        if not os.path.exists(f):
            continue
        lines = cells_of_page(f)
        got = [len(c) for c in lines]
        want = [len(l) for l in canon[idx]]
        ok = got == want
        gate_ok = gate_ok and ok
        print("  p%-3d cells %-4d runes %-4d %s%s"
              % (idx, sum(got), sum(want), "MATCH" if ok else "DIFFERS", "" if ok else "  %s vs %s" % (got, want)))
    print("  gate: %s" % ("PASS" if gate_ok else "FAIL"))
    if not gate_ok:
        print("GATE FAILED -- no verdict on the nine pages.")
        return 2

    # centroids from the verified pages, using their known labels, at 80x80
    acc = defaultdict(list)
    for idx in VERIFIED:
        f = os.path.join(pages_dir, "p%d.jpg" % idx)
        if not os.path.exists(f):
            continue
        lines = cells_of_page(f)
        flat = "".join(canon[idx])
        k = 0
        for line in lines:
            for cell in line:
                if k < len(flat):
                    acc[flat[k]].append(cell[2])
                k += 1
    cents = {ch: (np.mean(np.stack(v).astype(np.float32), axis=0) > 0.5) for ch, v in acc.items() if v}
    print("\ncentroids from %d verified pages: %d runes, support %d..%d"
          % (len(VERIFIED), len(cents), min(len(v) for v in acc.values()), max(len(v) for v in acc.values())))

    print("\nthe nine pages:")
    for idx in TARGETS:
        f = os.path.join(pages_dir, "p%d.jpg" % idx)
        if not os.path.exists(f):
            continue
        lines = cells_of_page(f)
        got = [len(c) for c in lines]
        flat = "".join(canon[idx])
        pred, k = [], 0
        for line in lines:
            for cell in line:
                best, bestd = None, 1 << 30
                for ch, cm in cents.items():
                    d = int(np.count_nonzero(cell[2] != cm))
                    if d < bestd:
                        best, bestd = ch, d
                pred.append(best)
                k += 1
        n = min(len(pred), len(flat))
        ok = sum(1 for i in range(n) if pred[i] == flat[i])
        out["counts"][idx] = got
        out["labels"][idx] = {"cells": len(pred), "canon": len(flat), "agree": ok, "n": n}
        print("  p%-3d cells %-4d runes %-4d %s   labels %d/%d = %.4f"
              % (idx, sum(got), len(flat), "count MATCH" if got == [len(l) for l in canon[idx]] else
                 "count differs by %+d" % (sum(got) - len(flat)), ok, n, ok / max(1, n)))
        sys.stdout.flush()
    json.dump(out, open(os.path.join(HERE, "glyph_census_164.json"), "w", encoding="utf-8"), indent=1)
    print("\nwrote glyph_census_164.json")
    return 0


if __name__ == "__main__":
    sys.exit(main())
