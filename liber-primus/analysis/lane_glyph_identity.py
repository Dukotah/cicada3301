"""Lane 148b -- glyph identity vs transcription identity, as a separation test rather than a clustering.

The corpus has one witness: every transcription resolves to one 2015 reader, copied (GAPS-B G-01).  Vision
re-transcription failed outright (Avenue 1: 0.145 alignment).  But the book is machine-set from a single font, so two
occurrences of the same rune print the *same bitmap up to JPEG noise*, and two different runes never print the same
bitmap.  That gives a test of the transcription that reads no runes at all:

    for every pair of cells on a page,  distance(bitmap_i, bitmap_j) small  <=>  canonical rune_i == rune_j

No clustering threshold is needed: the question is whether the two relations agree, and it either separates (all
same-rune pairs closer than all different-rune pairs, page by page) or it does not.  Over-splitting cannot fake a
pass, and under-splitting cannot fake one either, because both show up as overlap in the distance distributions.

Cells are segmented by column projection inside each detected text line (the pages are set on a grid, so this is
exact), cropped to ink, and resampled to 32x32; distance is Hamming on the thresholded bitmaps.

Usage: python3 lane_glyph_identity.py <pages_dir> [page indices...]
"""
from __future__ import annotations

import glob
import json
import os
import sys

import numpy as np
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

RUNES = "ᚠᚢᚦᚩᚱᚳᚷᚹᚻᚾᛁᛄᛇᛈᛉᛋᛏᛒᛖᛗᛚᛝᛟᛞᚪᚫᚣᛡᛠ"
RUNESET = set(RUNES)
NPIX = 48


def canonical_lines(path=None):
    path = path or os.path.join(HERE, "..", "data", "krisyotam_runes.txt")
    txt = open(path, encoding="utf-8").read()
    pages = []
    for chunk in txt.split("%"):
        lines = []
        for line in chunk.strip().splitlines():
            line = line.strip()
            if line:
                lines.append("".join(ch for ch in line if ch in RUNESET))
        pages.append([l for l in lines if l])
    return pages


LINE_FRAC = 0.08          # fraction of page width a row must carry to count as text; tunable for sweeps


def line_bands(ink, min_h=25, min_frac=None):
    if min_frac is None:
        min_frac = LINE_FRAC
    # a text line carries ~500-800 ink pixels per row at 2400 px wide; illustrations carry 100-200.  A threshold of
    # 8% of the page width separates them, which a 0.4% threshold does not: the side illustrations then bridge every
    # row and the whole page becomes one band (measured on p42: 2 bands at 0.4%, 12 at 8%).
    rows = ink.sum(axis=1)
    thr = max(20, ink.shape[1] * min_frac)
    bands, start = [], None
    for i, v in enumerate(rows):
        if v > thr and start is None:
            start = i
        elif v <= thr and start is not None:
            if i - start >= min_h:
                bands.append((start, i))
            start = None
    if start is not None and len(rows) - start >= min_h:
        bands.append((start, len(rows)))
    return bands


