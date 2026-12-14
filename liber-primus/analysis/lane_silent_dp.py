"""Lane 40 — V-SILENT with a language model: the one construction nobody decodes with one.

Lane 39 showed V-SILENT is the parsimonious fit to LP2's doublet rate (`P(silent) = 7/36` gives
0.00688 against the observed 0.00664, with no fitted parameter, where the coin model spends `s` and
`V-DELETE` spends `delta`). The ledger can therefore not exclude it by parsimony, and the one thing
missing is a decoder that reads it with a *language model* rather than with a rule set — lane 26
decodes V-SILENT only with zero-freedom pointer rules.

Construction (upstream's c11), mod 36:

    c = (p + K[j]) mod 36,  K uniform on 0..35,  strict filter over all 36 symbols
    print c iff c < 29

So the printed stream is a *subsequence* of a mod-36 additive stream with about 7/36 of the
positions dropped, and the decoder does not see which. Two consequences for the search:

  * the key pointer drifts monotonically and fast: `sk = j - i` grows at roughly 0.23 per printed
    rune, so the state has to be an absolute drift, not a bounded offset;
  * the plaintext is only constrained where two printed runes are adjacent in the 36-stream. Across a
    gap the English difference is unavailable, which is exactly where the objective must not lie.

Objective, same idea as lane 35 but honest about gaps: sum over positions of
`log P_english((p_i - p_{i-1}) mod 29)` where no invisible position intervenes, a flat gap penalty
where some do, and a hard mask where the recovered plaintext exceeds 29 (the alphabet ends at the
word space).

Usage: py -3 lane_silent_dp.py plants | corpus
"""
import math
import os
import random
import statistics
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import lane_continuous2 as lc          # noqa: E402
import lane_diffchain as DC           # noqa: E402
import lane_twolayer as L33            # noqa: E402

N = 29
M = 36
WORD = 29
MAXGAP = 6                  # invisible positions allowed per printed rune
BIG = -1e9


def logp_diff(train):
    alpha = 0.5
    hist = [0] * N
    for i in range(1, len(train)):
        hist[(train[i] - train[i - 1]) % N] += 1
    tot = sum(hist)
    return [math.log((c + alpha) / (tot + alpha * N)) for c in hist]


def plaintext(n, rng):
    base = L33.english(n * 3, off=rng.randrange(0, 30000))
    out, i = [], 0
    while len(out) < n and i < len(base):
        wl = 4 + (i * 7) % 4
        out.extend(base[i:i + wl])
        out.append(WORD)
        i += wl
    return out[:n]


def encipher(P, K):
    """V-SILENT.  Returns (printed, jpath, printed_plaintext)."""
    printed, jpath, ptrue, j, cp = [], [], [], 0, None
    for p in P:
        while (p + K[j]) % M == cp:
            j += 1
        cp = (p + K[j]) % M
        if cp < N:
            printed.append(cp)
            jpath.append(j)
            ptrue.append(p)
        j += 1
    return printed, jpath, ptrue


def decode(C, K, logp, gap_pen, maxgap=MAXGAP):
    """DP over the absolute key drift.  Returns (plaintext, score, drift path)."""
    n = len(C)
    smax = min(len(K) - n - maxgap - 1, int(0.45 * n) + 40)
    if smax < 8:
        return None, None, None
    Ca = np.array(C, dtype=np.int64)
    Kln = len(K)
    # p[sk] = (C[i] - K[i + sk]) mod 36, masked where the plaintext exceeds the alphabet
    def pvec(i):
        """p[sk] = (C[i] - K[i + sk]) mod 36, valid only where the pointer is inside the key and
        the recovered plaintext is inside the alphabet (0..29, the word space included).

        The first version of this helper indexed the key as K[:smax+1] whenever every pointer
        stayed inside the key - i.e. it used the first states of the key for every position, which
        is why decode() returned None on every plant while a hand-written trace of the same DP
        worked.  The pointer offset is the whole point of the state, so it has to be inside.
        """
        idx = i + np.arange(smax + 1)
        kk = np.array([K[t] if t < Kln else 0 for t in idx], dtype=np.int64)
        valid = idx < Kln
        p = (Ca[i] - kk) % M
        ok = valid & (p <= WORD)
        return p, ok.astype(float)

    p_all, ok_all = [], []
    for i in range(n):
        p, ok = pvec(i)
        p_all.append(p)
        ok_all.append(ok)

    lp = np.array(logp)
    prev = np.zeros(smax + 1)          # free start
    prev = np.where(ok_all[0] > 0, 0.0, BIG)
    back = np.zeros((n, smax + 1), dtype=np.int8)
    for i in range(1, n):
        p = p_all[i]
        ok = ok_all[i]
        best = np.full(smax + 1, BIG)
        arg = np.zeros(smax + 1, dtype=np.int8)
        for s in range(maxgap + 1):
            # With sk = j - i and one printed rune always consuming exactly one key symbol, the
            # drift grows by the number of EXTRA consumptions only: sk_cur = sk_prev + s, so the
            # predecessor of `sk` sits at `sk - s`.  The first version used `s + 1`, which made sk
            # grow by one per printed rune, hit the state ceiling halfway through and emptied the
            # table (alive states 127, 121, ... , 0).  Same bookkeeping error as lane 35's first
            # attempt, in the opposite direction.
            shift = s
            if shift > smax:
                break
            if shift == 0:
                src = prev.copy()
            else:
                src = np.full(smax + 1, BIG)
                src[shift:] = prev[:smax + 1 - shift]
            src = np.full(smax + 1, BIG)
            src[shift:] = prev[:smax + 1 - shift]
            if s == 0:
                if shift == 0:
                    pprev = p_all[i - 1]
                else:
                    pprev = np.zeros(smax + 1, dtype=np.int64)
                    pprev[shift:] = p_all[i - 1][:smax + 1 - shift]
                d = (p - pprev) % N
                term = lp[d]
            else:
                term = gap_pen
            cand = src + term
            m = cand > best
            best = np.where(m, cand, best)
            arg = np.where(m, s, arg)
        best = np.where(ok > 0, best, BIG)
        prev = best
        back[i] = arg
    end = int(np.argmax(prev))
    if prev[end] <= BIG / 2:
        return None, None, None
    path = [0] * n
    sk = end
    for i in range(n - 1, -1, -1):
        path[i] = sk
        if i > 0:
            sk = sk - int(back[i][sk])
            if sk < 0:
                sk = 0
    out = []
    for i in range(n):
        idx = i + path[i]
        if idx >= len(K):
            out.append(WORD)
            continue
        out.append((C[i] - K[idx]) % M)
    return out, float(prev[end]), path


