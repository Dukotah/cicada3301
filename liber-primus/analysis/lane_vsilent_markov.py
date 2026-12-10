"""Lane 42 — V-SILENT decoded with a plaintext Markov model, and why the difference chain was blind.

Lanes 40 and 41 both rest on the *marginal* difference statistic: `d = (p_i - p_{i-1}) mod 29` and its
30-symbol version.  Lane 41 found that its objective scored the true drift path 0.25-0.29 nats per rune
*worse* than a wrong one, and this file explains that, not as a bug in the DP but as a property of the
statistic.  Measured on the same 80k-rune spaced English stream:

    H(D_1)            = 3.334 nats     uniform over 30 symbols = 3.401   ->  0.067 nats of information
    H(p_i | p_{i-1})  = 2.529 nats                                       ->  0.87  nats of information
    mean log P of the difference chain: order 1 -3.098, order 2 -2.414, order 3 -1.856

The *marginal* difference of English runes is almost uniform.  Unconditioned it is worth 0.097 bits per
position, thirteen times less than the letter bigram, so a decoder scoring `log D_1` has essentially no
signal and lands wherever the gap prior points.  Conditioned on the previous symbols the same quantity
recovers its power, which is why lane 35's keyskip decoder (order 2) reached 0.90 and lane 40's
V-SILENT decoder (order 1) reached 0.32: the second was not weaker by a little, it was blind.

So the model for this construction is a plaintext Markov chain, not a difference distribution:

    term(s, p_{i-1} -> p_i) = log (T^{s+1})[p_{i-1}][p_i] + sum over the s hidden positions of log q

`T` is the 30x30 bigram of the spaced English stream and `T^{s+1}` is its (s+1)-th power — the exact
marginal of a Markov chain over the s hidden steps, so nothing is fitted and nothing is replaced by a
penalty.  `q` is the probability that a position is invisible: `7/36` flat, or `q(K[j'])` computed from
the key symbol at each hidden position, which ranges from 0.02 to 0.9 and is known to the decoder.

State: `sk = j - i`, the key drift.  Transition `sk' = sk + s`, and `p_i` is then determined by
`(C[i] - K[i + sk']) mod 36`, so the DP maximises over `p_{i-1}` for each `(sk', s)` and keeps that
argmax as its backpointer.

Usage: py -3 lane_vsilent_markov.py plants | oracle | corpus
"""
import math
import os
import random
import statistics
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import lane_silent_dp as L40           # noqa: E402  (encipher, plaintext)
import lane_silent_dp3 as L41b         # noqa: E402  (q_per_key, unigram, training stream)
import lane_continuous2 as lc          # noqa: E402
import lane_diffchain as DC            # noqa: E402

NAL = 30
M = 36
WORD = 29
MAXGAP = 6
BIG = -1e9
KMAX = MAXGAP + 1
QFLAT = 7.0 / 36.0


def bigram(train, nal=NAL, alpha=0.5):
    C = np.zeros((nal, nal))
    for t in range(len(train) - 1):
        C[train[t], train[t + 1]] += 1.0
    T = C + alpha
    T /= T.sum(axis=1, keepdims=True)
    return T


def powers(T, kmax=KMAX + 1):
    """log of T^k for k = 1..kmax: the exact marginal over k-1 hidden plaintext symbols."""
    out = [None]
    P = T.copy()
    for k in range(1, kmax + 1):
        if k > 1:
            P = P @ T
        out.append(np.log(np.maximum(P, 1e-300)))
    return out


