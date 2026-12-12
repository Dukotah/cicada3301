"""Lane 467: the columnar transposition with the key period taken out to twenty.

Lane 465's family stops at period ten, because with 240 runes a class of twenty runes is about as short
as a unigram can be asked to work with (K-INST-67: forty-two per cent at twelve, ninety-one at
forty-eight).  But the shortlist-and-refine design does not have to obey that limit: the unigram only
has to put the right triple somewhere in twenty-five places, and the quadgram refinement repairs the
rest.  So the same pipeline is run with periods from two to twenty, which is the region between the
per-block ceiling of the ladder (about six) and the aligned-key families (which need no transposition).

Power is the question that decides whether the lane is worth running on the corpus, so it is measured
first at period fifteen, where a class holds sixteen runes and the unigram stage is weak by construction.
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
import lane_465_transposition_refined as l465  # noqa: E402

N = 29
PATH = os.path.join(HERE, "lane_467_period20.json")
WIDTHS = (3, 4, 5, 6, 7)
LAGS = tuple(range(2, 21))
SHORTLIST = 25


def scan(c):
    cands = []
    for w in WIDTHS:
        if w > len(c):
            continue
        idx, perms = l463.index_matrix(len(c), w)
        V = c[idx]
        for L in LAGS:
            if L > len(c) // 6:
                continue
            total, _ = l465.uni_score(V, L)
            order = np.argsort(-total)[:3]
            for j in order:
                cands.append((float(total[j]), w, L, j))
    cands.sort(reverse=True)
    best = None
    for _, w, L, j in cands[:SHORTLIST]:
        idx, perms = l463.index_matrix(len(c), w)
        V = c[idx[j]]
        _, keys = l465.uni_score(V[None, :], L)
        sc, _ = l465.refine(V, keys[0])
        if best is None or sc > best[0]:
            best = (sc, w, L, tuple(int(x) for x in perms[j]))
    return best


def main():
    out = json.load(open(PATH)) if os.path.exists(PATH) else {}
    out.setdefault("blocks", {})

    if "plant" not in out:
        out["plant"] = {}
        for w, perm, L in ((4, (2, 0, 3, 1), 15), (6, (5, 2, 0, 4, 1, 3), 13)):
            rng = np.random.default_rng(4670 + L)
            pt = l452.markov(240, 91 + L)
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
            sc, ww, LL, pp = scan(C)
            ok = bool(ww == w and list(pp) == list(perm) and LL % L == 0)
            out["plant"]["%d_%d" % (w, L)] = dict(true_width=w, true_lag=L, true_perm=list(perm), found=ok,
                                                   width=ww, lag=LL, perm=list(pp), z=round(sc, 2),
                                                   cleartext_z=round(l456.quad_score(pt), 2))
            print("plant w=%d L=%d -> w=%s L=%s order %s z=%.2f found %s (cleartext %.2f)"
                  % (w, L, ww, LL, pp, sc, ok, l456.quad_score(pt)), flush=True)
            with open(PATH, "w") as fh:
                json.dump(out, fh, indent=2, sort_keys=True)
                fh.write("\n")
    return 0


if __name__ == "__main__":
    sys.exit(main())
