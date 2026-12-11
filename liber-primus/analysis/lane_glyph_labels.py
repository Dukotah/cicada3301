"""Cross-page label consistency, by per-page centroids instead of a global clustering threshold.

Lane 153 verified glyph *positions* on 14 pages, which a renaming of the alphabet would pass unchanged.  This asks the
label question without any threshold tuning: build one mean bitmap per canonical rune per page, then for each page
pair and each rune ask whether the nearest centroid on the other page is the centroid of the *same* rune.  If the
transcription uses one symbol per letter consistently, that is near 1.0; if two runes were swapped between pages, or
one rune's glyph varies, it is not.

Usage: python3 lane_glyph_labels.py <pages_dir> [page indices...]
"""
from __future__ import annotations

import glob
import itertools
import json
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import lane_glyph_identity as L  # noqa: E402

MIN_COUNT = 3        # a centroid needs at least this many instances on the page to be trusted


def centroids(pages_dir, want):
    canon = L.canonical_lines()
    files = sorted(glob.glob(os.path.join(pages_dir, "p*.jpg")),
                   key=lambda p: int(''.join(c for c in os.path.basename(p) if c.isdigit()) or -1))
    out = {}
    for f in files:
        idx = int(''.join(c for c in os.path.basename(f) if c.isdigit()))
        if idx not in want or idx >= len(canon):
            continue
        _, lines = L.page_cells(f)
        if [len(c) for c in lines] != [len(l) for l in canon[idx]]:
            print(f"  skip p{idx}: segmentation does not reproduce the canonical counts")
            continue
        acc = {}
        for band, c_line in zip(lines, canon[idx]):
            for k, (x0, x1, bm) in enumerate(band):
                acc.setdefault(c_line[k], []).append(bm.astype(np.float32))
        cent = {}
        for lab, arr in acc.items():
            if len(arr) >= MIN_COUNT:
                cent[lab] = np.mean(np.stack(arr), axis=0)
        out[idx] = cent
    return out


def main():
    if len(sys.argv) < 2:
        print(__doc__)
        return 2
    d = sys.argv[1]
    want = {int(x) for x in sys.argv[2:] if x.isdigit()}
    cent = centroids(d, want)
    pages = sorted(cent)
    print(f"pages with usable centroids: {len(pages)}; runes per page {[len(cent[p]) for p in pages]}")
    correct = total = 0
    errors = []
    for a, b in itertools.combinations(pages, 2):
        la, lb = sorted(cent[a]), sorted(cent[b])
        common = [x for x in la if x in lb]
        B = np.stack([cent[b][x] for x in lb]).astype(np.float32)      # (m, 48, 48)
        for x in common:
            v = cent[a][x]
            dist = np.abs(B - v[None, :, :]).sum(axis=(1, 2))
            j = int(np.argmin(dist))
            total += 1
            if lb[j] == x:
                correct += 1
            else:
                errors.append((a, b, x, lb[j], float(dist[j]), float(dist[lb.index(x)])))
    print(f"cross-page nearest-centroid agreement: {correct}/{total} = {correct / max(1, total):.4f}")
    if errors:
        print("disagreements (page A, page B, rune on A, nearest on B, distance, distance to its own):")
        for e in errors[:20]:
            print(f"   p{e[0]} p{e[1]}  {e[2]} -> {e[3]}   {e[4]:.0f} vs {e[5]:.0f}")
    json.dump({"pages": pages, "correct": correct, "total": total,
               "errors": errors}, open(os.path.join(HERE, "glyph_labels.json"), "w"),
              ensure_ascii=False, indent=1)
    return 0


if __name__ == "__main__":
    sys.exit(main())
