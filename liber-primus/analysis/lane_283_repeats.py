"""Lane 283: repeated segments per page, the Kasiski signature, on exact page numbers.

Lane 282's per-page census showed that of the first fifteen pages only 13 and 14
resist every affine map of the rune alphabet, and page 14 visibly repeats a rune
segment inside one page.  A long repeat inside a short page is what a periodic key
produces when the same plaintext shape recurs, so this lane measures it everywhere:

  - the longest repeated substring (>= 6 runes) and where it repeats,
  - the gap, which for a periodic key is a multiple of the period,
  - a shuffle null on the same page's rune frequencies, so a repeat means something.
"""
import json
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import lane_277_master_gpos as m277  # noqa: E402

MINLEN = 6


def longest_repeats(seq, minlen=MINLEN):
    """all maximal repeats of the longest repeated length"""
    n = len(seq)
    lens = {}
    for i in range(n):
        for j in range(i + 1, n):
            L = 0
            while j + L < n and seq[i + L] == seq[j + L]:
                L += 1
            if L >= minlen:
                lens[(i, j)] = L
    if not lens:
        return 0, []
    best = max(lens.values())
    out = []
    for (i, j), L in sorted(lens.items(), key=lambda kv: -kv[1]):
        if L < best:
            break
        # skip pairs contained in an earlier reported repeat with the same gap
        if any(r["a"] <= i and r["b"] <= j and r["len"] > L for r in out):
            continue
        out.append({"a": i, "b": j, "gap": j - i, "len": L,
                    "text": "".join(m277.STD[seq[k]] for k in range(i, i + L))})
    return best, out


def main():
    pages = m277.parse_master()
    IDX = m277.IDX
    rng = np.random.default_rng(3301)
    out = {"minlen": MINLEN, "pages": {}}
    for pi, runes in enumerate(pages, 1):
        seq = [IDX[ch] for ch in runes]
        if len(seq) < 2 * MINLEN:
            out["pages"][pi] = {"runes": len(seq), "note": "too short"}
            continue
        best, rep = longest_repeats(seq)
        arr = np.array(seq, dtype=np.int32)
        trials = 400 if len(seq) <= 300 else 80
        null = []
        for _ in range(trials):
            s = rng.permutation(arr).tolist()
            b, _r = longest_repeats(s)
            null.append(b)
        rec = {"runes": len(seq), "longest": best, "repeats": rep[:6],
               "null_mean": round(float(np.mean(null)), 2),
               "null_p95": float(np.percentile(null, 95)),
               "excess": bool(best > float(np.percentile(null, 95)))}
        out["pages"][pi] = rec
    print(json.dumps(out, ensure_ascii=False, indent=1))
    with open(os.path.join(m277.LP, "analysis", "lane_283_repeats.json"), "w", encoding="utf-8") as fh:
        json.dump(out, fh, ensure_ascii=False, indent=1)
    return 0


if __name__ == "__main__":
    sys.exit(main())
