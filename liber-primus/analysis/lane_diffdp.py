"""Lane 35 — a skip-aware DP scored by the difference chain.

Lane 34 showed the project's beam is blind under V-TWOLAYER for a reason that is one level
below the statistic: it chooses paths by the English quadgram score of the recovered text, and
under a shift layer the recovered text is English + delta, i.e. noise to that scorer. Lane 34b
validated the replacement objective: the difference chain, which cancels the layer exactly
(p_i - p_{i-1} has no s in it) while still seeing the language.

This lane puts that objective inside the search instead of after it.

Construction decoded: strict-filter keyskip, values mod 29, optional second additive shift.

    encoder:  A_i = (p_i + K[j_i]) mod 29,  A_i != A_{i-1},  j advances by 1 plus skips
              C_i = (A_i + s_i) mod 29,     s jumps with probability Q2
    decoder:  A'_i = (C_i - K[j_i]) mod 29 = (p_i + s_i) mod 29

Within a constant-shift segment, A'_i - A'_{i-1} = p_i - p_{i-1} exactly. So the objective

    sum_i  log P_english( (A'_i - A'_{i-1}) mod 29 )

is unchanged by the layer and only mildly corrupted where the layer jumps (Q2 of positions).
The unknown pointer is handled by dynamic programming over the accumulated skip count
`sk = j - i`, which is monotone and bounded, so the state space is (position, sk) rather than
(position, key index). A soft penalty enforces the strict filter's A_i != A_{i-1}.

Usage: py -3 lane_diffdp.py plants      # KEYSKIP and V-TWOLAYER plants vs wrong keys
       py -3 lane_diffdp.py lp2         # the corpus, real ladders vs matched null
"""
import os
import random
import statistics
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import lane_continuous2 as lc          # noqa: E402
import lane_twolayer as L33            # noqa: E402
import lane_diffchain as DC           # noqa: E402
import lane_twolayer_sweep as SW      # noqa: E402

N = 29
SMAX = 80                  # max accumulated skips: 80 in 12956 is 6x the 3.5 % filter rate
MAXSTEP = 3                 # extra key symbols consumed per rune (skips)


def logdiff_model(order=0, alpha=0.5):
    """Log-probabilities of the difference chain, trained on English rune streams."""
    eng = L33.english(60000, off=200000)
    if order == 0:
        hist = [0] * N
        for i in range(1, len(eng)):
            hist[(eng[i] - eng[i - 1]) % N] += 1
        tot = sum(hist)
        return [__import__("math").log((c + alpha) / (tot + alpha * N)) for c in hist]
    return None


def decode_dp(C, K, logp, smax=SMAX, maxskip=MAXSTEP, pen=0.0):
    """Best path under the difference-chain objective, subject to the strict filter.

    The filter constraint is what makes this work, and it had to be put on the right object.
    The encoder skips key symbols `while (p + K[j]) % N == previous cipher symbol`, so for a
    candidate transition the decoder can test exactly that: every *intermediate* key index
    between the previous pointer and the current one must reproduce the previous cipher
    symbol.  Constraining the decoded neighbours instead (A_i != A_{i-1}) is not the same
    condition and leaves the skip decisions free, which is what let the objective run away.

    Index bookkeeping, which took two attempts: with state `sk = j - i`, one position always
    consumes one key symbol, so `sk` grows by exactly the number of skips and the predecessor
    of `sk` after `s` skips is `sk - s` (not `sk - s - 1`).  With the wrong constant most
    transitions are unreachable, the table empties, and the reconstructed path is garbage.
    """
    n = len(C)
    smax = min(smax, max(0, len(K) - n))
    pb = [0.0] * (smax + 1)
    back = [[-1] * (smax + 1) for _ in range(n)]
    ap = [[0] * (smax + 1) for _ in range(n)]
    for sk in range(smax + 1):
        ap[0][sk] = (C[0] - K[sk]) % N
    pa = [ap[0][sk] for sk in range(smax + 1)]

    for i in range(1, n):
        cur = [None] * (smax + 1)
        ca = [0] * (smax + 1)
        for sk in range(smax + 1):
            a = (C[i] - K[i + sk]) % N
            ca[sk] = a
            bv, bp = None, -1
            for s in range(maxskip + 1):
                psk = sk - s
                if psk < 0 or psk > smax or pb[psk] is None:
                    continue
                ok = True
                for jj in range(i + psk, i + psk + s):
                    if (a + K[jj]) % N != C[i - 1]:
                        ok = False
                        break
                if not ok:
                    continue
                v = pb[psk] + logp[(a - pa[psk]) % N] + (pen if s > 0 else 0.0)
                if bv is None or v > bv:
                    bv, bp = v, psk
            cur[sk], back[i][sk] = bv, bp
        pb, pa = cur, ca
        ap[i] = ca

    end = max(range(smax + 1), key=lambda s: (pb[s] if pb[s] is not None else -1e18))
    if pb[end] is None:
        return None, None, None
    path = [0] * n
    sk = end
    for i in range(n - 1, -1, -1):
        path[i] = sk
        if i > 0:
            sk = back[i][sk]
    stream = [ap[i][path[i]] for i in range(n)]
    return stream, pb[end], path