def cell_bitmaps(ink, band, tall=0.55, xr=None):
    """Rune cells of one line: (x0, x1) list and their bitmaps.  `xr` clips the scan to the text block."""
    sub = ink[band[0]:band[1], :]
    if xr is not None:
        sub = sub[:, xr[0]:xr[1]]
    cols = sub.sum(axis=0)
    runs, start = [], None
    for x, v in enumerate(cols):
        if v > 0 and start is None:
            start = x
        elif v == 0 and start is not None:
            runs.append((start, x))
            start = None
    if start is not None:
        runs.append((start, len(cols)))
    band_h = band[1] - band[0]
    # glyphs in this font touch: a run wider than 60 px holds two of them, so split at the deepest
    # ink valley inside its middle half, recursively.  Single runes measure 34-53 px here.
    def split(x0, x1):
        if x1 - x0 <= 60:
            return [(x0, x1)]
        mid0, mid1 = x0 + (x1 - x0) // 4, x1 - (x1 - x0) // 4
        seg = cols[mid0:mid1]
        k = int(np.argmin(seg)) + mid0
        if k - x0 < 26 or x1 - k < 26:      # a split that would leave a fragment is not a glyph boundary
            return [(x0, x1)]
        return split(x0, k) + split(k, x1)

    split_runs = []
    for r in runs:
        split_runs.extend(split(*r))
    out = []
    for x0, x1 in split_runs:
        cell = sub[:, x0:x1]
        ys = np.where(cell.any(axis=1))[0]
        if not len(ys):
            continue
        h = ys[-1] - ys[0] + 1
        if h < tall * band_h:            # a separator (dot, dash, slash), not a rune
            continue
        crop = cell[ys[0]:ys[-1] + 1]
        # aspect-preserving normalisation: scale so the longer side fills the box, centre on a square canvas,
        # so a narrow glyph and a wide one of the same rune are not distorted differently
        h, w = crop.shape
        scale = (NPIX - 4) / float(max(h, w))
        nh, nw = max(1, int(round(h * scale))), max(1, int(round(w * scale)))
        im = Image.fromarray((crop * 255).astype(np.uint8)).resize((nw, nh), Image.LANCZOS)
        canvas = Image.new("L", (NPIX, NPIX), 0)
        canvas.paste(im, ((NPIX - nw) // 2, (NPIX - nh) // 2))
        out.append((x0, x1, np.asarray(canvas) > 96))
    return out


def page_cells(path):
    img = Image.open(path).convert("L")
    g = np.asarray(img, dtype=np.uint8)
    ink = g < 128
    bands = line_bands(ink)
    # the text block: on illustrated pages the side illustrations put ink in the columns of every band, so cells must
    # be scanned only where the text is.  Aggregate the column profile over the text bands (illustration strokes are
    # thin, so they sit far below 5% of the peak) and clip to the columns above that.
    prof = np.zeros(ink.shape[1], dtype=np.int64)
    for (y0, y1) in bands:
        prof += ink[y0:y1, :].sum(axis=0)
    # the text block is the *contiguous* run of inked columns containing the page centre: an illustration's strokes
    # can out-ink a text column (a vertical stroke is full-height in every band), so a magnitude threshold does not
    # work, but an illustration is always separated from the text by a blank gutter.
    xr = None
    if prof.max() > 0:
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
        hit = [r for r in runs if r[0] <= mid < r[1]] or []
        if not hit and runs:
            hit = [max(runs, key=lambda r: r[1] - r[0])]
        if hit:
            xr = hit[0]
    res = []
    for band in bands:
        cells_here = cell_bitmaps(ink, band, xr=xr)
        if len(cells_here) < 5:          # page furniture (a decorative rule, a stray mark), not a text line
            continue
        res.append(cells_here)
    return img.size, res


def hamming_matrix(bms):
    A = np.stack([b.reshape(-1) for b in bms]).astype(np.uint8)     # (n, 1024)
    n = len(A)
    D = np.zeros((n, n), dtype=np.int16)
    for i in range(n):
        D[i] = np.count_nonzero(A != A[i], axis=1)
    return D


def analyse_page(path, canon, verbose=True):
    size, lines = page_cells(path)
    got = [len(c) for c in lines]
    want = [len(l) for l in canon]
    msg = {"page": os.path.basename(path), "size": size, "cells": sum(got), "runes": sum(want),
           "lines_cells": got, "lines_runes": want, "lines_match": got == want}
    if verbose:
        print(f"{os.path.basename(path)}  {size}  cells {msg['cells']} vs canon {msg['runes']}"
              f"  lines {len(got)}/{len(want)}  {'OK' if got == want else 'MISMATCH'}")
    if not msg["lines_match"]:
        if verbose:
            print("   per line cells:", got)
            print("   per line canon:", want)
        return msg, lines
    same, diff = [], []
    for band, c_line in zip(lines, canon):
        if len(band) != len(c_line):
            return msg, lines
        bms = [c[2] for c in band]
        D = hamming_matrix(bms)
        n = len(bms)
        for i in range(n):
            for j in range(i + 1, n):
                r = c_line[i] == c_line[j]
                (same if r else diff).append(int(D[i, j]))
    msg["pairs_same"] = len(same)
    msg["pairs_diff"] = len(diff)
    if same:
        msg["same_max"] = int(max(same))
        msg["same_p99"] = int(np.percentile(same, 99))
        msg["same_median"] = float(np.median(same))
    if diff:
        msg["diff_min"] = int(min(diff))
        msg["diff_p01"] = int(np.percentile(diff, 1))
        msg["diff_median"] = float(np.median(diff))
    if same and diff:
        msg["separation"] = msg["diff_min"] - msg["same_max"]
        msg["clean"] = bool(msg["same_max"] < msg["diff_min"])
    if verbose:
        print(f"   pairs: same-rune {len(same)} (max {msg.get('same_max')}, median {msg.get('same_median')}), "
              f"diff-rune {len(diff)} (min {msg.get('diff_min')}, median {msg.get('diff_median')}), "
              f"separation {msg.get('separation')}")
    return msg, lines


def main():
    if len(sys.argv) < 2:
        print(__doc__)
        return 2
    d = sys.argv[1]
    want = [int(x) for x in sys.argv[2:] if x.isdigit()]
    pages = canonical_lines()
    files = sorted(glob.glob(os.path.join(d, "p*.jpg")), key=lambda p: int(''.join(c for c in os.path.basename(p) if c.isdigit()) or -1))
    out = []
    for f in files:
        idx = int(''.join(c for c in os.path.basename(f) if c.isdigit()))
        if want and idx not in want:
            continue
        if idx >= len(pages):
            continue
        msg, _ = analyse_page(f, pages[idx])
        out.append(msg)
    ok = [m for m in out if m.get("clean")]
    print(f"\npages analysed {len(out)}; lines match {sum(1 for m in out if m['lines_match'])}; "
          f"clean separation {len(ok)}")
    json.dump(out, open(os.path.join(HERE, "glyph_identity.json"), "w"), indent=1)
    return 0


if __name__ == "__main__":
    sys.exit(main())
