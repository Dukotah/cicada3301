"""C24: how visible is glibc's lag-3/31 relation in the CIPHERTEXT, with and without the keyskip filter?

    python challenges/examples/c24_glibc_lag_distinguisher.py [--plants 40] [--seed 1]

glibc random() is r[i] = r[i-3] + r[i-31] (mod 2^32), output r >> 1, so the keystream obeys
k[i] - k[i-3] - k[i-31] (mod 29) in {0, 1, 21, 22} with probabilities ~ 3/8, 1/8, 3/8, 1/8 (CHALLENGES.md C24).
On the cipher c = p + k, d[i] = c[i] - c[i-3] - c[i-31] = e[i] + q[i], with e the same combination of plaintext
runes and q the key's 4-point law. Under a uniform key d is uniform whatever the plaintext. So the LLR
    S = sum_i log( (P_e * Q)(d[i]) / (1/29) )
with P_e measured on English (dev text, disjoint from the plants) is a ciphertext-only distinguisher.
The keyskip filter breaks the relation whenever a key skip falls between key indices j[i-31] and j[i]
(about 1 - (1 - 0.028)^31 ~ 58 % of positions), so it should blur the signal, not kill it.

Reported: z = (mean S - mean S_null) / sd(S_null) per condition, null = uniform (SHA-256) key with the same
filter, at 4,000 runes (tier 3's length) and 12,956 (LP2's length). Also the "oracle" version that is told the
skip pattern (aligns on key indices), which is the ceiling for any filter-aware statistic.
"""
import argparse
import math
import os
import random
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "c24"))
sys.path.insert(0, os.path.join(HERE, ".."))
import tierlib as T  # noqa: E402
import _heavy as H  # noqa: E402

N = 29
Q = np.zeros(N)
Q[0], Q[1], Q[21], Q[22] = 3 / 8, 1 / 8, 3 / 8, 1 / 8


def lagcomb(x):
    x = np.asarray(x, dtype=np.int64)
    return (x[31:] - x[28:-3] - x[:-31]) % N


def conv(pe, q):
    out = np.zeros(N)
    for a in range(N):
        out[(a + np.arange(N)) % N] += pe[a] * q
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--plants", type=int, default=40)
    ap.add_argument("--seed", type=int, default=1)
    a = ap.parse_args()
    rng = random.Random(a.seed)
    eng = H.english_stream()
    half = len(eng) // 2
    train, pool = eng[:half], eng[half:]
    pe = np.bincount(lagcomb(train), minlength=N) / (len(train) - 31)
    f = conv(pe, Q)
    llr = np.log(f * N)
    print(f"English e = p[i]-p[i-3]-p[i-31] law: max {pe.max():.4f}, min {pe.min():.4f} (uniform {1 / N:.4f}); "
          f"KL(P_e*Q || U) = {float((f * llr).sum()):.5f} nats/rune (the most any position can give)")

    def plant(n, keykind, filt):
        s = rng.randrange(0, len(pool) - n - 1)
        P = pool[s:s + n]
        if keykind == "glibc":
            K = T.keystream({"generator": "glibc.random", "words31": [rng.getrandbits(32) for _ in range(31)]},
                            T.key_budget(n))
        else:
            K = H.rand_key(rng, T.key_budget(n))
        if filt:
            C, _, used = T.encipher(P, K, rng.getrandbits(32))
        else:
            C, used = [(p + k) % N for p, k in zip(P, K)], list(range(n))
        S = float(llr[lagcomb(C)].sum())
        # oracle: told the key index of every printed rune, use only positions whose lags are exact in key space
        u = np.asarray(used)
        ok = (u[31:] - u[28:-3] == 3) & (u[31:] - u[:-31] == 31)
        So = float(llr[lagcomb(C)][ok].sum())
        return S, So, float(ok.mean())

    for n in (4000, 12956):
        res = {}
        for name, kk, filt in (("glibc, no filter", "glibc", False), ("glibc, keyskip EXACT_SUPP", "glibc", True),
                               ("uniform key, no filter (null)", "sha", False),
                               ("uniform key, keyskip (null)", "sha", True)):
            res[name] = np.array([plant(n, kk, filt) for _ in range(a.plants)])
        print(f"\n{n} runes, {a.plants} plants per row")
        for null_name, rows in (("uniform key, no filter (null)", ("glibc, no filter",)),
                                ("uniform key, keyskip (null)", ("glibc, keyskip EXACT_SUPP",))):
            nul = res[null_name]
            for col, lab in ((0, "blind S"), (1, "oracle S (skips told)")):
                mu, sd = nul[:, col].mean(), nul[:, col].std(ddof=1)
                thr = np.quantile(nul[:, col], 0.95)
                for r in rows:
                    x = res[r][:, col]
                    print(f"  {r:28s} {lab:22s} z = {(x.mean() - mu) / sd:6.2f}  "
                          f"(per-plant power at null 95%: {np.mean(x > thr):.2f}; "
                          f"exact-lag positions {res[r][:, 2].mean():.2f})")


if __name__ == "__main__":
    main()
