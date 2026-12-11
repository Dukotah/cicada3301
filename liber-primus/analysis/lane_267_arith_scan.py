"""Lane 267: arithmetic-sequence streams for LP2, the totient idea generalised.

The AN END page's key is (prime - 1) mod 29, i.e. phi(q) at primes.  The natural
sibling streams keep that flavour but run over every n, or over another classical
arithmetic function, so this lane sweeps the LP2 pages with

  phi(n), sigma(n), tau(n), pi(n), mu(n), n^2, n^3, 2^n, Fibonacci, triangular

all reduced mod 29, from every start.  Scoring and the sweep are the validated
ones from lane 264 (lane 265 control: planted page recovered at z = 16.7 while
English scores -2.74 and noise -5.2).  Exit status 2 means some page turned
English and needs a human look.
"""
import json
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import lane_264_lp2_prime_scan as m264  # noqa: E402

N = 300_000
THRESHOLD = -3.5


def divisor_sieves(n):
    sigma = np.zeros(n + 1, dtype=np.int64)
    for d in range(1, n + 1):
        sigma[d::d] += d
    tau = np.zeros(n + 1, dtype=np.int64)
    for d in range(1, n + 1):
        tau[d::d] += 1
    return sigma, tau


def phi_sieve(n):
    phi = np.arange(n + 1, dtype=np.int64)
    for p in m264.primes(n):
        phi[p::p] -= phi[p::p] // p
    return phi


def streams(n):
    pr = m264.primes(n)
    sigma, tau = divisor_sieves(n)
    phi = phi_sieve(n)
    pic = np.zeros(n + 1, dtype=np.int64)
    pic[pr] = 1
    pic = np.cumsum(pic)
    mu = np.ones(n + 1, dtype=np.int64)
    for p in pr:
        mu[p::p] *= -1
        mu[p * p:: p * p] = 0
    idx = np.arange(n + 1, dtype=np.int64)
    fib = np.zeros(n + 1, dtype=np.int64)
    a, b = 0, 1
    for i in range(n + 1):
        fib[i] = a
        a, b = b, (a + b) % 29
    return {
        "phi": phi % 29,
        "sigma": sigma % 29,
        "tau": tau % 29,
        "pi_count": pic % 29,
        "mu": mu % 29,
        "square": (idx * idx) % 29,
        "cube": (idx * idx * idx) % 29,
        "pow2": np.array([pow(2, i, 29) for i in range(n + 1)]),
        "fib": fib,
        "triangular": ((idx * (idx + 1)) // 2) % 29,
    }


def main():
    TAB = m264.bigram_table()
    S = streams(N)
    out = {"n": N, "threshold": THRESHOLD, "streams": list(S), "pages": {}}
    files = ["relikd_p15-22.txt", "relikd_p23-26.txt", "relikd_p27-32.txt",
             "relikd_p33-39.txt", "relikd_p40-53.txt", "relikd_p54-55.txt"]
    for f in files:
        c = np.array(m264.runes(os.path.join(m264.LP, "data/sources", f)), dtype=np.int32)
        if len(c) < 60:
            continue
        best = []
        for name, st in S.items():
            K = st.astype(np.int32)
            for sign in (-1, 1):
                res, mu, sd = m264.sweep(c, K, sign, TAB, head=320, keep=60)
                s0, o0, z0 = res[0]
                best.append({"stream": name, "sign": sign, "start": o0, "start_z": round(z0, 2),
                             "score": round(s0, 4),
                             "text": "".join(m264.STD[x] for x in (c + sign * K[o0:o0 + len(c)]) % 29)[:50]})
        best.sort(key=lambda r: -r["score"])
        out["pages"][f] = {"runes": int(len(c)), "top": best[:4], "hit": best[0]["score"] > THRESHOLD}
    hits = [f for f, r in out["pages"].items() if r["hit"]]
    out["pages_with_english"] = hits
    print(json.dumps(out, ensure_ascii=False, indent=1))
    with open(os.path.join(m264.LP, "analysis/lane_267_arith_scan.json"), "w", encoding="utf-8") as fh:
        json.dump(out, fh, ensure_ascii=False, indent=1)
    return 0 if not hits else 2


if __name__ == "__main__":
    sys.exit(main())
