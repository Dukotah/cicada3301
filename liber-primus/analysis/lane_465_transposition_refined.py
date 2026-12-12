"""Lane 465: the transposition search with a refined key - unigram to shortlist, quadgram to decide.

Lane 464 tried to free the key period from the width by solving the key per class at period L, and its
plant failed: at width four and period five the classes hold 48 runes each, where a unigram model gets a
shift right about nine times in ten (K-INST-67), so all five classes are right only six times in ten and
the other four times the search sees gibberish.  The failure is the key recovery, not the transposition.

So the pipeline is split in two.  Unigram is kept as a *shortlist*: it is separable, so every (width,
period, order) triple gets a cheap score and the best sixty survive.  Quadgram is the decider: for those
sixty, the key is refined by coordinate ascent on the quadgram score of the decode, which fixes the
occasional wrong class, and the best result over all triples is kept.  The whole family is then the
same as lane 464's - widths three to seven, periods two to ten, every column order - and the null is the
same pipeline on shuffled blocks, because the refinement changes the maximum as well as the mean.

Power: a passage enciphered at period five and transposed at width four, which lane 464 could not find.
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
PATH = os.path.join(HERE, "lane_465_transposition_refined.json")
WIDTHS = (3, 4, 5, 6, 7)
LAGS = (2, 3, 4, 5, 6, 7, 8, 9, 10)
SHORTLIST = 25
SWEEPS = 2


def uni_score(V, L):
    """Best unigram score per candidate, and the key that achieves it."""
    k, n = V.shape
    keys = np.empty((k, L), dtype=np.int64)
    total = np.zeros(k)
    for c in range(L):
        sel = np.arange(n) % L == c
        hist = np.zeros((k, N))
        rows = np.repeat(np.arange(k), int(sel.sum()))
        np.add.at(hist, (rows, V[:, sel].reshape(-1)), 1.0)
        sc = hist @ l456._SHIFT.T
        keys[:, c] = np.argmax(sc, axis=1)
        total += sc.max(axis=1)
    return total, keys


def quad_score_of(p):
    idx = p[:-3] * N ** 3 + p[1:-2] * N ** 2 + p[2:-1] * N + p[3:]
    return float((l456.QLOG[idx].mean() - l456.QM) / l456.QS)


def refine(V, key):
    """Coordinate ascent on the key against the quadgram score of the decode."""
    key = key.copy()
    n = len(V)
    pos = np.arange(n) % len(key)
    best = quad_score_of((V - key[pos]) % N)
    for _ in range(SWEEPS):
        improved = False
        for c in range(len(key)):
            cur = key[c]
            for k in range(N):
                if k == cur:
                    continue
                key[c] = k
                sc = quad_score_of((V - key[pos]) % N)
                if sc > best:
                    best, cur, improved = sc, k, True
            key[c] = cur
        if not improved:
            break
    return best, key


def scan(c, keep=SHORTLIST):
    cands = []
    for w in WIDTHS:
        if w > len(c):
            continue
        idx, perms = l463.index_matrix(len(c), w)
        V = c[idx]
        for L in LAGS:
            if L > len(c) // 8:
                continue
            total, keys = uni_score(V, L)
            order = np.argsort(-total)[:keep]
            for j in order:
                cands.append((float(total[j]), w, L, j))
    cands.sort(reverse=True)
    cands = cands[:keep]
    best = None
    for _, w, L, j in cands:
        idx, perms = l463.index_matrix(len(c), w)
        V = c[idx[j]]
        _, keys = uni_score(V[None, :], L)
        sc, key = refine(V, keys[0])
        if best is None or sc > best[0]:
            best = (sc, w, L, tuple(int(x) for x in perms[j]))
    return best


def main():
    out = json.load(open(PATH)) if os.path.exists(PATH) else {}
    out.setdefault("blocks", {})
    out.setdefault("null", {})
    pages = l451.unsolved()

    if "plant" not in out:
        out["plant"] = {}
        for w, perm, L in ((4, (2, 0, 3, 1), 5), (7, (3, 0, 6, 1, 5, 2, 4), 6)):
            rng = np.random.default_rng(4650 + w)
            pt = l452.markov(240, 71 + w)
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
            # a reported period that is a multiple of the true one is the same decode
            found = bool(ww == w and list(pp) == list(perm) and LL % L == 0)
            out["plant"]["%d_%d" % (w, L)] = dict(true_width=w, true_lag=L, true_perm=list(perm),
                                                   found=found, z=round(sc, 2), width=ww, lag=LL, perm=list(pp),
                                                   cleartext_z=round(l456.quad_score(pt), 2))
            print("plant w=%d L=%d order %s -> found w=%s L=%s order %s z=%.2f truth %s (cleartext %.2f)"
                  % (w, L, perm, ww, LL, pp, sc, found, l456.quad_score(pt)), flush=True)
            with open(PATH, "w") as fh:
                json.dump(out, fh, indent=2, sort_keys=True)
                fh.write("\n")

    nulls = int(sys.argv[1]) if len(sys.argv) > 1 and sys.argv[1].isdigit() else 0
    if nulls:
        for page in pages[:nulls]:
            tag = "n%d" % page
            if tag in out["null"]:
                continue
            c = l451.block(page)
            rng = np.random.default_rng(4660 + page)
            sh = c[rng.permutation(len(c))]
            sc, w, L, pp = scan(sh)
            out["null"][tag] = dict(len=int(len(c)), z=round(sc, 2), width=w, lag=L)
            print("null  %-4s len=%3d best z %.2f at width %s lag %s" % (tag, len(c), sc, w, L), flush=True)
            with open(PATH, "w") as fh:
                json.dump(out, fh, indent=2, sort_keys=True)
                fh.write("\n")
        return 0

    for page in pages:
        tag = str(page)
        if tag in out["blocks"]:
            continue
        c = l451.block(page)
        sc, w, L, pp = scan(c)
        out["blocks"][tag] = dict(len=int(len(c)), z=round(sc, 2), width=w, lag=L, perm=list(pp))
        print("page %-3s len=%3d best z %.2f at width %s lag %s order %s" % (page, len(c), sc, w, L, pp), flush=True)
        with open(PATH, "w") as fh:
            json.dump(out, fh, indent=2, sort_keys=True)
            fh.write("\n")
    return 0


if __name__ == "__main__":
    sys.exit(main())
