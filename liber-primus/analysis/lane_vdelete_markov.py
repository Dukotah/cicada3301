"""Lane 43 — V-DELETE decoded with the same Markov instrument, which no decoder has done.

C11 (upstream) scores two variants and the reference beam gets 0/40 on both.  Lane 41-42 built a
language-model decoder for V-SILENT and lifted it from 0.32 to 0.91.  This lane does the same for
V-DELETE, the construction the project's own leak census (round48/M1) fitted with `delta = 0.187`:

    A = strict_filter(P, K)          # skip key symbols until the cipher symbol differs from the last
    C = [a for a in A if not deleted(a)]     # each A position deleted with probability 0.187

A deleted rune takes its plaintext rune and its key symbol with it, so between two printed runes there
are `s` deleted positions and the plaintext advanced by `s + 1`.  That is the *same* geometry as
V-SILENT, which is why one instrument serves both:

    term(s, p_{i-1} -> p_i) = log (T^{s+1})[p_{i-1}][p_i] + s * log(delta)

with `T` the 29x29 bigram of unspaced English (`plain` in c11 has no word-space symbol, unlike
V-SILENT's 36-symbol plaintext) and no fitted parameter: 0.187 is the census figure, not a knob.

Two things this lane measures that lane 30 could not:

  * whether V-DELETE is readable by a language model at all.  Lane 30 tested periodic *keys* on it with
    a zero-freedom rule engine, which is a null on the key family, not on the construction;
  * whether the strict filter's "no two equal adjacent cipher symbols" rule is usable as a constraint.
    `no_doublet` forbids transitions whose cipher symbol repeats the previous one, which is exactly what
    the filter guarantees and what lanes 40-42 did not exploit.

The English model here is order 1 in the plaintext, which lane 41-42 established is the difference
between blind and working: the *marginal* difference statistic carries 0.067 nats per position, the
letter bigram 0.87.

Usage: py -3 lane_vdelete_markov.py plants | oracle | corpus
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
import lane_diffchain as DC            # noqa: E402
import lane_twolayer as L33            # noqa: E402

N = 29
DELTA = 0.187
MAXGAP = 8
MAXDRIFT = 14
KMAX = MAXGAP + 1
BIG = -1e9
LOGD = math.log(DELTA)


# ------------------------------------------------------------------ construction (upstream c11)
def strict(P, K, mod=N):
    """c11's `_strict`: skip key symbols until the cipher symbol differs from the previous one."""
    out, j, cp = [], 0, None
    for p in P:
        while (p + K[j]) % mod == cp:
            j += 1
        cp = (p + K[j]) % mod
        out.append(cp)
        j += 1
    return out


def enc_delete(P, K, rng, delta=DELTA):
    """Returns (printed ciphertext, plaintext of the printed positions, positions in A that printed)."""
    A = strict(P, K, N)
    keep = [rng.random() >= delta for _ in A]
    return ([c for c, k in zip(A, keep) if k], [p for p, k in zip(P, keep) if k],
            [i for i, k in enumerate(keep) if k])


