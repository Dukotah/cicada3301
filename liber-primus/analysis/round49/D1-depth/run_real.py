"""R49-D1 real run (PREREG.md): section pairs, page pairs, whole-stream self-depth.

    python run_real.py sections|pages|self
"""
import json
import os
import sys
import time

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
import r49lib as L          # noqa: E402
import pairhmm as H         # noqa: E402

N = 29
REGS = ["EN_MODERN", "LATIN", "EN_NOVOWEL", "GREEK"]
MODELS = {"keyskip": 0.034, "rewrite": 0.002}
NULL_DRAWS = 200


def rand_stream(rng, n):
    c = rng.integers(0, N, n)
    for i in range(1, n):
        while c[i] == c[i - 1]:
            c[i] = rng.integers(0, N)
    return c


def tables():
    C = L.corpora()
    return {r: H.score_matrix(H.diff_table(L.unigram(C[r][0]))) for r in REGS}


def score_all(A, B, T, exclude_band=0):
    out = {}
    lstart = -np.log(len(A) * len(B))
    for r, S in T.items():
        for m, g in MODELS.items():
            out[f"{r}|{m}"] = float(H.local_forward(A, B, S, np.log(g), np.log(1 - 2 * g), lstart))
    return out


def null_for(la, lb, T, rng, cache):
    key = (la, lb)
    if key not in cache:
        draws = [score_all(rand_stream(rng, la), rand_stream(rng, lb), T) for _ in range(NULL_DRAWS)]
        cache[key] = {k: np.array([d[k] for d in draws]) for k in draws[0]}
    return cache[key]


def run_pairs(segs, name, length_bin=None):
    T = tables()
    rng = np.random.default_rng(49001)
    cache = {}
    rows = []
    t0 = time.time()
    for i in range(len(segs)):
        for j in range(i + 1, len(segs)):
            A, B = segs[i], segs[j]
            la, lb = len(A), len(B)
            if length_bin:                         # pages: share nulls across binned lengths
                la, lb = sorted((length_bin(la), length_bin(lb)))
            s = score_all(A, B, T)
            nl = null_for(la, lb, T, rng, cache)
            row = dict(i=i, j=j, len=[len(A), len(B)], scores=s,
                       null_mean={k: float(v.mean()) for k, v in nl.items()},
                       null_sd={k: float(v.std()) for k, v in nl.items()},
                       p={k: float(((nl[k] >= s[k]).sum() + 1) / (len(nl[k]) + 1)) for k in s})
            row["min_p"] = min(row["p"].values())
            row["max_z"] = max((s[k] - row["null_mean"][k]) / (row["null_sd"][k] + 1e-12) for k in s)
            rows.append(row)
        print(name, i, round(time.time() - t0), flush=True)
        json.dump(rows, open(os.path.join(HERE, f"rows_{name}.json"), "w"))
    return rows


def main():
    S = L.lp2_structure()
    ct = S["ct"]
    what = sys.argv[1]
    if what == "sections":
        b = S["sect_starts"] + [len(ct)]
        segs = [ct[b[k]:b[k + 1]] for k in range(len(b) - 1)]
        run_pairs(segs, "sections")
    elif what == "pages":
        b = S["page_starts"] + [len(ct)]
        segs = [ct[b[k]:b[k + 1]] for k in range(len(b) - 1)]
        run_pairs(segs, "pages", length_bin=lambda n: int(round(n / 40.0) * 40) or 40)
    elif what == "self":
        T = tables()
        rng = np.random.default_rng(49002)
        res = {"real": {}, "null": []}
        # self-depth: score the stream against its own reversal? No: against itself with the main diagonal
        # band excluded is equivalent to scoring first half vs second half plus within-half lags. We score the
        # two halves against each other and each half's first/second quarter (any lag >= quarter length is covered
        # by some pair), which keeps cost bounded and avoids the trivial diagonal.
        h = len(ct) // 2
        q = h // 2
        parts = {"H1xH2": (ct[:h], ct[h:]), "Q1xQ2": (ct[:q], ct[q:h]), "Q3xQ4": (ct[h:h + q], ct[h + q:])}
        for nm, (A, B) in parts.items():
            res["real"][nm] = score_all(A, B, T)
            nd = [score_all(rand_stream(rng, len(A)), rand_stream(rng, len(B)), T) for _ in range(40)]
            res["null"].append({nm: nd})
            print(nm, json.dumps(res["real"][nm]), flush=True)
            json.dump(res, open(os.path.join(HERE, "rows_self.json"), "w"))


if __name__ == "__main__":
    main()
