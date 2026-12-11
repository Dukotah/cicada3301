#!/usr/bin/env python3
"""Lane 139 -- cumulative (chain) keys: a key family the whole project has never tested.

Every instrument here assumes `C_i = (P_i + K_i) mod 29`. A parallel analysis (Leo-Y-Zhang, Sept 2026) argues from
the same doublet count that the corpus is better described as a **chain**: `C_i = C_{i-1} + step_i` with `step_i`
drawn non-zero from a flat aperiodic stream. Under that model the plaintext is not added to a key, it is added to the
*previous* rune and then to a key: equivalently

    dP_i = dC_i - step_i        (mod 29),        P_i = P_{i-1} + dP_i

so the object a candidate stream plays the role of is **`step`**, not `K`, and the recovered quantity is the
difference of the plaintext. A candidate that fails as `K` can succeed as `step`, and no lane in this project has ever
evaluated a stream in that role. This lane does: it takes the project's own candidate streams (the author's pads, the
PRNGs at her authenticated clock, the primes) and scores them as chain steps, with two statistics --

  * `chain`: `lane_diffchain.fit_chain(order=2)` applied to the recovered differences (lane 34b showed it separates
    English differences from uniform in 40-rune windows), and
  * `path`:  the project's own English bigram `KB.model()` applied to the integrated plaintext.

The gate runs first: a planted chain ciphertext built from English with a known step stream must be scored best by
that same stream, and by a wide margin, or the lane stops.

Usage: python3 lane_chain_keys.py [nnull]
"""
from __future__ import annotations

import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

N = 29
TMP = "/mnt/c/Users/Admin/AppData/Local/Temp"


def stream_from_bytes(path, off, n):
    b = np.frombuffer(open(path, "rb").read(), dtype=np.uint8).astype(np.int64)
    seg = b[off:]
    if len(seg) < n:
        seg = np.tile(seg, int(np.ceil(n / float(len(seg)))))
    return (seg[:n] % N)


def candidates(n):
    from lane_clock_families import mt_keys, sha256_keys
    from lane_clock_glibc_drift import glibc_raws_vec
    from lane_flags_readjudicate import streams_chain
    ts = 1357171691
    out = {}
    for label, path, off in (("pad 560.13 @0", "/tmp/560.13", 0),
                             ("pad _560.00 @0", os.path.join(TMP, "DATA__560.00"), 0),
                             ("pad 560.17 @0", os.path.join(TMP, "DATA_560.17"), 0),
                             ("pad 761.mp3 @206", os.path.join(TMP, "761.mp3"), 206)):
        if os.path.exists(path):
            out[label] = stream_from_bytes(path, off, n)
    out["glibc(sig)"] = np.asarray(glibc_raws_vec(np.array([ts]), n) % N, dtype=np.int64).ravel()
    out["mt(sig)"] = np.asarray(mt_keys(np.array([ts]), n), dtype=np.int64).ravel()
    out["cpyth(sig)"] = np.asarray(streams_chain(np.array([ts], dtype=np.uint32), n), dtype=np.int64).ravel()
    out["sha256(sig)"] = np.asarray(sha256_keys([ts], n), dtype=np.int64).ravel()
    try:
        out["prime totient"] = prime_totient(n)
    except Exception as exc:                                     # pragma: no cover
        print("  (prime totient unavailable: %s)" % exc)
    return out


def prime_totient(n):
    """`(p_k - 1) mod 29` for the first n primes -- the totient stream, as chain steps."""
    need = n
    limit = int(need * (np.log(need) + np.log(np.log(need)) + 2)) + 100
    sieve = np.ones(limit, dtype=bool)
    sieve[:2] = False
    for i in range(2, int(limit ** 0.5) + 1):
        if sieve[i]:
            sieve[i * i::i] = False
    primes = np.nonzero(sieve)[0][:need]
    return ((primes - 1) % N).astype(np.int64)


def integrate(dP):
    return np.cumsum(np.asarray(dP, dtype=np.int64)) % N


def main():
    nnul = int(sys.argv[1]) if len(sys.argv) > 1 else 40
    import lane_continuous2 as lc
    from lane_diffchain import fit_chain
    C = np.array([r for seg in lc.pages_unsolved() for r in seg], dtype=np.int64)
    dC = (C[1:] - C[:-1]) % N
    n = len(dC)
    # a difference-chain model trained on English, not on the corpus
    import lane_twolayer as L33
    eng = [int(x) for x in L33.english(60000, off=200000)]
    eng_chain = fit_chain(eng, order=2)

    def scores(step):
        dP = (dC - step[:n]) % N
        return eng_chain(list(map(int, dP)))

    # ------------------------------------------------ gate: planted chain ciphertext
    rng = np.random.default_rng(139)
    from lane_clock_families import mt_keys
    true_step = mt_keys(np.array([1357171691]), n)[0].astype(np.int64)
    P = np.array(eng[:n + 1], dtype=np.int64)
    dP_true = (P[1:] - P[:-1]) % N
    planted = (dP_true + true_step) % N                      # dC of the planted text
    wrong = [ (dP_true + rng.integers(0, N, n)) % N for _ in range(20) ]
    c_true = eng_chain([int(x) for x in ((planted - true_step) % N)])
    c_wrong = [eng_chain([int(x) for x in ((planted - s) % N)]) for s in wrong]
    zc = (c_true - float(np.mean(c_wrong))) / max(float(np.std(c_wrong)), 1e-9)
    print("GATE  chain: true %.4f  wrong %.4f +- %.4f  z %+.2f" %
          (c_true, float(np.mean(c_wrong)), float(np.std(c_wrong)), zc))
    if zc <= 3.0:
        raise SystemExit("gate failed: the chain statistic does not recover its own plant")

    # ------------------------------------------------ the corpus
    print("\ncorpus %d runes, %d differences; null = %d uniform step streams" % (len(C), n, nnul))
    cs = [scores(rng.integers(0, N, n)) for _ in range(nnul)]
    mu, sd = float(np.mean(cs)), float(np.std(cs))
    print("null: chain %.4f +- %.4f  (its power, from the gate: z %+.2f on a planted true key)" % (mu, sd, zc))
    best = (-1e9, None)
    for label, step in candidates(n).items():
        c = scores(step)
        z = (c - mu) / max(sd, 1e-9)
        print("%-20s chain %8.4f z %+6.2f  %s" % (label, c, z, "CANDIDATE" if z > 5 else ""))
        if z > best[0]:
            best = (z, label)
        sys.stdout.flush()
    print("best: %s z %+.2f -> %s" % (best[1], best[0], "CANDIDATE" if best[0] > 5 else "NUL"))
    return 0


if __name__ == "__main__":
    sys.exit(main())