def english_plain(n, rng):
    """Unspaced English: the c11 `plain` stream is runes 0..28 with no word-space symbol."""
    base = L33.english(n * 2, off=rng.randrange(0, 40000))
    return (base * (2 * n // max(1, len(base)) + 1))[:n]


# ------------------------------------------------------------------ model
def bigram(train, nal=N, alpha=0.5):
    C = np.zeros((nal, nal))
    for t in range(len(train) - 1):
        C[train[t], train[t + 1]] += 1.0
    T = C + alpha
    T /= T.sum(axis=1, keepdims=True)
    return T


def powers(T, kmax=KMAX + 1):
    out = [None]
    Pk = T.copy()
    for k in range(1, kmax + 1):
        if k > 1:
            Pk = Pk @ T
        out.append(np.log(np.maximum(Pk, 1e-300)))
    return out


def _train(n=80000):
    rng = random.Random("lane43|train")
    train = english_plain(n, rng)
    return train, powers(bigram(train))


# ------------------------------------------------------------------ decoder
def decode(C, K, logT, maxdrift=MAXDRIFT, maxskip=0, no_doublet=False, want_path=True):
    """DP over the key drift, splitting the invisible positions into deletions and filter skips.

    A drift increment `s` is not the same as a plaintext advance: `a` of the `s` consumed key symbols
    belong to deleted runes (they carry a plaintext rune) and `k = s - a` are strict-filter skips (they
    do not).  So for a given `s` the term ranges over `a = 0..s`:

        log T^{a+1}[p_{i-1}][p_i] + a*log(delta) + (s - a)*log(1/29)

    The skip probability is exactly 1/29 for a uniform key: the filter fires when `(p + K[j]) mod 29`
    would equal the previous cipher symbol, which happens with probability 1/29 and is independent of
    the plaintext.  The first version of this lane set `a = s`, which is only right when no skip ever
    fires; over 195 printed runes about 14 skips fire, which is why recovery stopped at 0.89.
    """
    n = len(C)
    smax = min(len(K) - n - maxdrift - 1, int(0.70 * n) + 40)
    if smax < 8:
        return None, None, None
    Ca = np.array(C, dtype=np.int64)
    Karr = np.array(K, dtype=np.int64)
    Kln = len(Karr)
    ar = np.arange(smax + 1)
    LOGS = math.log(1.0 / N)

    def row(i):
        kk = np.zeros(smax + 1, dtype=np.int64)
        m = min(smax + 1, max(0, Kln - i))
        if m > 0:
            kk[:m] = Karr[i:i + m]
        return (Ca[i] - kk) % N, m

    p0, m0 = row(0)
    A = np.where(ar < m0, 0.0, BIG)
    back_s = np.zeros((n, smax + 1), dtype=np.int16) if want_path else None
    back_a = np.zeros((n, smax + 1), dtype=np.int16) if want_path else None
    prev_p = p0

    for i in range(1, n):
        p, m = row(i)
        best = np.full(smax + 1, BIG)
        bs = np.zeros(smax + 1, dtype=np.int16)
        ba = np.zeros(smax + 1, dtype=np.int16)
        for s in range(maxdrift + 1):
            if s > smax:
                break
            src = np.full(smax + 1, BIG)
            src[s:] = A[:smax + 1 - s]
            pp = np.zeros(smax + 1, dtype=np.int64)
            pp[s:] = prev_p[:smax + 1 - s]
            base = src          # the (s - a) LOGS term below already charges the skips
            for a in range(s + 1):
                if a > MAXGAP or (s - a) > maxskip:
                    continue
                term = logT[a + 1][pp, p] + a * LOGD - (s - a) * LOGS
                cand = base + term
                mm = cand > best
                best = np.where(mm, cand, best)
                bs = np.where(mm, s, bs)
                ba = np.where(mm, a, ba)
        if no_doublet:
            best = np.where((p == Ca[i - 1]) & (best > BIG / 2), BIG, best)
        A = np.where(ar < m, best, BIG)
        if want_path:
            back_s[i] = bs
            back_a[i] = ba
        prev_p = p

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
    out = [(int(Ca[i]) - int(Karr[i + path[i]])) % N if i + path[i] < Kln else 0
           for i in range(n)]
    return out, score, path


def trigram(train, nal=N, alpha=0.5):
    """P(p_i | p_{i-2}, p_{i-1}) with bigram backoff: the second-order plaintext model."""
    tri = np.zeros((nal, nal, nal))
    bi = np.zeros((nal, nal))
    for t in range(len(train) - 2):
        tri[train[t], train[t + 1], train[t + 2]] += 1.0
        bi[train[t + 1], train[t + 2]] += 1.0
    out = np.zeros((nal, nal, nal))
    for q in range(nal):
        for pp in range(nal):
            row = tri[q, pp] + alpha
            out[q, pp] = np.log(row / row.sum())
    bibi = np.log((bi + alpha) / (bi + alpha).sum(axis=1, keepdims=True))
    return out, bibi


def decode_refined(C, K, logT, tri, bibi, initial, maxdrift=MAXDRIFT, w=1.0, want_path=True):
    """Second pass: the order-2 term uses the plaintext that pass 1 put two positions back.

    The rigorous order-2 DP needs the state `(sk, p_{i-2}, p_{i-1})`, which costs a 29-fold max at every
    step.  Fixing `p_{i-2}` from a first pass removes that dimension at no cost, and the fixpoint is
    re-decoded once; this is the standard trick and it is marked as a heuristic, not as exact inference.
    """
    n = len(C)
    smax = min(len(K) - n - maxdrift - 1, int(0.70 * n) + 40)
    if smax < 8:
        return None, None, None
    Ca = np.array(C, dtype=np.int64)
    Karr = np.array(K, dtype=np.int64)
    Kln = len(Karr)
    ar = np.arange(smax + 1)
    LOGS = math.log(1.0 / N)

    def row(i):
        kk = np.zeros(smax + 1, dtype=np.int64)
        m = min(smax + 1, max(0, Kln - i))
        if m > 0:
            kk[:m] = Karr[i:i + m]
        return (Ca[i] - kk) % N, m

    p0, m0 = row(0)
    A = np.where(ar < m0, 0.0, BIG)
    back_s = np.zeros((n, smax + 1), dtype=np.int16) if want_path else None
    prev_p = p0
    for i in range(1, n):
        p, m = row(i)
        q = initial[i - 2] if i >= 2 else -1
        best = np.full(smax + 1, BIG)
        bs = np.zeros(smax + 1, dtype=np.int16)
        for s in range(maxdrift + 1):
            if s > smax:
                break
            src = np.full(smax + 1, BIG)
            src[s:] = A[:smax + 1 - s]
            pp = np.zeros(smax + 1, dtype=np.int64)
            pp[s:] = prev_p[:smax + 1 - s]
            if s == 0 and q >= 0:
                term = w * tri[q][pp, p] + (1.0 - w) * bibi[pp, p]
            elif s == 0:
                term = bibi[pp, p]
            elif s <= MAXGAP:
                term = logT[s + 1][pp, p] + s * LOGD
            else:
                continue
            cand = src + term
            mm = cand > best
            best = np.where(mm, cand, best)
            bs = np.where(mm, s, bs)
        A = np.where(ar < m, best, BIG)
        if want_path:
            back_s[i] = bs
        prev_p = p
    end = int(np.argmax(A))
    score = float(A[end])
    if score <= BIG / 2:
        return None, None, None
    path = [0] * n
    sk = end
    for i in range(n - 1, -1, -1):
        path[i] = sk
        if i > 0:
            sk -= int(back_s[i][sk])
            if sk < 0:
                sk = 0
    out = [(int(Ca[i]) - int(Karr[i + path[i]])) % N if i + path[i] < Kln else 0
           for i in range(n)]
    return out, score, path


def recovery(stream, truth):
    m = min(len(stream), len(truth))
    return sum(1 for a, b in zip(stream[:m], truth[:m]) if a == b) / max(1, m)


def lcs_recovery(stream, truth):
    """c11's own notion of recovery: LCS over the two sequences, normalised by the longer one."""
    prev = [0] * (len(truth) + 1)
    for x in stream:
        cur = [0]
        for j, y in enumerate(truth):
            cur.append(prev[j] + 1 if x == y else max(prev[j + 1], cur[j]))
        prev = cur
    return prev[-1] / max(1, len(stream), len(truth))


def state_recovery(path, keep):
    """The printed positions' index in A gives the true drift up to a constant."""
    true_sk = [a - i for i, a in enumerate(keep)]
    offs = {}
    for a, b in zip(path, true_sk):
        offs[b - a] = offs.get(b - a, 0) + 1
    c = max(offs, key=offs.get)
    return sum(1 for a, b in zip(path, true_sk) if b - a == c) / len(path), c


def _plant(n, rng):
    P = english_plain(n, rng)
    K = [rng.randrange(N) for _ in range(6 * n)]
    C, truth, keep = enc_delete(P, K, rng)
    return C, truth, keep, K


def plants(nplants=8, n=295):
    """c11's own plant geometry: `ln = L/(1-delta)` plaintext runes, ~240 printed."""
    train, logT = _train()
    rng = random.Random("lane43b")
    rows = []
    print(f"plants of {n} plaintext runes; c11's bar is LCS >= 0.85 and 80 % of plants passing")
    print(f"{'plant':>5} {'printed':>7} {'maxskip':>7} {'LCS':>6} {'pos':>6} {'state':>6}")
    for pi in range(nplants):
        C, truth, keep, K = _plant(n, rng)
        for ms in (0,):
            st, sc, path = decode(C, K, logT, maxskip=ms)
            if st is None:
                print(f"{pi:5d} {len(C):7d} {ms:7d} decode failed")
                continue
            l = lcs_recovery(st, truth)
            srec, _ = state_recovery(path, keep)
            if ms == 0:
                rows.append(l)
            print(f"{pi:5d} {len(C):7d} {ms:7d} {l:6.3f} {recovery(st, truth):6.3f} {srec:6.3f}")
    if rows:
        ok = sum(1 for x in rows if x >= 0.85)
        print(f"\nmaxskip=0: mean LCS {statistics.fmean(rows):.3f}, median "
              f"{statistics.median(rows):.3f}, {ok}/{len(rows)} plants at or above the 0.85 bar "
              f"({ok / len(rows):.0%}, c11 needs 80 %)")
    return 0


def oracle(nplants=2, n=240):
    """Does the objective prefer the true path?  Lane 41's test, applied before trusting any null."""
    train, logT = _train()
    rng = random.Random("lane43b")
    for pi in range(nplants):
        C, truth, keep, K = _plant(n, rng)
        true_sk = [a - i for i, a in enumerate(keep)]
        for nd in (False, True):
            st, sc, path = decode(C, K, logT, no_doublet=nd)
            tv = score_path(C, K, true_sk, logT)
            print(f"plant {pi} no_doublet={nd}: true {tv:9.1f} decoded {sc:9.1f} "
                  f"margin {tv - sc:+8.1f} ({(tv - sc) / len(C):+.3f}/rune)")
    return 0


def score_path(C, K, path, logT, maxgap=MAXGAP):
    Karr = np.array(K)
    tot = 0.0
    pm1 = (C[0] - Karr[path[0]]) % N
    for i in range(1, len(C)):
        p = (C[i] - Karr[i + path[i]]) % N
        s = path[i] - path[i - 1]
        if s < 0 or s > maxgap:
            return -np.inf
        tot += logT[s + 1][pm1, p] + s * LOGD
        pm1 = p
    return tot


def corpus(nnull=4):
    """LP2's own stream under V-DELETE, decoded by the language model.

    The order-2 DP's state is `(sk, s_prev)`, so its backpointer table is `n * smax * 9`; at the corpus
    length that is 684 MB and it is not needed for a null test, where the only question is whether any
    key family lifts the score above a matched null.  The order-1 DP (`decode`) is used here and that is
    the weaker of the two, which biases this test *towards* missing a hit.
    """
    train, logT = _train()
    ord2 = DC.fit_chain(train, 2)
    seq = [r for pg in lc.pages_unsolved() for r in pg]
    n = len(seq)
    rng = random.Random("lane43c|lp2")
    print(f"corpus {n} printed runes, decoded as V-DELETE (mod 29, delta = {DELTA})")

    def sc(st):
        return ord2([x % N for x in st])

    nulls = []
    for _ in range(nnull):
        W = [rng.randrange(N) for _ in range(6 * n)]
        st, s1, _ = decode(seq, W, logT)
        if st is not None:
            nulls.append((s1, sc(st)))
    mu, sd = statistics.fmean(x[0] for x in nulls), statistics.pstdev(x[0] for x in nulls)
    mub, sdb = statistics.fmean(x[1] for x in nulls), statistics.pstdev(x[1] for x in nulls)
    print(f"null (random keys, {len(nulls)}): model {mu:.0f}+-{sd:.0f}   bigram {mub:.3f}+-{sdb:.3f}")

    from lane_twolayer_sweep import ladders
    best = (-BIG, None)
    for name, K in ladders(6 * n):
        st, s1, _ = decode(seq, [k % N for k in K], logT)
        if st is None:
            print(f"  {name:>14} no feasible alignment")
            continue
        zm = (s1 - mu) / sd
        zb = (sc(st) - mub) / sdb
        print(f"  {name:>14} model {s1:9.0f} z {zm:+7.2f}   bigram {sc(st):7.3f} z {zb:+7.2f}")
        if zm > best[0]:
            best = (zm, name)
    print(f"\nbest ladder by the model score: {best[1]} at z {best[0]:+.2f}")
    return 0


def main():
    mode = sys.argv[1] if len(sys.argv) > 1 else "plants"
    if mode == "oracle":
        return oracle()
    if mode == "corpus":
        return corpus()
    return plants()


if __name__ == "__main__":
    sys.exit(main())
