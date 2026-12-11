"""Lane 154 -- leave-one-page-out classification of every glyph cell, at higher resolution.

Lane 153 verified positions and the addendum verified label *consistency*; both would accept a systematically misread
near-identical pair (`ᚪ/ᚩ`, `ᛚ/ᚹ`), which is exactly the error class that changes one rune in 29 and therefore the whole
downstream stream.  This tests the labels instead: build one centroid per canonical rune from 13 pages, classify the
14th page's cells by nearest centroid, and ask how often the classifier agrees with the transcription -- with the
ambiguity pairs broken out.

Resolution matters here: at 48x48 the two members of a pair differ by 27-35 bits of 2 304, which is near the noise
floor.  This lane renders cells at 80x80 with aspect preserved.

Usage: python3 lane_glyph_sharp.py <pages_dir> [npx] [page indices...]
"""
from __future__ import annotations

import glob
import json
import os
import sys
from collections import Counter

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import lane_glyph_identity as L  # noqa: E402

AMBIG = [("ᚪ", "ᚩ"), ("ᛚ", "ᚹ"), ("ᚦ", "ᚹ"), ("ᛖ", "ᛗ"), ("ᚢ", "ᚣ")]


def load(pages_dir, want, npx):
    L.NPIX = npx                       # the bitmap size the segmenter renders at
    canon = L.canonical_lines()
    files = sorted(glob.glob(os.path.join(pages_dir, "p*.jpg")),
                   key=lambda p: int(''.join(c for c in os.path.basename(p) if c.isdigit()) or -1))
    pages = {}
    for f in files:
        idx = int(''.join(c for c in os.path.basename(f) if c.isdigit()))
        if want and idx not in want:
            continue
        if idx >= len(canon) or os.path.getsize(f) < 20000:
            continue
        _, lines = L.page_cells(f)
        if [len(c) for c in lines] != [len(l) for l in canon[idx]]:
            print(f"  skip p{idx}: segmentation does not reproduce the canonical counts")
            continue
        cells = []
        for band, c_line in zip(lines, canon[idx]):
            for k, (x0, x1, bm) in enumerate(band):
                cells.append((c_line[k], bm.astype(np.float32)))
        pages[idx] = cells
    return pages


def main():
    if len(sys.argv) < 2:
        print(__doc__)
        return 2
    pages_dir = sys.argv[1]
    npx = int(sys.argv[2]) if len(sys.argv) > 2 and sys.argv[2].isdigit() else 80
    want = {int(x) for x in sys.argv[3:] if x.isdigit()}
    pages = load(pages_dir, want, npx)
    print(f"pages: {sorted(pages)}; cells {sum(len(v) for v in pages.values())}; bitmap {npx}x{npx}")

    labels_all = sorted({lab for cells in pages.values() for lab, _ in cells})
    correct = total = 0
    conf = Counter()
    amb_stats = {k: [0, 0] for k in
                 [tuple(sorted(p)) for p in AMBIG]}
    for test_page, cells in pages.items():
        cent, counts = {}, Counter()
        for page, cs in pages.items():
            if page == test_page:
                continue
            acc = {}
            for lab, bm in cs:
                acc.setdefault(lab, []).append(bm)
            for lab, arr in acc.items():
                a = np.mean(np.stack(arr), axis=0)
                cent[lab] = cent[lab] + a if lab in cent else a
                counts[lab] += 1
        for lab in list(cent):
            cent[lab] /= counts[lab]
        labs = [l for l in labels_all if l in cent]
        C = np.stack([cent[l] for l in labs])
        for lab, bm in cells:
            if lab not in cent:
                continue
            d = np.abs(C - bm[None, :, :]).sum(axis=(1, 2))
            j = int(np.argmin(d))
            total += 1
            if labs[j] == lab:
                correct += 1
            else:
                conf[(lab, labs[j])] += 1
            for a, b in [tuple(sorted(p)) for p in AMBIG]:
                if lab in (a, b):
                    amb_stats[(a, b)][1] += 1
                    if labs[j] == lab:
                        amb_stats[(a, b)][0] += 1
    print(f"leave-one-page-out agreement: {correct}/{total} = {correct / max(1, total):.4f}")
    print("most frequent confusions (transcribed -> classified):")
    for (a, b), n in conf.most_common(12):
        print(f"   {a} -> {b}: {n}")
    print("ambiguity pairs, accuracy within the pair:")
    for (a, b), (ok, n) in amb_stats.items():
        if n:
            print(f"   {a}/{b}: {ok}/{n} = {ok / n:.4f}")
    json.dump({"npx": npx, "correct": correct, "total": total,
               "confusions": [[a, b, n] for (a, b), n in conf.most_common()],
               "ambiguity": {f"{a}/{b}": v for (a, b), v in amb_stats.items()}},
              open(os.path.join(HERE, "glyph_sharp.json"), "w"), ensure_ascii=False, indent=1)
    return 0


if __name__ == "__main__":
    sys.exit(main())
