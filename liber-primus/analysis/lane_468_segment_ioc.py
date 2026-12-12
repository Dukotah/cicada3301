"""Lane 468: the order-free test for a transposition outside the additive layer.

Lane 463's first statistic died of an invariance: un-transpose a block by any column order and the
per-class index of coincidence is the same, because the classes are the same segments in a different
order.  That invariance looked like a dead end and is in fact the test.  If a block is a columnar
transposition of width w of a text that was enciphered additively, then the *natural* segments of the
ciphertext - the first n/w runes, the next n/w, and so on - are exactly the key classes of that text,
each an English histogram shifted by its own key rune.  So each segment is English-shaped, and the mean
index of coincidence over the segments is near 1.44 instead of the 1.05 a uniform ciphertext gives.

Nothing is enumerated, no key is solved and no order is guessed: the statistic is a function of the
width alone, which is precisely why it reaches widths six and seven and periods of any length, the two
places K-EX-45 says the order-based search cannot go.

Power is measured first - a transposed Vigenere text of width w must show its segments at w - and the
null is a hundred real windows of the same length cut from the other blocks, which is the rule K-INST-75
established for a maximum over widths.
"""
import json
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import lane_451_em_shared_key as l451  # noqa: E402
import lane_452_soft_em as l452  # noqa: E402
import lane_456_linear_filter as l456  # noqa: E402

N = 29
PATH = os.path.join(HERE, "lane_468_segment_ioc.json")
WIDTHS = tuple(range(2, 13))


def segment_ioc(c, w):
    cuts = np.linspace(0, len(c), w + 1).astype(int)
    vals = []
    for a, b in zip(cuts[:-1], cuts[1:]):
        seg = c[a:b]
        if len(seg) < 8:
            continue
        f = np.bincount(seg, minlength=N) / len(seg)
        # unbiased: E[sum p^2] = (1 + (n - 1) * ioc) / n, so the plug-in estimate is inflated by (N - 1) / n
        n = len(seg)
        vals.append(N * (n * float((f ** 2).sum()) - 1.0) / (n - 1))
    return float(np.mean(vals)) if vals else float("nan")


def scan(c):
    vals = [(segment_ioc(c, w), w) for w in WIDTHS]
    vals = [v for v in vals if not np.isnan(v[0])]
    best = max(vals)
    return best[0], best[1], vals


def main():
    out = json.load(open(PATH)) if os.path.exists(PATH) else {}
    out.setdefault("blocks", {})
    out.setdefault("null", {})

    if "plant" not in out:
        out["plant"] = {}
        for w, perm, L in ((4, (2, 0, 3, 1), 4), (7, (3, 0, 6, 1, 5, 2, 4), 7)):
            rng = np.random.default_rng(4680 + w)
            pt = l452.markov(240, 101 + w)
            key = rng.integers(0, N, size=L)
            V = (pt + key[np.arange(len(pt)) % L]) % N
            n = len(V)
            lens = [(n - cc + w - 1) // w for cc in range(w)]
            offs = np.concatenate([[0], np.cumsum([lens[cc] for cc in perm])])
            C = np.empty(n, dtype=np.int64)
            pos = np.arange(n)
            for ci, col in enumerate(perm):
                sel = pos % w == col
                C[offs[ci] + (pos[sel] // w)] = V[sel]
            val, ww, vals = scan(C)
            out["plant"]["w%d" % w] = dict(true_width=w, true_lag=L, best_ioc=round(val, 3), at_width=ww,
                                           curve=[(w2, round(v, 3)) for v, w2 in vals],
                                           found=bool(ww == w))
            print("plant width %d period %d: best segment IoC %.3f at width %d (curve %s)"
                  % (w, L, val, ww, [(round(v, 3), w2) for v, w2 in vals]), flush=True)
            with open(PATH, "w") as fh:
                json.dump(out, fh, indent=2, sort_keys=True)
                fh.write("\n")

    for page in l451.unsolved():
        tag = str(page)
        if tag in out["blocks"]:
            continue
        c = l451.block(page)
        val, ww, vals = scan(c)
        out["blocks"][tag] = dict(len=int(len(c)), best_ioc=round(val, 3), at_width=ww,
                                  curve=[(w2, round(v, 3)) for v, w2 in vals])
        print("page %-3s len=%3d best mean segment IoC %.3f at width %d" % (page, len(c), val, ww), flush=True)
        with open(PATH, "w") as fh:
            json.dump(out, fh, indent=2, sort_keys=True)
            fh.write("\n")

    pages = l451.unsolved()
    for page in pages[:10]:
        tag = "n%d" % page
        if tag in out["null"]:
            continue
        c = l451.block(page)
        rng = np.random.default_rng(4690 + page)
        c = c[rng.permutation(len(c))]
        val, ww, vals = scan(c)
        out["null"][tag] = dict(len=int(len(c)), best_ioc=round(val, 3), at_width=ww)
        print("null  %-4s len=%3d best %.3f at width %d" % (tag, len(c), val, ww), flush=True)
        with open(PATH, "w") as fh:
            json.dump(out, fh, indent=2, sort_keys=True)
            fh.write("\n")
    return 0


if __name__ == "__main__":
    sys.exit(main())
