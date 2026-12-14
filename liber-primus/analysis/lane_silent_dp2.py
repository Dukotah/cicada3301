"""Lane 41 — V-SILENT decoded with the English model *marginalised over dropped runes*.

Lane 40 built the first language-model decoder for V-SILENT and reported 0.323 recovery with a flat
penalty per invisible position, chosen by hand over {-4, -5, -6, -7}.  It named its own weakness: the
objective "must not lie across a gap", and a flat penalty is a lie — it charges every gap the same,
whatever the plaintext does, and it introduces one fitted parameter per decoder.

The honest term is not a penalty at all.  Under V-SILENT a printed rune at plaintext state 29*q is
preceded by s invisible positions, so the plaintext advanced by s+1 English steps:

    p_i - p_{i-1}  =  sum of (s+1) consecutive English differences     (mod 29)

so the likelihood of the difference is the (s+1)-fold marginal, not the 1-fold one and not a constant.
Write `D_k(x) = P(P[t+k] - P[t] = x)` measured on a training stream.  With `q = 7/36` the probability
that s positions are dropped and then one is printed is `(1-q) q^s`, so

    score = sum_i [ log D_{s_i + 1}( (p_i - p_{i-1}) mod 29 ) + s_i * log q ]

with **no fitted parameter at all**: s = 0 uses D_1, which is exactly lane 35's difference chain, and
longer gaps are paid for twice — by the spread of D_{s+1} and by the geometric prior.  The flat penalty
is the special case `D_k = const` plus a constant per step, so this lane strictly generalises lane 40.

Sanity check that the bookkeeping is right: `log D_2` averages about -3.3 nats and `log q = -1.638`,
so a single dropped position costs about -4.94 — the value lane 40 found by sweeping, -5.0.  The sweep
was rediscovering the construction's own prior.  What the sweep could not do is distinguish s = 1 from
s = 6: this objective charges -4.94, -6.58, -8.22, ... for them.

Usage: py -3 lane_silent_dp2.py plants | corpus | ablation
"""
import math
import os
import random
import statistics
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import lane_silent_dp as L40           # noqa: E402  (encipher, plaintext, masks)
import lane_continuous2 as lc          # noqa: E402
import lane_diffchain as DC            # noqa: E402
import lane_twolayer as L33            # noqa: E402

N = 29
M = 36
WORD = 29
MAXGAP = 6
BIG = -1e9
KMAX = MAXGAP + 1                      # largest step count the objective can ask for
Q = 7.0 / 36.0                         # P(silent), fixed by the construction
LOGQ = math.log(Q)


def marginal_diffs(train, kmax=KMAX):
    """log D_k for k = 1..kmax, measured on the training stream.

    Alpha smoothing keeps an unseen difference finite; with 60k runes and 29 bins every bin of D_1 is
    populated and D_7 still averages ~200 counts per bin, so the smoothing is a safety net rather than
    a modelling choice.
    """
    alpha = 0.5
    n = len(train)
    out = []
    for k in range(1, kmax + 1):
        hist = [0] * N
        for t in range(n - k):
            hist[(train[t + k] - train[t]) % N] += 1
        tot = sum(hist)
        out.append([math.log((c + alpha) / (tot + alpha * N)) for c in hist])
    return np.array(out)


def decode(C, K, lpk, maxgap=MAXGAP, use_prior=True):
    """DP over the absolute key drift with the marginalised objective.

    State: sk = j - i, the number of key symbols consumed beyond one per printed rune.  Transition
    sk_cur = sk_prev + s, where s is the number of invisible positions between the two printed runes;
    the plaintext therefore advanced s+1 English steps and the term is lpk[s][diff] + s*log q.
    """
    n = len(C)
    smax = min(len(K) - n - maxgap - 1, int(0.45 * n) + 40)
    if smax < 8:
        return None, None, None
    Ca = np.array(C, dtype=np.int64)
    Karr = np.array(K, dtype=np.int64)
    Kln = len(Karr)
    idx_all = np.arange(n)[:, None] + np.arange(smax + 1)[None, :]
    inkey = idx_all < Kln
    kk = np.where(inkey, Karr[np.minimum(idx_all, Kln - 1)], 0)
    p_all = (Ca[:, None] - kk) % M
    ok_all = (inkey & (p_all <= WORD)).astype(float)

    prev = np.where(ok_all[0] > 0, 0.0, BIG)
    back = np.zeros((n, smax + 1), dtype=np.int8)
    lpq = [lpk[s] + (s * LOGQ if use_prior else 0.0) for s in range(maxgap + 1)]
    for i in range(1, n):
        p, ok = p_all[i], ok_all[i]
        best = np.full(smax + 1, BIG)
        arg = np.zeros(smax + 1, dtype=np.int8)
        for s in range(maxgap + 1):
            if s > smax:
                break
            src = np.full(smax + 1, BIG)
            src[s:] = prev[:smax + 1 - s]
            pprev = np.zeros(smax + 1, dtype=np.int64)
            pprev[s:] = p_all[i - 1][:smax + 1 - s]
            d = (p - pprev) % N
            cand = src + lpq[s][d]
            m = cand > best
            best = np.where(m, cand, best)
            arg = np.where(m, s, arg)
        prev = np.where(ok > 0, best, BIG)
        back[i] = arg
    end = int(np.argmax(prev))
    if prev[end] <= BIG / 2:
        return None, None, None
    path = [0] * n
    sk = end
    for i in range(n - 1, -1, -1):
        path[i] = sk
        if i > 0:
            sk -= int(back[i][sk])
            if sk < 0:
                sk = 0
    out = [(int(C[i]) - int(Karr[i + path[i]])) % M if i + path[i] < Kln else WORD
           for i in range(n)]
    return out, float(prev[end]), path


