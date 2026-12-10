"""Lane 47 — KEYSKIP decoded with the letter trigram, as a cross-check of lane 35's difference chain.

Lane 35 read KEYSKIP at 0.902 (400 runes, 19/19 skips) and 0.907 at corpus length using an **order-2
difference chain**: `P((p_i - p_{i-1}) | (p_{i-1} - p_{i-2}), ...)`.  That number is now the basis of the
project's KEYSKIP null, and it rests on one instrument.  Lane 41-42 showed that the *marginal* difference
statistic is nearly empty on this corpus (0.067 nats per position), so the question is whether lane 35's
number came from the statistic it names or from the constraint structure around it.  This lane answers it
with a different statistic — the letter trigram `P(p_i | p_{i-2}, p_{i-1})` — on the same construction.

KEYSKIP, from `skipdecode.encipher_keyskip`:

    c = (p + K[j]) mod 29
    if c equals the previous emitted c and a coin with P = supp = 0.83 fires: advance j, retry
    otherwise emit c and advance j

Two consequences that the difference chain does not use and that make this decode much easier than
V-DELETE's, because they are **hard** conditions on the key, not priors:

  * a *skipped* key symbol `K[j']` must produce exactly the previous cipher symbol:
    `(p_i + K[j']) mod 29 == C[i-1]`.  This is checkable from `(C, K)` alone.
  * the symbol that is finally used must **not** reproduce it, else it would have skipped again.

So the state is the key drift and the number of skips into it, the plaintext advances by exactly one per
printed rune, and the objective is the plaintext trigram with no hidden symbols at all.  State
`(sk, s_prev)` because the trigram needs `p_{i-1}` and `p_{i-2}`, and both are determined by the drifts.

Usage: py -3 lane_keyskip_markov.py plants [n] | corpus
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
import lane_vdelete_markov as VD       # noqa: E402

N = 29
SUPP = 0.83
MAXSKIP = 4          # skips are rare (1/29 x 0.83 per position); 4 is generous
BIG = -1e9


# ------------------------------------------------------------------ construction
def encipher_keyskip(P, K, supp=SUPP, seed=3301):
    """Verbatim from skipdecode, so the plants are the project's own."""
    rng = random.Random(seed)
    C, used, j, c_prev = [], [], 0, None
    for p in P:
        while True:
            c = (p + K[j]) % N
            if c_prev is not None and c == c_prev and rng.random() < supp:
                j += 1
                continue
            break
        C.append(c)
        used.append(j)
        j += 1
        c_prev = c
    return C, used


# ------------------------------------------------------------------ model
def trigram(train, nal=N, alpha=0.5):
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
    return out, np.log((bi + alpha) / (bi + alpha).sum(axis=1, keepdims=True))


def _model(n=800000):
    rng = random.Random("lane47|train")
    train = VD.english_plain(n, rng)
    return trigram(train)