def score_of(stream, ord2):
    clean = [x if x <= WORD else WORD for x in stream]
    return ord2(clean)


def plants(reps=3):
    """Recovery, not z.

    The z statistic is degenerate here and an earlier version of this file printed values in the
    thousands: under any key the DP can find *some* gap pattern that scores about the same, so the
    null spread of the objective is 0.04 while the correct key is 0.08 above it.  Recovery of the
    visible plaintext is the only meaningful number on this construction.
    """
    rng = random.Random("lane40")
    logp = logp_diff(L33.english(60000, off=200000))
    ord2 = DC.fit_chain(L33.english(60000, off=200000), 2)
    n = 600
    print(f"{'gap penalty':>12} {'printed':>8} {'recovery':>9} {'wrong key':>10} {'score':>8}")
    P = plaintext(n, rng)
    K = [rng.randrange(M) for _ in range(8 * n)]
    C, jpath, ptrue = encipher(P, K)
    for gap_pen in (-4.0, -5.0, -6.0, -7.0):
        st, sc, path = decode(C, K, logp, gap_pen)
        if st is None:
            print(f"{gap_pen:12.1f} decode failed")
            continue
        vis = [x for x in st if x <= WORD]
        truth = ptrue[:len(vis)]
        rec = sum(1 for a, b in zip(vis, truth) if a == b) / max(1, len(truth))
        wrong = []
        for _ in range(reps):
            W = [rng.randrange(M) for _ in range(8 * n)]
            stw, _, _ = decode(C, W, logp, gap_pen)
            if stw is None:
                wrong.append(0.0)
                continue
            vw = [x for x in stw if x <= WORD]
            tw = ptrue[:len(vw)]
            wrong.append(sum(1 for a, b in zip(vw, tw) if a == b) / max(1, len(tw)))
        print(f"{gap_pen:12.1f} {len(C):8d} {rec:9.3f} {statistics.fmean(wrong):10.3f} "
              f"{score_of(st, ord2):8.3f}")
    print(f"\nchance is 1/30 = 0.033 (the mask allows 30 of 36 symbols).  A flat gap penalty near\n"
          f"-5 is the best of those tried; a calibrated geometric penalty (s * log 0.2) gave 0.063\n"
          f"and a soft one (-1.7) let the DP take a gap at every position and gave 0.063 as well.")
    return 0


def corpus():
    ord2 = DC.fit_chain(L33.english(60000, off=200000), 2)
    logp = logp_diff(L33.english(60000, off=200000))
    seq = [r for pg in lc.pages_unsolved() for r in pg]
    n = len(seq)
    rng = random.Random("lane40|lp2")
    print(f"corpus {n} printed runes")
    for gap_pen in (-5.0, -7.0, -10.0):
        nulls = []
        for _ in range(4):
            W = [rng.randrange(M) for _ in range(8 * n)]
            stw, _, _ = decode(seq, W, logp, gap_pen)
            nulls.append(score_of(stw, ord2) if stw else BIG)
        mu, sd = statistics.fmean(nulls), statistics.pstdev(nulls)
        best = (BIG, None)
        for name, K in SW_ladders(n):
            st, sc, _ = decode(seq, K, logp, gap_pen)
            if st is None:
                continue
            good = score_of(st, ord2)
            if good - mu > best[0] - mu:
                best = (good, name)
            print(f"  gap {gap_pen:5.1f} {name:>14} score {good:8.3f} "
                  f"z {(good - mu) / sd if sd else float('nan'):+7.2f}")
        print(f"gap {gap_pen:5.1f}: null {mu:.3f}+-{sd:.3f}, best {best[1]}")
    return 0


def SW_ladders(n):
    from lane_twolayer_sweep import ladders
    out = []
    for name, K in ladders(8 * n):
        out.append((name, [k % M for k in K]))
    return out


def main():
    mode = sys.argv[1] if len(sys.argv) > 1 else "plants"
    if mode == "plants":
        return plants()
    return corpus()


if __name__ == "__main__":
    sys.exit(main())
