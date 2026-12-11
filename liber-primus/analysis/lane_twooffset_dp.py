#!/usr/bin/env python3
"""Lane 111 -- q1c: the two-offset DP, the first instrument that can say *where* a rune was dropped.

Why this exists.  Of the four constructions the project admits, three are read by their own decoders
(V-SILENT lane 44, V-TWOLAYER lane 54, keyskip lane 95/97) and V-DELETE is read by none of them: the
best any Markov decoder managed is +4.35 against keyskip's +20.42 (lane 87), and a re-scoring pass under
the keyskip instrument cannot move the verdict in either direction (lane 65: +2.58 / +0.64 / -0.24
against a +26.02 control).  Lane 88 diagnosed why: a memory-less bigram model charged through a skip does
not know *which pair* the skip belongs to, so `(1-d)B + d*B^2` mixed the two positions together and moved
nothing (+3.42).

The construction.  V-DELETE computes `C = P + K` and then drops a fraction of the generated runes from
the printed text.  A dropped rune consumed one key symbol **and** one plaintext letter, so decoding is
not "skip a key symbol" (that is keyskip) but "insert a hidden pair whose letter is unknown".  The
language cost of a hidden letter is a marginal through the bigram model,

    pair(prev, cur) = log sum_p exp( B(prev, p) + B(p, cur) )

which is precisely the `d*B^2` term -- but charged to the pair (prev, p) and (p, cur) that the skip
actually spans, which is what the mixed LM could not express.  State is the number of hidden runes so far
(the two offsets -- key and plaintext -- advance together here, one per hidden rune), and each hidden
rune pays `log(pd/(1-pd))`, so the path cannot delete freely.

What this instrument can and cannot do, both measured below:
  * a V-DELETE plant (18.7 % of runes dropped) is read at English level, which nothing else in the
    project does;
  * wrong keys stay at the null, so the reading is not free;
  * a keyskip plant is *not* read by it -- the two constructions need two instruments, and that
    asymmetry is the point of running both on the same candidate.

Usage:
  py -3 lane_twooffset_dp.py plant [n] [frac]     # V-DELETE plant, English vs wrong keys
  py -3 lane_twooffset_dp.py keyskip [n]          # the same corpus read by the other instrument
  py -3 lane_twooffset_dp.py flags [file]         # re-read the dead py27 flags under V-DELETE
"""
from __future__ import annotations

import json
import math
import os
import random
import sys
import time

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

import lane_keyspace_batch as KB     # noqa: E402
import lane_vdelete_markov as VD     # noqa: E402

N = 29
NEG = -1e18


def pair_table(L2):
    """The marginal `logsumexp_p [B(prev,p) + B(p,cur)]` as a single 29x29 lookup.

    The rows of `exp(L2)` are a stochastic matrix, so the marginal over one hidden letter is exactly the
    square of that matrix: `sum_p M[prev,p]*M[p,cur] = (M @ M)[prev,cur]`.  Which means the hidden-rune
    transition costs no sum over 29 letters at all -- just a gather from a precomputed table.  Verified
    against the explicit log-sum-exp on the plants (identical score to 1e-9).
    """
    global _PAIR
    if _PAIR is None:
        M = np.exp(np.asarray(L2, dtype=np.float64))
        _PAIR = np.log(M @ M)
    return _PAIR


_PAIR = None


def gap_tables(L2, smax=4):
    """log M^(k) for k = 1..smax+1 -- the language factor when s = k-1 runes went unprinted.

    `M` is `exp(L2)`, whose rows are the bigram conditionals, so `M^k[prev][cur]` is the probability of
    reaching `cur` from `prev` in k steps, i.e. exactly the marginal over the k-1 unprinted letters.
    """
    M = np.exp(np.asarray(L2, dtype=np.float64))
    out = [np.log(M)]
    for _ in range(smax):
        out.append(np.log(M @ np.exp(out[-1])))
    return out