# ------------------------------------------------------------------ decoder
def decode(C, K, tri, bibi, smax=64, supp=SUPP, maxskip=MAXSKIP):
    """Alignment DP over the key drift; skips are hard conditions on the key, not penalties.

    State `(sk, sp)`: the drift at position `i` and the number of skips that produced it.  The plaintext
    advances by exactly one per printed rune, so `p_{i-1}` is `f_{i-1}(sk - s)` and `p_{i-2}` is
    `f_{i-2}(sk - s - sp)` — both determined, which is why the trigram needs no extra state.
    """
    n = len(C)
    NS = maxskip + 1
    Ca = np.array(C, dtype=np.int64)
    Karr = np.array(K, dtype=np.int64)
    Kln = len(Karr)
    ar = np.arange(smax + 1)
    tgt = np.zeros((n, smax + 1), dtype=np.int64)
    okp = np.zeros((n, smax + 1), dtype=bool)
    for i in range(n):
        m = min(smax + 1, max(0, Kln - i))
        if m > 0:
            tgt[i, :m] = (Ca[i] - Karr[i:i + m]) % N
            okp[i, :m] = True

    A = np.full((smax + 1, NS), BIG)
    A[okp[0], :] = 0.0
    back = np.zeros((n, smax + 1, NS), dtype=np.int16)
    logs = math.log(supp)

    def shifted(vec, sh):
        out = np.zeros(smax + 1, dtype=np.int64)
        if sh <= smax:
            out[sh:] = vec[:smax + 1 - sh]
        return out

    for i in range(1, n):
        x = tgt[i]
        prev_c = Ca[i - 1]
        best = np.full((smax + 1, NS), BIG)
        argp = np.zeros((smax + 1, NS), dtype=np.int16)
        for s in range(NS):
            if s > smax:
                break
            a_src = shifted(tgt[i - 1], s)                  # p_{i-1} = f_{i-1}(sk' - s)
            b_src = shifted(tgt[i - 2], s) if i >= 2 else None
            hard = np.ones(smax + 1, dtype=bool)
            for t in range(1, s + 1):
                idx = i + ar - t
                good = idx >= 0
                kv = np.zeros(smax + 1, dtype=np.int64)
                kv[good] = Karr[np.minimum(idx[good], Kln - 1)]
                hard &= good & (((x + kv) % N) == prev_c)
            # The filter fires with probability `supp`, so a would-be doublet is *accepted* with
            # probability 1 - supp.  That gives two regimes and the first version modelled only the
            # second, which made every plant containing an accepted doublet undecodable:
            #   s = 0: the repeat may be accepted  -> weight log(1 - supp) when C[i] == C[i-1];
            #   s > 0: at least one skip fired     -> the final symbol must differ, and every skipped
            #                                        key symbol must reproduce the previous symbol.
            extra = 0.0
            if s == 0:
                if Ca[i] == prev_c:
                    extra = math.log(1.0 - supp)
            else:
                hard &= (Ca[i] != prev_c)
                extra = s * logs
            for sp in range(NS):
                col = np.full(smax + 1, BIG)
                col[s:] = A[:smax + 1 - s, sp]
                if i >= 2:
                    q_src = shifted(b_src, sp)              # p_{i-2} = f_{i-2}(sk' - s - sp)
                    val = col + tri[q_src, a_src, x]
                else:
                    val = col + bibi[a_src, x]
                val = val + extra
                val = np.where(hard & okp[i], val, BIG)
                m = val > best[:, s]
                best[:, s] = np.where(m, val, best[:, s])
                argp[:, s] = np.where(m, sp, argp[:, s])
        A = np.where(okp[i][:, None], best, BIG)
        back[i] = argp
    sk_end, s_end = np.unravel_index(int(np.argmax(A)), A.shape)
    if A[sk_end, s_end] <= BIG / 2:
        return None, None
    path = [0] * n
    sk, scur = int(sk_end), int(s_end)
    for i in range(n - 1, -1, -1):
        path[i] = sk
        if i > 0:
            sp = int(back[i][sk, scur])
            sk -= scur
            scur = sp
            if sk < 0:
                sk = 0
    out = [(int(Ca[i]) - int(Karr[i + path[i]])) % N if i + path[i] < Kln else 0
           for i in range(n)]
    return out, path


def recovery(out, P):
    m = min(len(out), len(P))
    return sum(1 for a, b in zip(out[:m], P[:m]) if a == b) / max(1, m)


def lcs_rec(out, P):
    prev = [0] * (len(P) + 1)
    for x in out:
        cur = [0]
        for j, y in enumerate(P):
            cur.append(prev[j] + 1 if x == y else max(prev[j + 1], cur[j]))
        prev = cur
    return prev[-1] / max(1, len(out), len(P))


