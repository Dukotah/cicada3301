"""Lane 55 — V-TWOLAYER's readability by language-model order, with the skip branch actually working.

Lane 48 reported 0.251 positional recovery for V-TWOLAYER with the shift marginalised, and lane 50 carried
0.079 at 800 runes into the C17 table.  Both numbers come from a decoder whose `k > 0` branch was
unreachable: in `lane_twolayer_markov.decode` the hard filter condition is built as

    pi  = (C[i] - K[i+sk-t] - s) % 29              # = A[i] under the substitution
    cond = (pi + K[i+sk-t]) % 29 == A[i-1]         # = (A[i] == A[i-1]), i.e. exactly `eq`
    hard = ~eq & cond                              # -> empty

so every transition with a skip scored -inf and the drift could never advance.  Measured: with `supp = 0`
(no skip possible) that decoder reaches 0.629 and decode-side drift 0; with `supp = 0.83` it reaches 0.121
and a maximum decoded drift of 1 over 240 runes, against 10 true skips.  The published 0.251 was therefore a
shift-only decode wearing a skip model's name.

This lane measures the same construction with a decoder whose skip branch is reachable, and separates the two
things that were previously confounded:

    order 1   term L2[p_{i-1}, p_i]        — a bigram, with the corrected filter
    order 2   term L3[p_{i-2}, p_{i-1}, p_i] — a trigram, lane 54's decoder

The order-1 row is obtained by feeding lane 54's decoder an L3 that ignores its first index
(`L3[a,b,c] = L2[b,c]`), which is the same Viterbi with one fewer real constraint — so the comparison isolates
the language model, not the search.

Usage: py -3 lane_twolayer_orders.py [n] [nplants]
"""
import os
import random
import statistics
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import lane_vdelete_markov as VD       # noqa: E402
import lane_twolayer_markov as TL      # noqa: E402
import lane_twolayer_trigram as L54    # noqa: E402

N = 29


def corpus(n=800, nnull=4):
    """The lane 50 row for V-TWOLAYER, re-measured with a decoder whose skip branch works."""
    import statistics as st
    import lane_continuous2 as lc
    import lane_diffchain as DC
    L2, L3 = L54.models()
    sc = DC.fit_chain(VD.english_plain(200000, random.Random(7)), 2)
    seq = [r for pg in lc.pages_unsolved() for r in pg][:n]
    rng = random.Random("lane55|null")

    def score(x):
        return sc([int(v) % N for v in x])

    P = VD.english_plain(n, rng)
    K = [rng.randrange(N) for _ in range(8 * n)]
    C, used, trues = TL.enc_twolayer(P, K, seed=rng.getrandbits(32))
    out, path, shf = L54.decode(C, K, L2, L3)
    prec = L54.recovery(out, P) if out else float("nan")
    psc = score(out) if out else float("nan")
    nulls = []
    for _ in range(nnull):
        W = [rng.randrange(N) for _ in range(8 * n)]
        st0 = L54.decode(seq, W, L2, L3)[0]
        if st0 is not None:
            nulls.append(score(st0))
    mu, sd = st.fmean(nulls), st.pstdev(nulls)
    print(f"V-TWOLAYER with a trigram, n = {n}, {len(nulls)} nulls")
    print(f"plant recovery {prec:.3f}, plant score {psc:.3f}")
    print(f"null (LP2, random keys) {mu:.3f} +- {sd:.3f}")
    print(f"power: plant at {(psc - mu) / sd:+.1f} sigma; best null z {max((x - mu) / sd for x in nulls):+.2f}")
    return 0


def main():
    if (sys.argv[1] if len(sys.argv) > 1 else "") == "corpus":
        return corpus(int(sys.argv[2]) if len(sys.argv) > 2 else 800,
                      int(sys.argv[3]) if len(sys.argv) > 3 else 4)
    n = int(sys.argv[1]) if len(sys.argv) > 1 else 240
    npl = int(sys.argv[2]) if len(sys.argv) > 2 else 3
    L2, L3 = L54.models()
    L3big = np.broadcast_to(L2[None, :, :], (N, N, N))
    rng = random.Random("lane55")
    print(f"V-TWOLAYER, {n} runes, Q2 = {L54.Q2}, supp = {L54.SUPP}; lane 33's given-shift ceiling 0.772")
    print(f"{'plant':>5} {'jumps':>6} {'order-1 rec':>12} {'order-2 rec':>12} "
          f"{'order-1 shift':>14} {'order-2 shift':>14}")
    r1, r2, s1, s2 = [], [], [], []
    for pi in range(npl):
        P = VD.english_plain(n, rng)
        K = [rng.randrange(N) for _ in range(8 * n)]
        C, used, trues = TL.enc_twolayer(P, K, seed=rng.getrandbits(32))
        jumps = sum(1 for k in range(1, len(trues)) if trues[k] != trues[k - 1])
        row = []
        for L3x in (L3big, L3):
            out, path, shf = L54.decode(C, K, L2, L3x)
            if out is None:
                row.append((None, None))
                continue
            d = {}
            for a, b in zip(shf, trues):
                d[(b - a) % N] = d.get((b - a) % N, 0) + 1
            c = max(d, key=d.get)
            row.append((L54.recovery(out, P),
                        sum(1 for a, b in zip(shf, trues) if (b - a) % N == c) / len(shf)))
        (a1, b1), (a2, b2) = row
        if a1 is not None:
            r1.append(a1)
            s1.append(b1)
        if a2 is not None:
            r2.append(a2)
            s2.append(b2)
        print(f"{pi:5d} {jumps:6d} {a1 if a1 is not None else float('nan'):12.3f} "
              f"{a2 if a2 is not None else float('nan'):12.3f} "
              f"{b1 if b1 is not None else float('nan'):14.3f} "
              f"{b2 if b2 is not None else float('nan'):14.3f}")
    if r1:
        print(f"\norder 1: mean recovery {statistics.fmean(r1):.3f} over {len(r1)} plants")
    if r2:
        print(f"order 2: mean recovery {statistics.fmean(r2):.3f} over {len(r2)} plants")
    return 0


if __name__ == "__main__":
    sys.exit(main())