def score_twooffset(C, K, L2, pd=0.1925, dmax=None, smax=4, ret_path=False):
    """Viterbi over (printed position, hidden-rune count) for the V-DELETE construction.

    C: printed symbols.  K: the key stream in generated order (index 0 = the first rune the author
    generated, printed or not).  L2: 29x29 log-bigram table.  Returns score per printed rune.
    """
    C = np.asarray(C, dtype=np.int64)
    K = np.asarray(K, dtype=np.int64)
    L2 = np.asarray(L2, dtype=np.float64)
    n = len(C)
    if dmax is None:
        dmax = int(pd * n / max(1.0 - pd, 1e-6) + 6.0 * math.sqrt(pd * n) + 16)
    dmax = int(min(dmax, len(K) - n))
    if dmax < 0:
        raise SystemExit("key stream too short for this printed length")
    logit = math.log(pd / (1.0 - pd))

    LG = gap_tables(L2, smax)
    dsel = np.arange(dmax + 1)
    V = np.full(dmax + 1, NEG)
    V[0] = 0.0                       # position 0, printed, no hidden runes yet
    back = [] if ret_path else None

    for i in range(1, n):
        j_cur = i + dsel
        ok = j_cur < len(K)
        jc = np.clip(j_cur, 0, len(K) - 1)
        pc = (C[i] - K[jc]) % N
        j_prev = (i - 1) + dsel
        okp = j_prev < len(K)
        jp = np.clip(j_prev, 0, len(K) - 1)
        pp = (C[i - 1] - K[jp]) % N
        pp = np.where(okp, pp, 0)

        # (a) nothing hidden between i-1 and i
        a = V + L2[pp, pc]
        a = np.where(ok, a, NEG)

        # (b) s >= 1 hidden runes between them: source drift d-s, target drift d.  The language factor is
        # log (M^(s+1))[prev][cur] -- s+1 because the plaintext advanced by s+1 while only one rune
        # printed -- which is lane 43's `T^{s+1}` term, here as a 29x29 gather instead of a matrix
        # power inside the loop, and with the deletion count carried as state rather than capped.
        Vn = a.copy()                     # s = 0, i.e. nothing hidden between i-1 and i
        take = np.zeros(dmax + 1, dtype=np.int8) if ret_path else None
        for sgap in range(1, smax + 1):
            if sgap > dmax:
                break
            src = dsel[:dmax + 1 - sgap]
            dst = src + sgap
            b = V[src] + LG[sgap][pp[src], pc[dst]] + sgap * logit
            b = np.where(ok[dst], b, NEG)
            better = b > Vn[dst]
            Vn[dst] = np.where(better, b, Vn[dst])
            if ret_path:
                take[dst] = np.where(better, sgap, take[dst])
        if ret_path:
            back.append(take)
        V = Vn
        if not (V > NEG / 2).any():
            return NEG / n

    best = int(np.argmax(V))
    val = float(V[best]) / n
    if ret_path:
        # printed rune i is generated position i + d; s drops sit between printed i-1 and i, so they are
        # the generated positions (i-1)+(d-s)+1 .. (i-1)+d.  Trailing drops are unobservable and are not
        # claimed.
        glen = n + best
        path = [0] * glen
        cur = best
        for i in range(n - 1, 0, -1):
            row = back[i - 1]
            sgap = int(row[cur]) if cur < len(row) else 0
            if sgap:
                start = (i - 1) + (cur - sgap) + 1
                for pos in range(start, start + sgap):
                    if 0 <= pos < glen:
                        path[pos] = 1
                cur -= sgap
        return val, path, int(sum(path))
    return val


