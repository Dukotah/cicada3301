#!/usr/bin/env python3
"""Lane 115 -- V-SILENT at book length: the third construction with a measured instrument.

The census admits four constructions.  Keyskip has had two instruments since lane 95/99 and V-DELETE got
its exact DP in lanes 111-113, which between them produced the first construction-complete verdict on a
candidate (lane 114).  V-SILENT has had a decoder since lane 41-44 -- `c11_submission.decode` scores it at
plant rate 1.00 against the project's own checker -- but no book-length measurement of its *separation*,
and nothing has ever read a candidate key against the corpus under it.

The construction (c11): `C = (P + K) mod 36` over a 30-symbol plaintext (runes 0..28 and a word space at
29), and only values below 29 are printed.  So a position is invisible exactly when `(p + k) mod 36 >= 30`,
which is a property of the key symbol's residue and the plaintext letter, not a fitted rate -- the one
mechanism of the four with no free parameter at all.

This lane measures the instrument at 12 956 printed runes: a held-out plant, the matched wrong-key null,
and then the same 114 py27 seeds that lanes 96/100 and then 114 read under keyskip and V-DELETE.

Usage:
  py -3 lane_vsilent_book.py model           # build the 30-symbol model, print diagnostics
  py -3 lane_vsilent_book.py plant [n]       # plant + wrong-key null at length n
  py -3 lane_vsilent_book.py flags [file]    # the 114 seeds under V-SILENT
"""
from __future__ import annotations

import json
import math
import os
import re
import sys
import time

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

WORD = 29
MAXGAP = 7

_M = {}


def _words(off_chars=0, quota=None):
    """Spaced 30-symbol English from the same text the other lanes' English comes from."""
    import lane_continuous2 as lc
    import skipdecode as sk
    txt = open(os.path.join(lc.LP, "data", "kjv.txt"), encoding="utf-8", errors="ignore").read()
    txt = txt[off_chars:]
    out = []
    for m in re.finditer(r"[A-Za-z]+", txt):
        w = sk.eng_to_idx(m.group())
        if w:
            out.extend(w)
            out.append(WORD)
        if quota and len(out) >= quota:
            break
    return out


def model(train_chars=0, quota=1200000, alpha=0.5):
    """30x30 bigram powers and the per-residue invisibility penalty log q(K)."""
    if "T" in _M:
        return _M["T"], _M["qk"]
    train = _words(train_chars, quota)
    nal = WORD + 1
    C = np.zeros((nal, nal))
    for t in range(len(train) - 1):
        C[train[t], train[t + 1]] += 1.0
    T = C + alpha
    T /= T.sum(axis=1, keepdims=True)
    logT = [None]
    P = T.copy()
    for k in range(1, MAXGAP + 2):
        if k > 1:
            P = P @ T
        logT.append(np.log(np.maximum(P, 1e-300)))
    u = np.zeros(nal)
    for x in train:
        u[x] += 1.0
    u /= u.sum()
    qk = np.array([max(sum(u[p] for p in range(nal) if (p + K) % 36 >= 30), 1e-9) for K in range(36)])
    _M["T"], _M["qk"], _M["keys"] = logT, np.log(qk), (train, u)
    return logT, np.log(qk)


def score(C, K, logT, logqk):
    """The c11 V-SILENT DP, reused rather than re-derived: returns score per printed rune."""
    from c11_submission import _dp
    out, sc, path = _dp(list(C), list(K), logT, WORD + 1, word=WORD, qK=logqk)
    if sc is None:
        return None, None
    return float(sc) / max(1, len(C)), path


def _keys36(seeds, m):
    import cupy as cp
    from lane_gpu_drift_kernel import py27_keys_device
    Kg = py27_keys_device(np.asarray(seeds, dtype=np.uint32), m, modv=36)
    return [int(x) for x in Kg.get()[0]]


