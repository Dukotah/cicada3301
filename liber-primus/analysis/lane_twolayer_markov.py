"""Lane 48 — V-TWOLAYER with the shift trajectory marginalised: c11's own open question.

`challenges/c11_alt_constructions.py` reports V-TWOLAYER but does not score it, and says why:

    "Strict-filtered keyskip cipher, then a second additive shift that jumps to a new value with
     probability 0.186 per rune.  The shift is NOT given.  Whether this is recoverable at all from
     240 runes is itself an open question; it is reported, not scored."

Lane 33 measured the *given-shift* ceiling: with the key and the pointer trajectory both handed to the
decoder, 0.491 of segments and 0.772 of runes are recoverable at Q2 = 0.186, and without them 0.186.  This
lane tries the missing middle: the key is given, the pointer and the shift trajectory are not, and both
are marginalised by a DP.  That is the question c11 actually asks.

Construction, verbatim from `enc_twolayer`:

    A = strict(P, K)                       # the KEYSKIP filter, on the pre-shift stream
    for a in A:  if rng.random() < Q2: s = (s + rng.randrange(1, N)) % N;  emit (a + s) % N

So `C[i] = (p_i + K[j_i] + s_i) mod 29`, with `s` a Markov chain that stays with probability `1 - Q2` and
otherwise jumps to one of the 28 other values uniformly.

State: `(sk, s)` — the key drift and the current shift.  The drift moves by 0..MAXSKIP per printed rune
(the filter) and the shift jumps or stays, so a transition is a pair `(k, s_prev -> s)` and the language
term couples them through `p_{i-1} = (C[i-1] - K[i-1+sk-k] - s_prev) mod 29`.  The inner max is therefore
over `s_prev`, a 29x29 block per drift state, which is why this needs the bigram rather than the trigram:
the trigram would add a third coupled index and a 29-fold larger block.

Two approximations are stated rather than hidden: the language model is order 1 here, and the filter
enters as the prior `supp` per skip rather than as the hard `(C, K)` conditions that lane 47 exploited —
those conditions involve the *pre-shift* symbols, so they couple `s` and `s_prev` in a second place.

Usage: py -3 lane_twolayer_markov.py plants [n] | ceiling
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
import lane_vdelete_markov as VD       # noqa: E402
import lane_keyskip_markov as KS       # noqa: E402

N = 29
Q2 = 0.186
SUPP = 0.83
MAXSKIP = 3
BIG = -1e9


def enc_twolayer(P, K, q2=Q2, supp=SUPP, seed=3301):
    """Verbatim from c11: strict filter, then a second additive shift with jump probability q2."""
    rng = random.Random(seed)
    A, used, j, a_prev = [], [], 0, None
    for p in P:
        while True:
            a = (p + K[j]) % N
            if a_prev is not None and a == a_prev and rng.random() < supp:
                j += 1
                continue
            break
        A.append(a)
        used.append(j)
        j += 1
        a_prev = a
    s, C, shifts = rng.randrange(N), [], []
    for a in A:
        if rng.random() < q2:
            s = (s + rng.randrange(1, N)) % N
        C.append((a + s) % N)
        shifts.append(s)
    return C, used, shifts


def bigram(train, nal=N, alpha=0.5):
    Cnt = np.zeros((nal, nal))
    for t in range(len(train) - 1):
        Cnt[train[t], train[t + 1]] += 1.0
    T = Cnt + alpha
    T /= T.sum(axis=1, keepdims=True)
    return np.log(T)


def decode(C, K, logP, q2=Q2, supp=SUPP, maxskip=MAXSKIP, smax=64):
    """DP over (key drift, shift).  Returns (plaintext, path, shifts)."""
    n = len(C)
    Ca = np.array(C, dtype=np.int64)
    Karr = np.array(K, dtype=np.int64)
    Kln = len(Karr)
    NS = maxskip + 1
    logsupp = math.log(supp)
    stay = math.log(1.0 - q2)
    jump = math.log(q2 / (N - 1))

    # A[sk, s] = best score ending at position i with drift sk and shift s
    A = np.full((smax + 1, N), BIG)
    A[:, :] = 0.0                      # free start: any drift, any shift, at position 0
    backk = np.zeros((n, smax + 1, N), dtype=np.int8)
    backs = np.zeros((n, smax + 1, N), dtype=np.int8)

    def prow(i):
        """p[i, sk] = (C[i] - K[i+sk] - s) mod 29, for every shift s -> shape (smax+1, N)."""
        kk = np.zeros(smax + 1, dtype=np.int64)
        m = min(smax + 1, max(0, Kln - i))
        if m > 0:
            kk[:m] = Karr[i:i + m]
        base = (Ca[i] - kk) % N
        out = (base[:, None] - np.arange(N)[None, :]) % N
        ok = np.zeros((smax + 1, N), dtype=bool)
        ok[:m, :] = True
        return out, ok

    P_prev = None
    for i in range(1, n):
        pcur, okcur = prow(i)
        pprev, okprev = prow(i - 1)
        best = np.full((smax + 1, N), BIG)
        argk = np.zeros((smax + 1, N), dtype=np.int8)
        args = np.zeros((smax + 1, N), dtype=np.int8)
        for k in range(NS):
            if k > smax:
                break
            src = np.full((smax + 1, N), BIG)          # src[sk', sp] = A[sk'-k, sp]
            src[k:, :] = A[:smax + 1 - k, :]
            sp_prev = np.full((smax + 1, N), 0, dtype=np.int64)
            sp_prev[k:, :] = pprev[:smax + 1 - k, :]   # p_{i-1} at the source
            # term over (s_prev, s): language model + shift transition
            term = logP[sp_prev[:, :, None], pcur[:, None, :]]      # (S, N_prev, N_cur)
            trans = np.where(np.arange(N)[:, None] == np.arange(N)[None, :], stay, jump)
            term = term + trans[None, :, :]
            # The filter runs on the PRE-SHIFT stream A, so its conditions are still checkable here:
            # A[i] = C[i] - s_i and A[i-1] = C[i-1] - s_prev, both known in the transition.
            A_cur = (Ca[i] - np.arange(N)) % N                       # (N_cur,)
            A_prev = (Ca[i - 1] - np.arange(N)) % N                  # (N_prev,)
            eq = A_cur[None, :] == A_prev[:, None]                   # (N_prev, N_cur)
            if k == 0:
                # the coin may fail (probability 1 - supp) and accept the repeat
                term = term + np.where(eq, math.log(1.0 - supp), 0.0)[None, :, :]
            else:
                # a skip fired, so the printed symbol differs from the previous one and every
                # skipped key symbol must have reproduced A[i-1].
                #
                # This block was wrong until lane 54: it computed p_i with the *skipped* key symbol
                # substituted, `pi = (C[i] - K[i+sk-t] - s)`, so `pi + kv` collapsed to `C[i] - s =
                # A[i]` and the condition became `A[i] == A[i-1]`, i.e. exactly `eq` — while the base
                # mask is `~eq`.  The conjunction was empty, every skip scored BIG, and the drift
                # could never advance: measured 0.629 recovery with `supp = 0` (no skip possible) and
                # 0.121 with `supp = 0.83`, at a maximum decoded drift of 1 against 10 true skips.
                # The lane 48 number (0.251) is superseded by lanes 54-55 (0.789 at 240 runes).
                hard = np.broadcast_to(~eq, (smax + 1, N, N))
                for t in range(1, k + 1):
                    idx = i + np.arange(smax + 1) - t
                    kv = np.zeros(smax + 1, dtype=np.int64)
                    good = idx >= 0
                    kv[good] = Karr[np.minimum(idx[good], Kln - 1)]
                    # p_i at (sk, s) is already `pcur`; the skipped symbol needs
                    # (p_i + K[i+sk-t]) mod N == A[i-1]
                    cond = ((pcur[:, None, :] + kv[:, None, None]) % N
                            == A_prev[None, :, None])                            # (S, N_prev, N_cur)
                    hard = hard & cond
                term = term + k * logsupp
                term = np.where(hard, term, BIG)
            cand = src[:, :, None] + term
            j = np.argmax(cand, axis=1)
            v = cand[np.arange(smax + 1)[:, None], j, np.arange(N)[None, :]]
            m = v > best
            best = np.where(m, v, best)
            argk = np.where(m, k, argk)
            args = np.where(m, j.astype(np.int8), args)
        A = np.where(okcur, best, BIG)
        backk[i] = argk
        backs[i] = args
    sk_end, s_end = np.unravel_index(int(np.argmax(A)), A.shape)
    if A[sk_end, s_end] <= BIG / 2:
        return None, None, None
    sk, s = int(sk_end), int(s_end)
    path = [0] * n
    shifts = [0] * n
    for i in range(n - 1, -1, -1):
        path[i] = sk
        shifts[i] = s
        if i > 0:
            k = int(backk[i][sk, s])
            sp = int(backs[i][sk, s])
            sk -= k
            s = sp
            if sk < 0:
                sk = 0
    out = [(int(Ca[i]) - int(Karr[i + path[i]]) - shifts[i]) % N for i in range(n)]
    return out, path, shifts


def recovery(out, P):
    m = min(len(out), len(P))
    return sum(1 for a, b in zip(out[:m], P[:m]) if a == b) / max(1, m)


def plants(n=240, npl=8):
    rng = random.Random("lane48|train")
    logP = bigram(VD.english_plain(400000, rng))
    rng = random.Random("lane48")
    print(f"V-TWOLAYER plants of {n} runes, Q2 = {Q2}")
    print(f"lane 33: 0.186 without key or pointer; 0.772 of runes with the shift given")
    print(f"{'plant':>5} {'skips':>6} {'jumps':>6} {'pos':>6} {'shift ok':>9}")
    rows, sh = [], []
    for pi in range(npl):
        P = VD.english_plain(n, rng)
        K = [rng.randrange(N) for _ in range(8 * n)]
        C, used, trues = enc_twolayer(P, K, seed=rng.getrandbits(32))
        out, path, shf = decode(C, K, logP, smax=64)
        if out is None:
            print(f"{pi:5d} decode failed")
            continue
        # the shift is only defined up to the initial value, so compare after aligning on the mode
        d = {}
        for a, b in zip(shf, trues):
            d[(b - a) % N] = d.get((b - a) % N, 0) + 1
        c = max(d, key=d.get)
        sok = sum(1 for a, b in zip(shf, trues) if (b - a) % N == c) / len(shf)
        rec = recovery(out, P)
        rows.append(rec)
        sh.append(sok)
        print(f"{pi:5d} {sum(1 for k in range(1, len(used)) if used[k] - used[k - 1] > 1):6d} "
              f"{sum(1 for k in range(1, len(trues)) if trues[k] != trues[k - 1]):6d} "
              f"{rec:6.3f} {sok:9.3f}")
    if rows:
        print(f"\nmean positional recovery {statistics.fmean(rows):.3f}, "
              f"shift trajectory recovered {statistics.fmean(sh):.3f}")
    return 0


def main():
    if (sys.argv[1] if len(sys.argv) > 1 else "") == "ceiling":
        print("lane 33 measured the given-shift ceiling: 0.772 of runes, 0.491 of segments")
        return 0
    return plants(int(sys.argv[1]) if len(sys.argv) > 1 else 240)


if __name__ == "__main__":
    sys.exit(main())