def decode_chunked(C, K, logp, chunk=2000, smax=120, maxskip=MAXSTEP):
    """Decode in chunks with a free pointer offset at each chunk start.

    Needed on the corpus: at 12 956 runes the strict filter consumes ~450 key symbols, so a
    global `smax` of 80 cannot represent the truth and the DP simply fails.  Restarting per
    chunk costs one constant per chunk, which the difference chain does not see anyway.
    """
    out, ptr = [], 0
    for g in range(0, len(C), chunk):
        cw = C[g:g + chunk]
        kw = K[ptr:ptr + len(cw) + smax + 4]
        if len(kw) < len(cw) + 4:
            kw = K[:len(cw) + smax + 4]
        st, _, _ = decode_dp(cw, kw, logp, smax=smax, maxskip=maxskip)
        if st is None:
            return None
        out.extend(st)
        ptr += len(cw) + (smax // 3)      # carry a rough pointer, the DP resyncs anyway
    return out


def recovery_by_window(stream, truth, w=40):
    """Fraction of runes recovered if each window may pick its own constant.

    Under V-TWOLAYER the plaintext is fixed only up to one constant *per segment*, so a
    single global constant understates what is recoverable.  Windows of 40 with a free
    constant each is the honest upper bound for a segment length of that order.
    """
    hits = tot = 0
    for g in range(0, min(len(stream), len(truth)) - w + 1, w):
        a = stream[g:g + w]
        b = truth[g:g + w]
        best = max(sum(1 for x, y in zip(a, b) if (x + d) % N == y) for d in range(N))
        hits += best
        tot += w
    return hits / max(1, tot)


def best_constant(stream, truth):
    """Recovery of `truth` from `stream` up to one global constant (the layer's own ambiguity)."""
    if len(stream) != len(truth):
        return 0.0, 0
    best = (0, 0)
    for d in range(N):
        hits = sum(1 for a, b in zip(stream, truth) if (a + d) % N == b)
        if hits > best[0]:
            best = (hits, d)
    return best[0] / max(1, len(truth)), best[1]


def plants():
    logp = logdiff_model(0)
    ord2 = DC.fit_chain(L33.english(60000, off=200000), 2)
    n = 1200
    rng = random.Random("lane35|plants")
    P = L33.english(n, off=rng.randrange(0, 100000))
    K = dict(SW.ladders(8 * n))["totient_prime"]

    print(f"plants: {n} runes, DP over accumulated skips, order-0 difference objective")

    def scored(C, K, truth):
        stream, _, _ = decode_dp(C, K, logp)
        return ord2(stream), best_constant(stream, truth)

    print(f"{'arm':>22} {'recovery':>9} {'delta':>6} {'chain':>8} "
          f"{'null chain':>12} {'z':>7}")
    for q2, label in ((0.0, "KEYSKIP"), (0.02, "V-TWOLAYER Q2=0.02"),
                      (0.05, "V-TWOLAYER Q2=0.05"), (0.186, "V-TWOLAYER Q2=0.186")):
        if q2 == 0.0:
            C, _ = L33.strict_encode(P, K)
        else:
            C, _, _ = L33.plant(P, K, q2, rng)
        sc, (rec, d) = scored(C, K, P)
        nulls = []
        for _ in range(6):
            W = [rng.randrange(N) for _ in range(8 * n)]
            nulls.append(scored(C, W, P)[0])
        mu, sd = statistics.fmean(nulls), statistics.pstdev(nulls)
        z = (sc - mu) / sd if sd > 0 else float("nan")
        print(f"{label:>22} {rec:9.3f} {d:6d} {sc:8.4f} {mu:8.4f}+-{sd:.3f} {z:+7.2f}")

    U = [rng.randrange(N) for _ in range(n)]
    U = [rng.randrange(N) for _ in range(n)]
    CU, _ = L33.strict_encode(U, K)
    stream, sc, _ = decode_dp(CU, K, logp)
    print(f"{'uniform plaintext':>22} {best_constant(stream, U)[0]:9.3f}       "
          f"{ord2(stream):8.4f}         <- control, must not separate")
    return 0


def lp2():
    logp = logdiff_model(0)
    ord2 = DC.fit_chain(L33.english(60000, off=200000), 2)
    seq = [r for pg in lc.pages_unsolved() for r in pg]
    n = len(seq)
    print(f"corpus {n} runes")

    arm_scores = {}
    rng = random.Random("lane35|lp2")
    null = []
    for _ in range(8):
        W = [rng.randrange(N) for _ in range(8 * n)]
        stream = decode_chunked(seq, W, logp)
        null.append(ord2(stream))
    mu, sd = statistics.fmean(null), statistics.pstdev(null)
    print(f"null (8 random keys): {mu:.4f} +- {sd:.4f}")

    for name, K in SW.ladders(8 * n):
        stream = decode_chunked(seq, K, logp)
        sc = ord2(stream)
        z = (sc - mu) / sd if sd > 0 else float("nan")
        arm_scores[name] = (sc, z)
        print(f"{name:>16}  chain score {sc:8.4f}   z {z:+6.2f}")
    best = max(arm_scores.items(), key=lambda kv: kv[1][1])
    print(f"\nbest: {best[0]} z = {best[1][1]:+.2f}")
    return 0


def power_full():
    """Power at the corpus's own length - the only comparison that licenses the corpus null."""
    logp = logdiff_model(0)
    ord2 = DC.fit_chain(L33.english(60000, off=200000), 2)
    n = 12956
    rng = random.Random("lane35|powerfull")
    P = L33.english(n, off=rng.randrange(0, 20000))
    K = dict(SW.ladders(8 * n))["totient_prime"]
    print(f"power at n = {n}")
    print(f"{'arm':>22} {'rec/win':>9} {'rec/global':>10} {'chain':>8} {'null chain':>13} {'z':>7}")
    for q2, label in ((0.0, "KEYSKIP"), (0.02, "V-TWOLAYER Q2=0.02"),
                      (0.05, "V-TWOLAYER Q2=0.05"), (0.186, "V-TWOLAYER Q2=0.186")):
        if q2 == 0.0:
            C, _ = L33.strict_encode(P, K)
        else:
            C, _, _ = L33.plant(P, K, q2, rng)
        stream = decode_chunked(C, K, logp)
        sc = ord2(stream)
        rec = recovery_by_window(stream, P)
        recg = best_constant(stream, P)[0]
        nulls = []
        for _ in range(6):
            W = [rng.randrange(N) for _ in range(8 * n)]
            nulls.append(ord2(decode_chunked(C, W, logp)))
        mu, sd = statistics.fmean(nulls), statistics.pstdev(nulls)
        z = (sc - mu) / sd if sd > 0 else float("nan")
        print(f"{label:>22} {rec:9.3f} {recg:10.3f} {sc:8.4f} {mu:8.4f}+-{sd:.4f} {z:+7.2f}")

    U = [rng.randrange(N) for _ in range(n)]
    CU, _ = L33.strict_encode(U, K)
    stream = decode_chunked(CU, K, logp)
    print(f"{'uniform plaintext':>22} {recovery_by_window(stream, U):9.3f} "
          f"{ord2(stream):8.4f}         <- control, must not separate")
    return 0


def main():
    mode = sys.argv[1] if len(sys.argv) > 1 else "plants"
    if mode == "plants":
        return plants()
    if mode == "powerfull":
        return power_full()
    return lp2()


if __name__ == "__main__":
    sys.exit(main())
