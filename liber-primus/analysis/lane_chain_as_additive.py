#!/usr/bin/env python3
"""Lane 140 -- the chain (differential) cipher IS an additive cipher under a cumulative key, so the strong instrument
can test it -- and `cumsum(pad)` is a key family no lane has ever fed.

Lane 139 tried the chain model with a difference-chain statistic and found the statistic nearly powerless (best
in-sample separation z ~ +3.8).  The algebra says why that instrument was the wrong choice:

    chain:   dC_i = dP_i + s_i        =>  C_i = C_0 + sum(dP) + sum(s) = P_i + K_i,  K_i = cumsum(s)_i

so a chain cipher with step stream `s` is *exactly* the additive cipher with key `K = cumsum(s)`, up to a constant
offset.  The project's powerful instrument therefore already covers the chain family -- provided it is handed the
cumulative sums of the candidate streams.  Every pad/PRNG lane fed the streams themselves; none fed their running
sums, and a running sum of a uniform stream is a random walk, a completely different object (it is 1/f-like, not
white, and its distribution is far from uniform).

This lane does that: same DP, same `len(K)`, same style of null (cumsum of uniform streams), for every candidate the
pad and clock lanes used, plus the totient stream.  The `diff` transform is included as the mirror case (the key as
the *difference* of a candidate stream), because a project that adds keys may equally have differenced its pad.

Usage: python3 lane_chain_as_additive.py [n] [nnull]
"""
from __future__ import annotations

import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

N = 29
SUPP = 0.812884
TMP = "/mnt/c/Users/Admin/AppData/Local/Temp"


def from_bytes(path, off, n):
    b = np.frombuffer(open(path, "rb").read(), dtype=np.uint8).astype(np.int64)
    seg = b[off:]
    if len(seg) < n:
        seg = np.tile(seg, int(np.ceil(n / float(len(seg)))))
    return seg[:n] % N


def candidates(n):
    from lane_clock_families import mt_keys, sha256_keys
    from lane_clock_glibc_drift import glibc_raws_vec
    from lane_flags_readjudicate import streams_chain
    ts = 1357171691
    out = {}
    for label, path, off in (("pad 560.13", "/tmp/560.13", 0),
                             ("pad _560.00", os.path.join(TMP, "DATA__560.00"), 0),
                             ("pad 560.17", os.path.join(TMP, "DATA_560.17"), 0),
                             ("pad 761.mp3", os.path.join(TMP, "761.mp3"), 206),
                             ("pad interconnected", os.path.join(TMP, "interconnected.mp3"), 0)):
        if os.path.exists(path):
            out[label] = from_bytes(path, off, n)
    out["glibc(sig)"] = np.asarray(glibc_raws_vec(np.array([ts]), n) % N, dtype=np.int64).ravel()
    out["mt(sig)"] = np.asarray(mt_keys(np.array([ts]), n), dtype=np.int64).ravel()
    out["cpyth(sig)"] = np.asarray(streams_chain(np.array([ts], dtype=np.uint32), n), dtype=np.int64).ravel()
    out["sha256(sig)"] = np.asarray(sha256_keys([ts], n), dtype=np.int64).ravel()
    out["totient"] = totient(n)
    return out


def totient(n):
    limit = int(n * (np.log(n) + np.log(np.log(n)) + 2)) + 100
    sieve = np.ones(limit, dtype=bool)
    sieve[:2] = False
    for i in range(2, int(limit ** 0.5) + 1):
        if sieve[i]:
            sieve[i * i::i] = False
    primes = np.nonzero(sieve)[0][:n]
    return ((primes - 1) % N).astype(np.int64)


TRANSFORMS = {
    "id": lambda s: np.asarray(s, dtype=np.int64) % N,
    "cumsum": lambda s: np.cumsum(np.asarray(s, dtype=np.int64)) % N,
    "diff": lambda s: np.diff(np.asarray(s, dtype=np.int64), prepend=0) % N,
}


def main():
    n = int(sys.argv[1]) if len(sys.argv) > 1 else 3000
    nnul = int(sys.argv[2]) if len(sys.argv) > 2 else 16
    need = n + 1400
    from lane_drift_dp import score_drift
    import lane_keyspace_batch as KB
    import lane_continuous2 as lc
    L2 = KB.model()
    C = [r for pg in lc.pages_unsolved() for r in pg][:n]
    rng = np.random.default_rng(140)

    # gate: a chain ciphertext under the true step stream must be recovered by K = cumsum(step)
    steps = np.asarray(candidates(need)["mt(sig)"], dtype=np.int64)
    K_true = TRANSFORMS["cumsum"](steps)
    import lane_twolayer as L33
    P = np.asarray(L33.english(n, off=200000), dtype=np.int64)
    Cg = [(int(P[i]) + int(K_true[i])) % N for i in range(n)]
    plate = score_drift(Cg, K_true, L2, supp=SUPP)
    wrong = [score_drift(Cg, TRANSFORMS["cumsum"](rng.integers(0, N, need)), L2, supp=SUPP)
             for _ in range(6)]
    print("GATE  planted chain, cumulative key: true %.4f  wrong %.4f +- %.4f  (margin %+0.4f)"
          % (plate, float(np.mean(wrong)), float(np.std(wrong)), plate - float(np.mean(wrong))))

    print("\ncorpus n=%d len(K)=%d" % (n, need))
    nulls = {}
    for tname, tf in TRANSFORMS.items():
        sc = [score_drift(C, tf(rng.integers(0, N, need)), L2, supp=SUPP) for _ in range(nnul)]
        nulls[tname] = (float(np.mean(sc)), float(np.std(sc)))
        print("null %-7s %.4f +- %.4f" % (tname, nulls[tname][0], nulls[tname][1]))
    cands = candidates(need)
    best = (-1e9, None)
    for tname, tf in TRANSFORMS.items():
        mu, sd = nulls[tname]
        for label, s in cands.items():
            sc = score_drift(C, tf(s), L2, supp=SUPP)
            z = (sc - mu) / max(sd, 1e-9)
            if z > best[0]:
                best = (z, "%s/%s" % (label, tname))
            if z > 3 or tname == "cumsum":
                print("  %-20s %-7s %9.4f  z %+6.2f  %s"
                      % (label, tname, sc, z, "CANDIDATE" if z > 5 else ""))
            sys.stdout.flush()
    print("best: %s  z %+.2f -> %s" % (best[1], best[0], "CANDIDATE" if best[0] > 5 else "NUL"))
    return 0


if __name__ == "__main__":
    sys.exit(main())