def plant(n=12956, seed_count=1200):
    """Held-out spaced plaintext, V-SILENT cipher, then the same instrument on wrong keys."""
    logT, logqk = model()
    train, u = _M["keys"]
    held = _words(off_chars=len(train) * 3, quota=3 * n)
    P = held[:n]
    m = int(1.6 * n) + 64
    C, K = [], _keys36([200001], m)
    j, printed = 0, []
    for i, p in enumerate(P):
        c = (p + K[j]) % 36
        j += 1
        if c < WORD:
            C.append(c)
            printed.append(p)
    print("plant: n=%d printed=%d (%.1f%%), key width %d" % (n, len(C), 100.0 * len(C) / n, m))
    t0 = time.time()
    sc, _ = score(C, K, logT, logqk)
    print("true key: %.4f  (%.0f s)" % (sc, time.time() - t0))
    scs = []
    for sd in range(101, 106):
        Kb = _keys36([sd], m)
        s2, _ = score(C, Kb, logT, logqk)
        scs.append(s2)
        print("  wrong key %d: %.4f" % (sd, s2))
    print("null mean %.4f sd %.4f; separation %+.2f nat = %.0f sigma"
          % (float(np.mean(scs)), float(np.std(scs)), sc - float(np.mean(scs)),
             (sc - float(np.mean(scs))) / max(float(np.std(scs)), 1e-9)))
    return 0


def nullcy(cnt=10):
    import lane_continuous2 as lc
    logT, logqk = model()
    C = [r for pg in lc.pages_unsolved() for r in pg]
    m = int(1.6 * len(C)) + 64
    rs = np.random.default_rng(31)
    seeds = rs.integers(0, 2 ** 32, size=cnt, dtype=np.uint64).astype(np.uint32)
    print("corpus %d runes, key width %d, %d wrong keys" % (len(C), m, cnt))
    scs, t0 = [], time.time()
    for k, sd in enumerate(seeds):
        sc, _ = score(C, _keys36([int(sd)], m), logT, logqk)
        scs.append(sc)
        print("  %2d/%d seed %-11d %.4f   mean %.4f sd %.4f  (%.0f s)"
              % (k + 1, cnt, int(sd), sc, float(np.mean(scs)), float(np.std(scs)), time.time() - t0))
        sys.stdout.flush()
    json.dump({"count": cnt, "scores": scs, "mean": float(np.mean(scs)), "sd": float(np.std(scs)),
               "seeds": [int(x) for x in seeds]},
              open("vsilent_corpus_null.json", "w", encoding="utf-8"), indent=1)
    print("saved vsilent_corpus_null.json")
    return 0


def flags(path="gpu_block_py27.json"):
    import lane_continuous2 as lc
    logT, logqk = model()
    C = [r for pg in lc.pages_unsolved() for r in pg]
    seeds = sorted({f["seed"] for f in json.load(open(path, encoding="utf-8"))["flags"]})
    m = int(1.6 * len(C)) + 64
    print("corpus %d runes; %d distinct flagged seeds; key width %d" % (len(C), len(seeds), m))
    res, t0 = [], time.time()
    for k, sd in enumerate(seeds):
        sc, _ = score(C, _keys36([int(sd)], m), logT, logqk)
        if sc is not None:
            res.append({"seed": int(sd), "score": float(sc)})
        if k % 5 == 0 or k == len(seeds) - 1:
            print("  %3d/%d  best %.4f  mean %.4f  (%.0f s)"
                  % (k + 1, len(seeds), max(r["score"] for r in res),
                     float(np.mean([r["score"] for r in res])), time.time() - t0))
            sys.stdout.flush()
    json.dump(res, open("vsilent_py27_flags.json", "w", encoding="utf-8"), indent=1)
    print("saved vsilent_py27_flags.json")
    return 0


def main():
    mode = sys.argv[1] if len(sys.argv) > 1 else "model"
    if mode == "model":
        logT, logqk = model()
        print("model: logT[1] %s, qk range %.3f..%.3f (mean %.3f)"
              % (logT[1].shape, math.exp(logqk.min()), math.exp(logqk.max()),
                 float(np.mean(np.exp(logqk)))))
        return 0
    if mode == "plant":
        return plant(int(sys.argv[2]) if len(sys.argv) > 2 else 12956)
    if mode == "nullcy":
        return nullcy(int(sys.argv[2]) if len(sys.argv) > 2 else 10)
    if mode == "flags":
        return flags(sys.argv[2] if len(sys.argv) > 2 else "gpu_block_py27.json")
    print(__doc__)
    return 2


if __name__ == "__main__":
    sys.exit(main())
