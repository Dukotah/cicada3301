"""Lane 54 — V-TWOLAYER with a trigram: the information the shift trajectory needs, actually supplied.

Lane 48 answered c11's open question arithmetically rather than by decoding: the shift trajectory carries
1.100 nats per rune (264 nats over 240 runes), the bigram supplies 0.886 (213 nats, a deficit of 51), the
trigram supplies 1.367 (328 nats, a surplus of 64).  Behind those numbers sit two measurements: lane 33's
ceiling of 0.772 positional recovery when the shift is handed to the decoder, and lane 48's 0.251 when it is
marginalised under a bigram.  A trigram decoder should land near the ceiling, and this lane builds it.

The state has to carry one more thing than lane 48's `(drift, shift)`.  The trigram term at position i needs
`p_i`, `p_{i-1}`, `p_{i-2}`, and the last of those sits at the drift *before* the previous step:

    p_i     = (C[i]   - K[i + sk]                - s_i)   mod 29
    p_{i-1} = (C[i-1] - K[i-1 + sk - k]          - s_{i-1}) mod 29
    p_{i-2} = (C[i-2] - K[i-2 + sk - k - k_prev] - s_{i-2}) mod 29

so the state is `(sk, k_prev, s_i, s_{i-1})` — the last step's skip count and the shift's one-step history.
That is 25 x 4 x 29 x 29 states at the drift window used here, small enough to keep the full backpointer
table in memory (50 MB), which is why the beam is not needed.

Two things are stated rather than hidden: the language model is a plain trigram with add-0.5 smoothing on the
plaintext (not on the differences), and the filter enters as hard `(C, K)` conditions exactly as in lane 48 —
the skipped key symbols must reproduce the *pre-shift* symbol A[i-1] = C[i-1] - s_{i-1}, which is checkable
inside the transition because both shifts are in the state.

Usage: py -3 lane_twolayer_trigram.py plants [n] [nplants] | corpus [n] [nnull]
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
import lane_vdelete_markov as VD       # noqa: E402
import lane_twolayer_markov as TL      # noqa: E402

N = 29
Q2 = TL.Q2
SUPP = TL.SUPP
MAXSKIP = 3
NS = MAXSKIP + 1
BIG = -1e9


def models(n=400000):
    """Trigram on plaintext, bigram for the initialisation, from one English stream."""
    rng = random.Random("lane54|train")
    train = VD.english_plain(n, rng)
    tri = np.zeros((N, N, N))
    bi = np.zeros((N, N))
    for t in range(len(train) - 2):
        tri[train[t], train[t + 1], train[t + 2]] += 1.0
        bi[train[t], train[t + 1]] += 1.0
    alpha = 0.5
    L2 = np.log((bi + alpha) / (bi + alpha).sum(axis=1, keepdims=True))
    L3 = np.zeros((N, N, N))
    for a in range(N):
        for b in range(N):
            row = tri[a, b] + alpha
            L3[a, b] = np.log(row / row.sum())
    return L2, L3


def decode(C, K, L2, L3, smax=24, q2=Q2, supp=SUPP, maxskip=MAXSKIP):
    """Exact Viterbi over (drift, last skip count, previous shift, current shift).

    Layout of the value table is `A[sk, k, sp, s]` where `k` is the number of skips in the step that
    produced this position, `sp = s_{i-1}` and `s = s_i`.  The trigram term needs `s_{i-2}`, which the
    source state carries as its own `s` axis, so the transition reads `A[sk-k, k', s2, sp]` — the source's
    current shift is the destination's previous shift, which is what makes the block a gather and not a max.
    """
    n = len(C)
    NSk = maxskip + 1
    Ca = np.array(C, dtype=np.int64)
    Karr = np.array(K, dtype=np.int64)
    Kln = len(Karr)
    stay = math.log(1.0 - q2)
    jump = math.log(q2 / (N - 1))
    trans = np.where(np.arange(N)[:, None] == np.arange(N)[None, :], stay, jump)   # [sp, s]
    logs = math.log(max(supp, 1e-12))
    lognf = math.log(max(1.0 - supp, 1e-12))
    ar = np.arange(N)

    def kk(i, sk):
        idx = i + sk
        if idx < 0 or idx >= Kln:
            return 0, False
        return int(Karr[idx]), True

    def ptab(i, ku=0):
        """p(s, sk) = (C[i] - K[i+sk] - s) mod 29 -> (smax+1, N); feasibility per drift included."""
        out = np.zeros((smax + 1, N), dtype=np.int64)
        ok = np.zeros(smax + 1, dtype=bool)
        Cs = Ca[i] if ku == 0 else Ca[i]
        for si in range(smax + 1):
            kv, good = kk(i, si)
            if good:
                out[si] = (Cs - kv - ar) % N
                ok[si] = True
        return out, ok

    A = np.full((smax + 1, NSk, N, N), BIG)             # [sk, k, sp, s]
    # ---- position 1: bigram term, free start
    for k in range(NSk):
        for sk in range(smax + 1):
            kv1, ok1 = kk(1, sk)
            kv0, ok0 = kk(0, sk - k)
            if not (ok1 and ok0):
                continue
            p1 = (Ca[1] - kv1 - ar) % N                  # over s
            p0 = (Ca[0] - kv0 - ar) % N                  # over sp
            A[sk, k] = L2[p0[:, None], p1[None, :]] + trans
    back = np.zeros((n, smax + 1, NSk, N, N), dtype=np.int16)

    for i in range(2, n):
        pc, okc = ptab(i)
        pp, okp = ptab(i - 1)
        p2, ok2 = ptab(i - 2)
        best = np.full((smax + 1, NSk, N, N), BIG)
        arg = np.zeros((smax + 1, NSk, N, N), dtype=np.int16)
        for k in range(NSk):
            for sk in range(k, smax + 1):
                if not (okc[sk] and okp[sk - k]):
                    continue
                if not np.isfinite(A[sk - k]).any():
                    continue
                # p_{i-2} for every (k', s2)
                a_idx = np.zeros((NSk, N), dtype=np.int64)
                ok_a = np.zeros((NSk, N), dtype=bool)
                for kp in range(NSk):
                    si2 = sk - k - kp
                    if si2 < 0 or not ok2[si2]:
                        continue
                    a_idx[kp] = p2[si2]
                    ok_a[kp] = True
                if not ok_a.any():
                    continue
                b_idx = pp[sk - k]                       # p_{i-1} over sp
                c_idx = pc[sk]                           # p_i over s
                term = L3[a_idx[:, :, None, None], b_idx[None, None, :, None],
                          c_idx[None, None, None, :]]
                term = term + trans[None, None, :, :]
                # ---- the filter runs on the pre-shift stream A = C - s
                Ac = (Ca[i] - ar) % N                    # A[i] over s
                Ap = (Ca[i - 1] - ar) % N                # A[i-1] over sp
                eq = Ac[None, :] == Ap[:, None]          # [sp, s]
                if k == 0:
                    term = term + np.where(eq, lognf, 0.0)[None, None, :, :]
                else:
                    hard = np.broadcast_to(~eq, (NSk, N, N, N)).copy()
                    for t in range(1, k + 1):
                        kvt, good = kk(i, sk - t)
                        if not good:
                            hard[:] = False
                            break
                        cond = ((c_idx + kvt) % N)[:, None] == Ap[None, :]      # (s, sp)
                        hard &= cond.T[None, None, :, :]
                    term = np.where(hard, term + k * logs, BIG)
                # source: A[sk-k, k', s2, sp]
                cand = A[sk - k][:, :, :, None] + term       # [k', s2 = sp_src, sp = s_src, s]
                cand = np.where(ok_a[:, :, None, None], cand, BIG)
                flat = cand.reshape(NSk * N, N, N)                              # [k'*N + s2, sp, s]
                jj = np.argmax(flat, axis=0)                                    # [sp, s]
                v = flat[jj, ar[:, None], ar[None, :]]
                m = v > best[sk, k]
                best[sk, k] = np.where(m, v, best[sk, k])
                arg[sk, k] = np.where(m, jj.astype(np.int16), arg[sk, k])
        A = best
        back[i] = arg

    sk, k, sp, s = np.unravel_index(int(np.argmax(A)), A.shape)
    if A[sk, k, sp, s] <= BIG / 2:
        return None, None, None
    sk, k, sp, s = int(sk), int(k), int(sp), int(s)
    path = [0] * n
    shifts = [0] * n
    for i in range(n - 1, 1, -1):
        path[i] = sk
        shifts[i] = s
        code = int(back[i, sk, k, sp, s])
        kp, s2 = divmod(code, N)
        sk -= k
        k = kp
        sp, s = s2, sp
    if n > 1:
        shifts[1], shifts[0] = s, sp
        path[1], path[0] = sk, sk - k
    out = [(int(Ca[i]) - int(Karr[min(i + path[i], Kln - 1)]) - shifts[i]) % N for i in range(n)]
    return out, path, shifts


def recovery(out, P):
    m = min(len(out), len(P))
    return sum(1 for a, b in zip(out[:m], P[:m]) if a == b) / max(1, m)


def plants(n=240, npl=4):
    L2, L3 = models()
    rng = random.Random("lane54")
    print(f"V-TWOLAYER with a trigram, {n} runes, Q2 = {Q2}; lane 48's bigram gave 0.251, lane 33's "
          f"given-shift ceiling is 0.772")
    rows = []
    for pi in range(npl):
        P = VD.english_plain(n, rng)
        K = [rng.randrange(N) for _ in range(8 * n)]
        C, used, trues = TL.enc_twolayer(P, K, seed=rng.getrandbits(32))
        out, path, shf = decode(C, K, L2, L3)
        if out is None:
            print(f"{pi:3d} no feasible path")
            continue
        d = {}
        for a, b in zip(shf, trues):
            d[(b - a) % N] = d.get((b - a) % N, 0) + 1
        c = max(d, key=d.get)
        sok = sum(1 for a, b in zip(shf, trues) if (b - a) % N == c) / len(shf)
        rec = recovery(out, P)
        rows.append(rec)
        print(f"{pi:3d} {sum(1 for k in range(1, len(trues)) if trues[k] != trues[k - 1]):5d} jumps "
              f"{rec:6.3f} recovery {sok:6.3f} shift")
    if rows:
        print(f"\nmean positional recovery {statistics.fmean(rows):.3f} over {len(rows)} plants")
    return 0


def main():
    mode = sys.argv[1] if len(sys.argv) > 1 else "plants"
    if mode == "corpus":
        print("corpus mode not wired yet: the readability denominator comes first")
        return 0
    n = int(sys.argv[2]) if len(sys.argv) > 2 else 240
    npl = int(sys.argv[3]) if len(sys.argv) > 3 else 4
    return plants(n, npl)


if __name__ == "__main__":
    sys.exit(main())