def recovery(stream, ptrue):
    vis = [x for x in stream if x <= WORD]
    truth = ptrue[:len(vis)]
    return sum(1 for a, b in zip(vis, truth) if a == b) / max(1, len(truth))


def gap_profile(path):
    """How many gaps the decoder takes at each size — the check that it is not just answering s = 0."""
    prof = {}
    prev = 0
    for sk in path[1:]:
        d = sk - prev
        prof[d] = prof.get(d, 0) + 1
        prev = sk
    return dict(sorted(prof.items()))


def plants(reps=3, n=600, nplants=3):
    train = L33.english(60000, off=200000)
    lpk = marginal_diffs(train)
    ord2 = DC.fit_chain(train, 2)
    rng = random.Random("lane41")
    print(f"plant length {n}, {nplants} plants per row; chance 1/30 = 0.033")
    print(f"{'plant':>5} {'printed':>8} {'prior':>6} {'recovery':>9} {'wrong key':>10} {'gaps taken':>28}")
    for pi in range(nplants):
        P = L40.plaintext(n, rng)
        K = [rng.randrange(M) for _ in range(8 * n)]
        C, jpath, ptrue = L40.encipher(P, K)
        # the true gap profile, as enciphered
        trueprof = {}
        pj = 0
        for j in jpath:
            s = j - pj - 1
            trueprof[s] = trueprof.get(s, 0) + 1
            pj = j + 1
        for use_prior in (False, True):
            st, sc, path = decode(C, K, lpk, use_prior=use_prior)
            if st is None:
                print(f"{pi:5d} {len(C):8d} {str(use_prior):>6} decode failed")
                continue
            rec = recovery(st, ptrue)
            wrong = []
            for _ in range(reps):
                W = [rng.randrange(M) for _ in range(8 * n)]
                stw, _, _ = decode(C, W, lpk, use_prior=use_prior)
                wrong.append(0.0 if stw is None else recovery(stw, ptrue))
            prof = gap_profile(path)
            txt = " ".join(f"{k}:{v}" for k, v in prof.items() if k <= 3)
            print(f"{pi:5d} {len(C):8d} {str(use_prior):>6} {rec:9.3f} {statistics.fmean(wrong):10.3f} "
                  f"{txt:>28}")
        print(f"{'':5} {'':8} {'truth':>6} {'':9} {'':10} "
              + " ".join(f"{k}:{v}" for k, v in sorted(trueprof.items()) if k <= 3))
    print("\nLane 40 with a flat penalty: 0.323 recovery at -5, wrong key 0.036.")
    return 0


def corpus():
    train = L33.english(60000, off=200000)
    lpk = marginal_diffs(train)
    ord2 = DC.fit_chain(train, 2)
    seq = [r for pg in lc.pages_unsolved() for r in pg]
    n = len(seq)
    rng = random.Random("lane41|lp2")
    print(f"corpus {n} printed runes")
    nulls = []
    for _ in range(4):
        W = [rng.randrange(M) for _ in range(8 * n)]
        stw, _, _ = decode(seq, W, lpk)
        nulls.append(ord2([x if x <= WORD else WORD for x in stw]) if stw else BIG)
    mu, sd = statistics.fmean(nulls), statistics.pstdev(nulls)
    print(f"null {mu:.3f} +- {sd:.3f}")
    rows = []
    for name, K in L40.SW_ladders(n):
        st, sc, _ = decode(seq, K, lpk)
        if st is None:
            continue
        good = ord2([x if x <= WORD else WORD for x in st])
        rows.append((good, name))
        print(f"  {name:>14} score {good:8.3f} z {(good - mu) / sd:+.2f}")
    rows.sort(reverse=True)
    if rows:
        print(f"\nbest ladder: {rows[0][1]} at {rows[0][0]:.3f}")
    return 0


def main():
    mode = sys.argv[1] if len(sys.argv) > 1 else "plants"
    if mode == "plants":
        return plants()
    if mode == "ablation":
        return plants(nplants=1, reps=1)
    return corpus()


if __name__ == "__main__":
    sys.exit(main())
