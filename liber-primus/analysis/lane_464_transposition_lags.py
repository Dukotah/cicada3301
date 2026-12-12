"""Lane 464: the transposition search with the key period free of the width, and width seven.

K-INST-79 excluded columnar transpositions of width three to six whose key period equals the width - the
case where the encipherer's one number does both jobs.  Two gaps were named: a width above six, and a
key period different from the width.  Both are cheap to close with the same machinery, because the
statistic is order-sensitive already: un-transpose by a candidate order, solve the per-class shift for a
candidate period L, decode, and read the result.  The cost is only the product of the two enumerations.

So widths three to seven (5 910 column orders) cross key periods two to ten are searched per block, and
each (width, period) pair is standardised by the spread across its own orders, which is the matched null
K-INST-75 asks for.  Power: a passage enciphered at period five and transposed at width four, which no
version of the earlier search could have found.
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
import lane_463_transposition_search as l463  # noqa: E402

N = 29
PATH = os.path.join(HERE, "lane_464_transposition_lags.json")
WIDTHS = (3, 4, 5, 6, 7)
LAGS = (2, 3, 4, 5, 6, 7, 8, 9, 10)


def decode_and_score(V, L):
    """Per-class unigram key at period L, then the quadgram score of the decode."""
    k, n = V.shape
    keys = np.empty((k, L), dtype=np.int64)
    for c in range(L):
        sel = np.arange(n) % L == c
        hist = np.zeros((k, N))
        rows = np.repeat(np.arange(k), int(sel.sum()))
        np.add.at(hist, (rows, V[:, sel].reshape(-1)), 1.0)
        keys[:, c] = np.argmax(hist @ l456._SHIFT.T, axis=1)
    p = (V - keys[:, np.arange(n) % L]) % N
    idx = p[:, :-3] * N ** 3 + p[:, 1:-2] * N ** 2 + p[:, 2:-1] * N + p[:, 3:]
    sc = l456.QLOG[idx].mean(axis=1)
    return (sc - l456.QM) / l456.QS, keys


def scan(c, detail=False):
    best = (-1e18, None, None, None, None)
    rows = []
    for w in WIDTHS:
        if w > len(c):
            continue
        idx, perms = l463.index_matrix(len(c), w)
        V = c[idx]
        for L in LAGS:
            if L > len(c) // 8:
                continue
            z, _ = decode_and_score(V, L)
            j = int(np.argmax(z))
            mu, sd = float(z.mean()), float(z.std())
            excess = (float(z[j]) - mu) / (sd + 1e-9)
            rows.append(dict(width=w, lag=L, z=round(float(z[j]), 2), mean=round(mu, 2), sd=round(sd, 2),
                             excess=round(excess, 2), perm=[int(x) for x in perms[j]]))
            if excess > best[0]:
                best = (excess, w, L, tuple(int(x) for x in perms[j]), float(z[j]))
    if detail:
        return best, rows
    return best


def main():
    out = json.load(open(PATH)) if os.path.exists(PATH) else {}
    out.setdefault("blocks", {})

    if "plant" not in out:
        out["plant"] = {}
        for w, perm, L in ((4, (2, 0, 3, 1), 5), (7, (3, 0, 6, 1, 5, 2, 4), 6)):
            rng = np.random.default_rng(4640 + w)
            pt = l452.markov(240, 61 + w)
            key = rng.integers(0, N, size=L)
            V = (pt + key[np.arange(len(pt)) % L]) % N
            n = len(V)
            lens = [(n - c + w - 1) // w for c in range(w)]
            offs = np.concatenate([[0], np.cumsum([lens[c] for c in perm])])
            C = np.empty(n, dtype=np.int64)
            pos = np.arange(n)
            for ci, col in enumerate(perm):
                sel = pos % w == col
                C[offs[ci] + (pos[sel] // w)] = V[sel]
            best, rows = scan(C, detail=True)
            found = bool(best[1] == w and best[2] == L and list(best[3]) == list(perm))
            out["plant"]["%d_%d" % (w, L)] = dict(true_width=w, true_lag=L, true_perm=list(perm), best=best,
                                                   found=found, cleartext_z=round(l456.quad_score(pt), 2))
            print("plant w=%d L=%d order %s: best excess %.2f at w=%s L=%s order %s, truth found %s (cleartext %.2f)"
                  % (w, L, perm, best[0], best[1], best[2], best[3], found, l456.quad_score(pt)), flush=True)
            with open(PATH, "w") as fh:
                json.dump(out, fh, indent=2, sort_keys=True)
                fh.write("\n")

    for page in l451.unsolved():
        tag = str(page)
        if tag in out["blocks"]:
            continue
        c = l451.block(page)
        best = scan(c)
        out["blocks"][tag] = dict(len=int(len(c)), excess=round(best[0], 2), width=best[1], lag=best[2],
                                  perm=list(best[3]), z=round(best[4], 2))
        print("page %-3s len=%3d best excess %.2f at width %s lag %s (z %.2f)"
              % (page, len(c), best[0], best[1], best[2], best[4]), flush=True)
        with open(PATH, "w") as fh:
            json.dump(out, fh, indent=2, sort_keys=True)
            fh.write("\n")
    return 0


if __name__ == "__main__":
    sys.exit(main())