def plants(n=400, npl=6):
    tri, bibi = _model()
    rng = random.Random("lane47")
    print(f"KEYSKIP plants of {n} runes; lane 35 reported 0.902 at this length (order-2 difference chain)")
    print(f"{'plant':>5} {'skips':>6} {'pos':>6} {'LCS':>6} {'drift ok':>9}")
    rows = []
    for pi in range(npl):
        P = VD.english_plain(n, rng)
        K = [rng.randrange(N) for _ in range(12 * n)]
        C, used = encipher_keyskip(P, K, seed=rng.getrandbits(32))
        out, path = decode(C, K, tri, bibi)
        if out is None:
            print(f"{pi:5d} decode failed")
            continue
        tru = [j - i for i, j in enumerate(used)]
        offs = {}
        for a, b in zip(path, tru):
            offs[b - a] = offs.get(b - a, 0) + 1
        c = max(offs, key=offs.get)
        dok = sum(1 for a, b in zip(path, tru) if b - a == c) / len(path)
        rec, l = recovery(out, P), lcs_rec(out, P)
        rows.append(rec)
        print(f"{pi:5d} {sum(1 for k in range(1, len(used)) if used[k] - used[k - 1] > 1):6d} "
              f"{rec:6.3f} {l:6.3f} {dok:9.3f}")
    if rows:
        print(f"\nmean positional recovery {statistics.fmean(rows):.3f}")
    return 0


def corpus(nnull=4):
    """LP2's own stream under KEYSKIP, and a plant at the same length for the power figure."""
    tri, bibi = _model()
    seq = [r for pg in lc.pages_unsolved() for r in pg]
    n = len(seq)
    smax = int(0.06 * n) + 60          # drift is the total skip count: ~0.029 per rune, sd 0.17 sqrt(n)
    ord2 = DC.fit_chain(VD.english_plain(200000, random.Random(7)), 2)
    rng = random.Random("lane47|lp2")
    print(f"corpus {n} runes, decoded as KEYSKIP, drift window 0..{smax}")

    def sc(st):
        return ord2([x % N for x in st])

    # power: a plant at corpus length
    P = VD.english_plain(n, rng)
    Kp = [rng.randrange(N) for _ in range(4 * n)]
    Cp, used = encipher_keyskip(P, Kp, seed=rng.getrandbits(32))
    outp, pathp = decode(Cp, Kp, tri, bibi, smax=smax)
    if outp:
        tru = [j - i for i, j in enumerate(used)]
        offs = {}
        for a, b in zip(pathp, tru):
            offs[b - a] = offs.get(b - a, 0) + 1
        c = max(offs, key=offs.get)
        dok = sum(1 for a, b in zip(pathp, tru) if b - a == c) / len(pathp)
        print(f"POWER: corpus-length plant {len(Cp)} runes, positional recovery "
              f"{recovery(outp, P):.3f}, drift {dok:.3f}, bigram score {sc(outp):.3f}")

    nulls = []
    for _ in range(nnull):
        W = [rng.randrange(N) for _ in range(4 * n)]
        st, _ = decode(seq, W, tri, bibi, smax=smax)
        if st is not None:
            nulls.append(sc(st))
    mu, sd = statistics.fmean(nulls), statistics.pstdev(nulls)
    print(f"null (random keys, {len(nulls)}): bigram score {mu:.3f}+-{sd:.3f}")

    from lane_twolayer_sweep import ladders
    best = (-1e9, None)
    for name, K in ladders(4 * n):
        st, _ = decode(seq, [k % N for k in K], tri, bibi, smax=smax)
        if st is None:
            print(f"  {name:>14} no feasible alignment")
            continue
        z = (sc(st) - mu) / sd
        print(f"  {name:>14} bigram {sc(st):7.3f}  z {z:+7.2f}")
        if z > best[0]:
            best = (z, name)
    print(f"\nbest ladder: {best[1]} at z {best[0]:+.2f}")
    return 0


def main():
    mode = sys.argv[1] if len(sys.argv) > 1 else "plants"
    if mode == "corpus":
        return corpus()
    return plants(int(sys.argv[2]) if len(sys.argv) > 2 else 400)


if __name__ == "__main__":
    sys.exit(main())
