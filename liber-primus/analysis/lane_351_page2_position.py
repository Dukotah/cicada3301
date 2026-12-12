"""Where inside page 2 does the monogram excess sit, and is the page a known plaintext?

Lane 350 established that page 2's monogram is non-uniform at Bonferroni p = 1.4e-5 under both a uniform and a
block-frequency null, and that the excess is spread over six runes rather than carried by one.  A per-rune
non-uniformity can come from three very different things: a partly-clear page (title runes counted as ciphertext), a
short-key polyalphabetic stage that fails to flatten this page only, or a genuinely different construction.  They
separate on position: a clear header clusters at the start, a short key cycles with period k, a different
construction shows no position structure at all.  This prints the page, the per-rune counts against expectation,
and the chi-square of each half and of each residue class under every period from 2 to 20.
"""
import json
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import lane_264_lp2_prime_scan as m264  # noqa: E402
import lane_277_master_gpos as m277  # noqa: E402

N = 29
CLEARTEXT = {1, 4, 5, 6, 7, 8, 9, 10, 11, 12, 15, 73}


def chi2_stat(counts, expected):
    counts = np.asarray(counts, dtype=np.float64)
    expected = np.asarray(expected, dtype=np.float64)
    keep = expected > 0
    return float((((counts - expected) ** 2) / expected)[keep].sum())


def main():
    pages = m277.parse_master()
    IDX = m277.IDX
    unsolved = [n for n, t in enumerate(pages, start=1) if n not in CLEARTEXT and len(t) >= 40]
    counts = {n: np.bincount(np.array([IDX[c] for c in pages[n - 1]], dtype=np.int32), minlength=N).astype(float)
              for n in unsolved}
    block = np.sum(list(counts.values()), axis=0)
    block_freq = block / block.sum()

    out = {}
    for target in (2, 3):
        runes = [IDX[c] for c in pages[target - 1]]
        a = np.array(runes, dtype=np.int32)
        size = len(a)
        c = np.bincount(a, minlength=N).astype(float)
        exp = block_freq * size
        half = size // 2
        res = {"n": size, "counts": [int(v) for v in c],
               "ratio_to_expect": [round(float(v), 3) for v in (c / np.maximum(exp, 1e-9))],
               "chi_first_half": round(chi2_stat(np.bincount(a[:half], minlength=N), block_freq * half), 2),
               "chi_second_half": round(chi2_stat(np.bincount(a[half:], minlength=N), block_freq * (size - half)), 2)}
        # position structure: for each of the six excess runes, where do its occurrences sit?
        order = np.argsort(-(c - exp))
        res["excess_positions"] = {}
        for j in order[:6]:
            pos = np.flatnonzero(a == j)
            if len(pos) > 12:
                pos = pos[:12]
            res["excess_positions"][str(int(j))] = [int(p) for p in pos]
        # per-period monogram flatness on this page alone
        per = {}
        for k in range(2, 21):
            tot = 0.0
            cnt = 0
            for r in range(k):
                sub = a[r::k]
                if len(sub) < 30:
                    continue
                tot += chi2_stat(np.bincount(sub, minlength=N), block_freq * len(sub))
                cnt += 1
            if cnt:
                per[k] = round(tot / cnt, 2)
        res["per_period_mean_chi"] = per
        res["text"] = pages[target - 1]
        out[str(target)] = res

    print(json.dumps({k: {kk: vv for kk, vv in v.items() if kk != "text"} for k, v in out.items()},
                     ensure_ascii=False, indent=1), flush=True)
    for t in (2, 3):
        print("\n--- page", t, "---\n", out[str(t)]["text"], flush=True)
    with open(os.path.join(m264.LP, "analysis", "lane_351_page2_position.json"), "w", encoding="utf-8") as fh:
        json.dump(out, fh, ensure_ascii=False, indent=1)


if __name__ == "__main__":
    main()
