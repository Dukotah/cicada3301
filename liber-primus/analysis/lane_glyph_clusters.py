"""Lane 148 -- glyph-cluster bijectivity: verify the transcription from the images without reading a single rune.

The corpus has one witness (GAPS-B G-01): every transcription resolves to a single 2015 reader, copied.  Vision
re-transcription failed (Avenue 1: 0.145 alignment).  But the pages are machine-set from one font, so *identical
runes print identical bitmaps*: segmentation plus clustering gives a class string whose equality pattern can be
compared with the canonical string's equality pattern.  If the two partitions coincide on a page, the transcription
is verified on that page up to a renaming of the classes -- and the renaming is pinned by the solved pages.

This first pass does the mechanical half: segment, cluster, and report per line (a) the number of rune cells,
(b) the number of distinct classes, against the canonical per-line rune count and the canonical partition.

Usage: python3 lane_glyph_clusters.py <page.jpg> [page_index] [--dump]
"""
from __future__ import annotations

import json
import os
import sys

import numpy as np
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

RUNES = "ᚠᚢᚦᚩᚱᚳᚷᚹᚻᚾᛁᛄᛇᛈᛉᛋᛏᛒᛖᛗᛚᛝᛟᛞᚪᚫᚣᛡᛠ"
RUNESET = set(RUNES)


def canonical_pages(path=None):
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


def line_bands(ink, min_h=25, min_frac=0.004):
    rows = ink.sum(axis=1)
    thr = max(2, ink.shape[1] * min_frac)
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


def cells(ink, band, gap=0, tall=0.55):
    """Column runs inside a band -> (x0, x1, is_rune).  Runes are the tall cells; separators are short."""
    sub = ink[band[0]:band[1], :]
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
    # merge runs separated by fewer than `gap` blank columns (kerning inside a glyph)
    merged = []
    for r in runs:
        if merged and r[0] - merged[-1][1] < gap:
            merged[-1] = (merged[-1][0], r[1])
        else:
            merged.append(list(r) if False else (r[0], r[1]))
    out = []
    band_h = band[1] - band[0]
    for x0, x1 in merged:
        cell = sub[:, x0:x1]
        ys = np.where(cell.any(axis=1))[0]
        h = (ys[-1] - ys[0] + 1) if len(ys) else 0
        out.append((x0, x1, h >= tall * band_h, h))
    return out


def bitmap(sub, box, n=20):
    x0, x1, _ = box[0], box[1], box[2]
    cell = sub[:, x0:x1]
    ys = np.where(cell.any(axis=1))[0]
    if not len(ys):
        return None
    crop = cell[ys[0]:ys[-1] + 1]
    im = Image.fromarray((crop * 255).astype(np.uint8))
    im = im.resize((n, n), Image.LANCZOS)
    a = np.asarray(im) > 96
    return a


def cluster(bitmaps, max_dist=26):
    """Greedy nearest-prototype clustering on Hamming distance; returns (labels, prototypes)."""
    protos, labels = [], []
    for b in bitmaps:
        if b is None:
            labels.append(-1)
            continue
        best, bi = 10 ** 9, -1
        for i, p in enumerate(protos):
            d = int(np.count_nonzero(b != p))
            if d < best:
                best, bi = d, i
        if best <= max_dist:
            labels.append(bi)
        else:
            protos.append(b)
            labels.append(len(protos) - 1)
    return labels, protos


def partition_signature(seq):
    """Canonical form of the equality pattern: relabel classes by first appearance."""
    m, out = {}, []
    for s in seq:
        if s not in m:
            m[s] = len(m)
        out.append(m[s])
    return out


def main():
    if len(sys.argv) < 2:
        print(__doc__)
        return 2
    path = sys.argv[1]
    idx = int(sys.argv[2]) if len(sys.argv) > 2 and not sys.argv[2].startswith("--") else None
    pages = canonical_pages()
    img = Image.open(path).convert("L")
    g = np.asarray(img, dtype=np.uint8)
    ink = g < 128
    bands = line_bands(ink)
    print(f"page {os.path.basename(path)}  {img.size}  ink pixels {int(ink.sum())}  line bands {len(bands)}")
    rows = []
    all_classes = []
    for (y0, y1) in bands:
        sub = ink[y0:y1, :]
        cl = cells(ink, (y0, y1))
        rune_cells = [c for c in cl if c[2]]
        bms = [bitmap(sub, c) for c in rune_cells]
        labels, protos = cluster(bms)
        rows.append((len(rune_cells), len(protos), labels))
        all_classes.extend(labels)
    print(f"  rune cells {sum(r[0] for r in rows)}  distinct classes (per line, summed) {sum(r[1] for r in rows)}")
    # global clustering across the whole page
    allbm = []
    for (y0, y1) in bands:
        sub = ink[y0:y1, :]
        for c in cells(ink, (y0, y1)):
            if c[2]:
                allbm.append(bitmap(sub, c))
    glab, gproto = cluster(allbm)
    print(f"  global: {len(allbm)} rune bitmaps -> {len(gproto)} classes")
    if idx is not None and idx < len(pages):
        canon = pages[idx]
        print(f"  canonical page {idx}: {len(canon)} lines, {sum(len(l) for l in canon)} runes")
        print(f"  {'ln':>3} {'cells':>6} {'canon':>6} {'classes':>8} {'canon-cls':>10} {'pattern-eq':>10}")
        k = 0
        for i, (n_cells, n_cls, labels) in enumerate(rows):
            if i >= len(canon):
                break
            c_line = canon[i]
            seg = glab[k:k + n_cells]
            k += n_cells
            eq = (partition_signature(seg) == partition_signature(c_line)) if len(seg) == len(c_line) else None
            print(f"  {i:>3} {n_cells:>6} {len(c_line):>6} {len(set(seg)):>8} {len(set(c_line)):>10} {str(eq):>10}")
        if "--dump" in sys.argv:
            json.dump({"rows": [[n, c, lab] for n, c, lab in rows], "global": glab},
                      open(os.path.join(HERE, "glyph_clusters_dump.json"), "w"))
    return 0


if __name__ == "__main__":
    sys.exit(main())