def decode(C, K, logT, qK=None, maxgap=MAXGAP, want_path=True, band=None):
    """Alignment DP over the key drift, streamed so that memory is O(smax) rather than O(n*smax).

    `p_{i-1}` is *not* free: given the source drift it is `(C[i-1] - K[i-1+sk]) mod 36`, so the term is
    a gather, not a maximisation.  An earlier version of this function maximised over `p_{i-1}` at every
    step; that over-counts and lets the decoder score -2.02 nats per rune on a wrong path, better than
    English's own bigram entropy of -2.53, which is how the error announced itself.

    `band`, when given, is `(mean_per_rune, sd_coefficient, pad)`: the drift is skipped only where the
    prefix sum of printed positions can reach it, so states outside `mean*i +- pad + sd*sqrt(i)` are
    dropped.  With `q = 0.194` invisible positions the drift is Binomial with sd `0.395*sqrt(i)`, so a
    6-sigma band costs nothing in correctness and shrinks the table from 5871 states to a few hundred.
    """
    n = len(C)
    smax = min(len(K) - n - maxgap - 1, int(0.45 * n) + 40)
    if smax < 8:
        return None, None, None
    Ca = np.array(C, dtype=np.int64)
    Karr = np.array(K, dtype=np.int64)
    Kln = len(Karr)
    ar = np.arange(smax + 1)

    lhid = np.full(Kln, math.log(QFLAT))
    if qK is not None:
        lq = np.array([math.log(max(v, 1e-9)) for v in qK])
        lhid = lq[Karr]
    cum = np.concatenate([[0.0], np.cumsum(lhid)])

    def row(i):
        kk = np.full(smax + 1, 0, dtype=np.int64)
        m = min(smax + 1, max(0, Kln - i))
        if m > 0:
            kk[:m] = Karr[i:i + m]
        p = (Ca[i] - kk) % M
        ok = np.zeros(smax + 1, dtype=bool)
        ok[:m] = p[:m] <= WORD
        return p, np.minimum(p, NAL - 1), ok

    p0, ps0, ok0 = row(0)
    A = np.where(ok0, 0.0, BIG)
    back_s = np.zeros((n, smax + 1), dtype=np.int8) if want_path else None
    prev_ps = ps0

    for i in range(1, n):
        _, ps, ok = row(i)
        if band is not None:
            mean, coef, pad = band
            lo = max(0.0, mean * i - pad - coef * math.sqrt(i))
            hi = min(float(smax), mean * i + pad + coef * math.sqrt(i))
            alive = (ar >= lo) & (ar <= hi)
            A = np.where(alive, A, BIG)
            ok = ok & alive
        best = np.full(smax + 1, BIG)
        args = np.zeros(smax + 1, dtype=np.int8)
        for s in range(maxgap + 1):
            if s > smax:
                break
            src = np.full(smax + 1, BIG)
            src[s:] = A[:smax + 1 - s]
            pp = np.zeros(smax + 1, dtype=np.int64)
            pp[s:] = prev_ps[:smax + 1 - s]
            term = logT[s + 1][pp, ps]
            if s > 0:
                pos = i + ar
                term = term + (cum[pos] - cum[pos - s])
            cand = src + term
            m = cand > best
            best = np.where(m, cand, best)
            args = np.where(m, s, args)
        A = np.where(ok, best, BIG)
        if want_path:
            back_s[i] = args
        prev_ps = ps

    end = int(np.argmax(A))
    score = float(A[end])
    if score <= BIG / 2:
        return None, None, None
    path = None
    if want_path:
        path = [0] * n
        sk = end
        for i in range(n - 1, -1, -1):
            path[i] = sk
            if i > 0:
                sk -= int(back_s[i][sk])
                if sk < 0:
                    sk = 0
    out = []
    for i in range(n):
        j = (i + path[i]) if path is not None else i
        out.append(int((Ca[i] - Karr[j]) % M) if j < Kln else WORD)
    return out, score, path


def recovery(stream, ptrue):
    vis = [x for x in stream if x <= WORD]
    truth = ptrue[:len(vis)]
    return sum(1 for a, b in zip(vis, truth) if a == b) / max(1, len(truth))


def state_recovery(path, jpath):
    true_sk = [j - i for i, j in enumerate(jpath)]
    offs = {}
    for a, b in zip(path, true_sk):
        offs[b - a] = offs.get(b - a, 0) + 1
    c = max(offs, key=offs.get)
    return sum(1 for a, b in zip(path, true_sk) if b - a == c) / len(path), c


def score_path(C, K, path, logT, qK=None, maxgap=MAXGAP):
    Karr = np.array(K)
    Kln = len(Karr)
    lhid = np.full(Kln, math.log(QFLAT))
    if qK is not None:
        lq = np.array([math.log(max(v, 1e-9)) for v in qK])
        lhid = lq[Karr]
    tot = 0.0
    pm1 = (C[0] - Karr[path[0]]) % M
    if pm1 > WORD:
        return -np.inf
    for i in range(1, len(C)):
        p = (C[i] - Karr[i + path[i]]) % M
        if p > WORD:
            return -np.inf
        s = path[i] - path[i - 1]
        if s < 0 or s > maxgap:
            return -np.inf
        tot += logT[s + 1][pm1, p]
        for t in range(1, s + 1):
            tot += lhid[i + path[i] - t]
        pm1 = p
    return tot


def _models():
    train, _, uni = L41b._train()
    return train, powers(bigram(train)), L41b.q_per_key(uni)


def _plant(n, rng):
    P = L40.plaintext(n, rng)
    K = [rng.randrange(M) for _ in range(8 * n)]
    C, jpath, ptrue = L40.encipher(P, K)
    return C, jpath, ptrue, K


