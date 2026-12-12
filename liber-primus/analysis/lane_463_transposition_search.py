"""Lane 463: a transposition search, not a transposition test - and the statistic that actually works.

K-INST-78 could only look inside the additive layer: it asked whether a *decode* has English
frequencies.  A transposition outside the additive layer leaves a uniform histogram, so nothing in a
decode carries the signature.

The first attempt at a search failed, and the failure is instructive.  If a block is a columnar
transposition of width w of a text enciphered with a period-w key, then every column of the
transposition is one key class, and the class index of coincidence is near English whatever the column
order is: the statistic is symmetric in the segments and cannot tell the orders apart.  Measured, it
gave a spread of zero across all 720 orders - and a raw maximum that preferred width six on a plant of
width four, because the smallest classes give the noisiest coincidences.

What discriminates is order.  Un-transpose with a candidate order, solve the per-class shift by
unigram, decode, and score the *resulting text* with the rune quadgram table: the true order yields
English, every other order yields noise.  That is 720 orders times a 240-rune quadgram pass per width,
which is nothing, and its null is the spread of the same statistic over the 720 orders of the same
block.
"""
import itertools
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
PATH = os.path.join(HERE, "lane_463_transposition_search.json")
WIDTHS = (3, 4, 5, 6)


def index_matrix(n, w):
    """For every permutation of w columns, the index into C of each position of V.

    C is the concatenation of the columns of V taken in the order the permutation gives, each column
    being the positions of V congruent to its own index, so the offset of a column inside C depends on
    where the permutation puts it - and so does its length, when n is not a multiple of w.
    """
    lens = [(n - c + w - 1) // w for c in range(w)]
    perms = np.asarray(list(itertools.permutations(range(w))), dtype=np.int64)
    idx = np.empty((len(perms), n), dtype=np.int64)
    pos = np.arange(n)
    for k, perm in enumerate(perms):
        offs = np.concatenate([[0], np.cumsum([lens[c] for c in perm])])
        row = np.empty(n, dtype=np.int64)
        for c_i, col in enumerate(perm):
            sel = pos % w == col
            row[sel] = offs[c_i] + (pos[sel] // w)
        idx[k] = row
    return idx, perms


def decode_and_score(V, w):
    """Un-transposed candidates V (k, n): per-class unigram key, then the quadgram score of the decode."""
    k, n = V.shape
    keys = np.empty((k, w), dtype=np.int64)
    for c in range(w):
        sel = np.arange(n) % w == c
        hist = np.zeros((k, N))
        rows = np.repeat(np.arange(k), int(sel.sum()))
        np.add.at(hist, (rows, V[:, sel].reshape(-1)), 1.0)
        keys[:, c] = np.argmax(hist @ l456._SHIFT.T, axis=1)
    p = (V - keys[:, np.arange(n) % w]) % N
    idx = p[:, :-3] * N ** 3 + p[:, 1:-2] * N ** 2 + p[:, 2:-1] * N + p[:, 3:]
    sc = l456.QLOG[idx].mean(axis=1)
    return (sc - l456.QM) / l456.QS, keys


def scan(c, detail=False):
    """Best width and column order: the one whose decode reads most like English."""
    best = (-1e18, None, None, None, None)
    rows = []
    for w in WIDTHS:
        if w > len(c):
            continue
        idx, perms = index_matrix(len(c), w)
        V = c[idx]
        z, keys = decode_and_score(V, w)
        j = int(np.argmax(z))
        mu, sd = float(z.mean()), float(z.std())
        rows.append(dict(width=w, z=round(float(z[j]), 2), mean=round(mu, 2), sd=round(sd, 2),
                         excess=round((float(z[j]) - mu) / (sd + 1e-9), 2),
                         perm=[int(x) for x in perms[j]]))
        if z[j] > best[0]:
            best = (float(z[j]), w, tuple(int(x) for x in perms[j]), mu, sd)
    if detail:
        return best, rows
    return best


def cleartext_run(n=240):
    """The book's own English as a rune sequence, long enough to fill a block."""
    pages = l451.l384.m277.parse_master()
    out = []
    for page in sorted(l451.l384.CLEARTEXT):
        out.extend([l456.IDX[c] for c in pages[page - 1] if c in l456.IDX])
    return out[:n]


def main():
    out = json.load(open(PATH)) if os.path.exists(PATH) else {}
    out.setdefault("blocks", {})
    out.setdefault("null", {})
    pages = l451.unsolved()

    if "plant" not in out:
        out["plant"] = {}
        for w, perm in ((4, (2, 0, 3, 1)), (6, (5, 2, 0, 4, 1, 3))):
            rng = np.random.default_rng(4630 + w)
            pt = l452.markov(240, 51 + w)
            key = rng.integers(0, N, size=w)
            V = (pt + key[np.arange(len(pt)) % w]) % N
            n = len(V)
            lens = [(n - c + w - 1) // w for c in range(w)]
            offs = np.concatenate([[0], np.cumsum([lens[c] for c in perm])])
            C = np.empty(n, dtype=np.int64)
            pos = np.arange(n)
            for ci, col in enumerate(perm):
                sel = pos % w == col
                C[offs[ci] + (pos[sel] // w)] = V[sel]
            best, rows = scan(C, detail=True)
            out["plant"][str(w)] = dict(true_perm=list(perm), best=best, rows=rows,
                                        truth_found=bool(best[1] == w and list(best[2]) == list(perm)),
                                        cleartext_z=round(l456.quad_score(pt), 2))
            print("plant width %d, order %s: best z %.2f at width %s order %s (cleartext z %.2f) truth found: %s"
                  % (w, perm, best[0], best[1], best[2], l456.quad_score(pt), out["plant"][str(w)]["truth_found"]),
                  flush=True)
            with open(PATH, "w") as fh:
                json.dump(out, fh, indent=2, sort_keys=True)
                fh.write("\n")

    for page in pages:
        tag = str(page)
        if tag in out["blocks"]:
            continue
        c = l451.block(page)
        z, w, perm, mu, sd = scan(c)
        out["blocks"][tag] = dict(len=int(len(c)), z=round(z, 2), width=w, perm=list(perm),
                                  perm_mean=round(mu, 2), perm_sd=round(sd, 2),
                                  excess=round((z - mu) / (sd + 1e-9), 2))
        print("page %-3s len=%3d best z %.2f at width %s order %s (orders mean %.2f sd %.2f)"
              % (page, len(c), z, w, perm, mu, sd), flush=True)
        with open(PATH, "w") as fh:
            json.dump(out, fh, indent=2, sort_keys=True)
            fh.write("\n")
    return 0


if __name__ == "__main__":
    sys.exit(main())