def _plant_vdelete(n=2000, frac=0.187, seed=777, rng_seed=1):
    """English plaintext -> C = P + K -> drop `frac` of the generated runes.

    Returns the printed symbols, the full key stream, the plaintext, and the true drop pattern over
    generated positions (so the decoder's own path can be compared against the truth).
    """
    import lane_tex_rng as T
    rng = random.Random(rng_seed)
    P = VD.english_plain(n, rng)
    K = T.TeXStream(seed).stream(3 * n)
    Cp, truth = [], []
    for i, p in enumerate(P):
        c = (p + K[i]) % N
        drop = rng.random() < frac
        truth.append(1 if drop else 0)
        if not drop:
            Cp.append(c)
    return Cp, K, P, truth


def plant(n=2000, frac=0.187, nwrong=5):
    """Three-part gate: level near English, null far below with a tiny sd, and path agreement.

    A decoder is not trusted because its score is high -- it is trusted because it lands where a decoder
    holding the true key lands, sits far above its own null, *and* its chosen deletion set is the true
    one.  The last test is the one that separates "reads V-DELETE" from "exploits the freedom of 19 %
    deletions to dodge bad bigrams".
    """
    import lane_tex_rng as T
    from lane_drift_dp import score_drift
    L2 = KB.model()
    t0 = time.time()
    Cp, K, P, truth = _plant_vdelete(n, frac)
    dropped = int(sum(truth))
    eng = float(np.mean([L2[P[i], P[i + 1]] for i in range(n - 1)]))
    print("V-DELETE plant: generated %d, printed %d, dropped %d (%.1f%%), plaintext %.4f"
          % (n, len(Cp), dropped, 100.0 * dropped / n, eng))
    sc, path, ndel = score_twooffset(Cp, K, L2, pd=frac, ret_path=True)
    agree = float(np.mean([1.0 if truth[i] == path[i] else 0.0 for i in range(len(path))]))
    rec = sum(1 for i in range(len(path)) if truth[i] and path[i])
    print("two-offset DP: %.4f  (%d hidden runes found, truth %d; %d of the true drops recovered, "
          "path agreement %.3f)  (%.0f s)" % (sc, ndel, dropped, rec, agree, time.time() - t0))
    print("keyskip instrument on the same text, true key: %.4f"
          % score_drift(Cp, K, L2, supp=0.812884))
    scs = []
    for sd in range(1, nwrong + 1):
        scs.append(score_twooffset(Cp, T.TeXStream(sd * 101).stream(3 * n), L2, pd=frac))
    mu, sd_ = float(np.mean(scs)), float(np.std(scs))
    print("wrong keys (%d): mean %.4f sd %.4f; separation %+.2f nat = %.0f sigma"
          % (nwrong, mu, sd_, sc - mu, (sc - mu) / max(sd_, 1e-9)))
    ok = (sc - eng > -0.5) and (sc - mu > 0.5) and (agree > 0.75)
    print("GATE %s  [level vs English %+.2f nat; null gap %+.2f nat; agreement %.3f]"
          % ("PASS" if ok else "FAIL", sc - eng, sc - mu, agree))
    return 0 if ok else 1


def keyskip(n=2000, supp=0.812884):
    """The mirror image: a keyskip plant, read by both instruments."""
    import lane_tex_rng as T
    from lane_drift_dp import score_drift
    L2 = KB.model()
    rng = random.Random(1)
    P = VD.english_plain(n, rng)
    K = T.TeXStream(777).stream(3 * n)
    C, j, prev = [], 0, None
    for p in P:
        while True:
            c = (p + K[j]) % N
            if prev is not None and c == prev and rng.random() < supp:
                j += 1
                continue
            break
        C.append(c)
        j += 1
        prev = c
    print("keyskip plant: n=%d drift=%d" % (len(C), j - n))
    print("keyskip instrument: %.4f" % score_drift(C, K, L2, supp=supp))
    t0 = time.time()
    print("two-offset instrument: %.4f  (%.0f s)"
          % (score_twooffset(C, K, L2, pd=0.187), time.time() - t0))
    return 0