def oracle(nplants=2, n=600):
    train, logT, qk = _models()
    rng = random.Random("lane42b")
    for pi in range(nplants):
        C, jpath, ptrue, K = _plant(n, rng)
        true_sk = [j - i for i, j in enumerate(jpath)]
        print(f"plant {pi}: {len(C)} printed, true drift {true_sk[-1]}")
        for label, q in (("flat", None), ("q(K)", qk)):
            st, sc, path = decode(C, K, logT, qK=q)
            tv = score_path(C, K, true_sk, logT, qK=q)
            d = tv - sc
            print(f"  {label:>5}: true {tv:9.1f}  decoded {sc:9.1f}  margin {d:+8.1f} "
                  f"({d / len(C):+.3f}/rune)  "
                  f"{'TRUE WINS' if d > 0 else 'decoded wins'}")
    return 0


def plants(nplants=3, n=600):
    train, logT, qk = _models()
    rng = random.Random("lane42b")
    print(f"plant {n} runes; chance 1/30 = 0.033")
    print(f"{'plant':>5} {'printed':>7} {'prior':>6} {'text rec':>8} {'state rec':>9}")
    for pi in range(nplants):
        C, jpath, ptrue, K = _plant(n, rng)
        for label, q in (("flat", None), ("q(K)", qk)):
            st, sc, path = decode(C, K, logT, qK=q)
            if st is None:
                print(f"{pi:5d} {len(C):7d} {label:>6} decode failed")
                continue
            srec, _ = state_recovery(path, jpath)
            print(f"{pi:5d} {len(C):7d} {label:>6} {recovery(st, ptrue):8.3f} {srec:9.3f}")
    return 0


def corpus(nnull=4, nplant=1):
    """The LP2 test: power on a corpus-length plant, then the ten key ladders against a matched null."""
    train, logT, qk = _models()
    ord2 = DC.fit_chain(train, 2)
    seq = [r for pg in lc.pages_unsolved() for r in pg]
    n = len(seq)
    rng = random.Random("lane42b|lp2")
    print(f"corpus {n} printed runes; key space is the ten SW ladders mod 36")

    def sc(st):
        return ord2([x if x <= WORD else WORD for x in st])

    for _ in range(nplant):
        P = L40.plaintext(n, rng)
        Kp = [rng.randrange(M) for _ in range(8 * n)]
        Cp, jp, pt = L40.encipher(P, Kp)
        st, s1, path = decode(Cp, Kp, logT, qK=qk)
        srec, _ = state_recovery(path, jp)
        print(f"POWER: corpus-length plant {len(Cp)} printed, text recovery "
              f"{recovery(st, pt):.3f}, state {srec:.3f}, model score {s1:.0f}, "
              f"bigram score {sc(st):.3f}")

    nulls_m, nulls_b = [], []
    for _ in range(nnull):
        W = [rng.randrange(M) for _ in range(8 * n)]
        st, s1, _ = decode(seq, W, logT, qK=qk)
        if st is None:
            continue
        nulls_m.append(s1)
        nulls_b.append(sc(st))
    mu_m, sd_m = statistics.fmean(nulls_m), statistics.pstdev(nulls_m)
    mu_b, sd_b = statistics.fmean(nulls_b), statistics.pstdev(nulls_b)
    print(f"null (random keys, {len(nulls_m)}): model score {mu_m:.0f}+-{sd_m:.0f}   "
          f"bigram score {mu_b:.3f}+-{sd_b:.3f}")

    st0, s0, _ = decode(seq, [0] * (8 * n), logT, qK=qk)
    print(f"control, all-zero key: model {s0:.0f} (z {(s0 - mu_m) / sd_m:+.2f}), "
          f"bigram {sc(st0):.3f} (z {(sc(st0) - mu_b) / sd_b:+.2f})")

    best = (BIG, None, None)
    for name, K in L40.SW_ladders(n):
        st, s1, _ = decode(seq, K, logT, qK=qk)
        if st is None:
            print(f"  {name:>14} decode failed")
            continue
        zb = (sc(st) - mu_b) / sd_b
        zm = (s1 - mu_m) / sd_m
        print(f"  {name:>14} model {s1:9.0f} z {zm:+7.2f}   bigram {sc(st):7.3f} z {zb:+7.2f}")
        if zb > best[0]:
            best = (zb, name, sc(st))
    print(f"\nbest ladder: {best[1]} at bigram z {best[0]:+.2f} ({best[2]:.3f})")
    return 0


def main():
    mode = sys.argv[1] if len(sys.argv) > 1 else "oracle"
    if mode == "oracle":
        return oracle()
    if mode == "plants":
        return plants()
    return corpus()


if __name__ == "__main__":
    sys.exit(main())