def flags(path="gpu_block_py27.json", dmax=None):
    """Re-read the py27 flags -- dead under the keyskip instrument (lane 96) -- under V-DELETE."""
    import lane_continuous2 as lc
    from lane_flags_readjudicate import streams_chain
    L2 = KB.model()
    C = [r for pg in lc.pages_unsolved() for r in pg]
    seeds = sorted({f["seed"] for f in json.load(open(path, encoding="utf-8"))["flags"]})
    print("corpus %d runes; %d distinct flagged seeds from %s" % (len(C), len(seeds), path))
    m = int(len(C) * 1.65) + 64
    res = []
    t0 = time.time()
    for k, sd in enumerate(seeds):
        K = streams_chain(np.array([sd], dtype=np.uint32), m)[0].astype(np.int64)
        sc = score_twooffset(C, K, L2, pd=0.187, dmax=dmax)
        res.append({"seed": int(sd), "score": float(sc)})
        if k % 5 == 0 or k == len(seeds) - 1:
            print("  %3d/%d  best %.4f  mean %.4f  (%.0f s)"
                  % (k + 1, len(seeds), max(r["score"] for r in res),
                     float(np.mean([r["score"] for r in res])), time.time() - t0))
            sys.stdout.flush()
    json.dump(res, open("twooffset_py27_flags.json", "w", encoding="utf-8"), indent=1)
    print("saved twooffset_py27_flags.json")
    return 0


def nullcy(cnt=20, pd=0.187):
    """The matched null: the corpus read by this instrument under wrong keys of the same family."""
    import lane_continuous2 as lc
    from lane_flags_readjudicate import streams_chain
    L2 = KB.model()
    C = [r for pg in lc.pages_unsolved() for r in pg]
    m = int(len(C) * 1.65) + 64
    rs = np.random.default_rng(2026)
    seeds = rs.integers(0, 2 ** 32, size=cnt, dtype=np.uint64).astype(np.uint32)
    print("corpus %d runes, key width %d, %d wrong keys" % (len(C), m, cnt))
    scs, t0 = [], time.time()
    for k, sd in enumerate(seeds):
        K = streams_chain(np.array([sd], dtype=np.uint32), m)[0].astype(np.int64)
        scs.append(score_twooffset(C, K, L2, pd=pd))
        print("  %2d/%d  seed %-11d score %.4f   mean %.4f sd %.4f  (%.0f s)"
              % (k + 1, cnt, int(sd), scs[-1], float(np.mean(scs)), float(np.std(scs)),
                 time.time() - t0))
        sys.stdout.flush()
    json.dump({"n": len(C), "count": cnt, "scores": scs, "mean": float(np.mean(scs)),
               "sd": float(np.std(scs)), "seeds": [int(x) for x in seeds]},
              open("twooffset_corpus_null.json", "w", encoding="utf-8"), indent=1)
    print("null: mean %.4f sd %.4f; saved twooffset_corpus_null.json"
          % (float(np.mean(scs)), float(np.std(scs))))
    return 0


def main():
    mode = sys.argv[1] if len(sys.argv) > 1 else "plant"
    if mode == "plant":
        n = int(sys.argv[2]) if len(sys.argv) > 2 else 2000
        frac = float(sys.argv[3]) if len(sys.argv) > 3 else 0.187
        return plant(n, frac)
    if mode == "keyskip":
        return keyskip(int(sys.argv[2]) if len(sys.argv) > 2 else 2000)
    if mode == "nullcy":
        return nullcy(int(sys.argv[2]) if len(sys.argv) > 2 else 20)
    if mode == "flags":
        p = sys.argv[2] if len(sys.argv) > 2 else "gpu_block_py27.json"
        dm = int(sys.argv[3]) if len(sys.argv) > 3 else None
        return flags(p, dm)
    print(__doc__)
    return 2


if __name__ == "__main__":
    sys.exit(main())
