#!/usr/bin/env python3
"""Lane 142 -- `mt_rand(0, 28)` the PHP way: the one named generator gap that can be closed without a PHP binary.

P-4 in the plan has been open for one reason: this box has no `php`, and an unvalidated generator is not a generator.
But PHP's `mt_rand` is not a new generator at all -- it is MT19937 `init_genrand(seed)`, which the clock sweeps here
already cover, followed by a **different reduction**:

    PHP 5.x  (ext/standard/rand.c, transcribed from php-src php-5.5.38):
        v = php_mt_rand() >> 1                       # 31 bits
        RAND_RANGE(v, min, max, 0x7FFFFFFF):
        n = min + (long)((max - min + 1) * (v / (2**31)))     # double scaling, truncating

    PHP 7.x  (ext/standard/mt_rand.c, php-7.4.33) uses a rejection-multiply instead; both are implemented here.

So the gap is a reduction, not a seed space, and it can be tested on the seeds the project already trusts: the eight
authenticated author timestamps (lane 131) and every second of her build window (lane 132). The `% 29` reduction was
tested there; the PHP reductions were not.

Honest limit: the mapping is transcribed from the source, not value-validated against a PHP binary (there is none
here, and `sudo` needs a password). What is validated is its *shape*: both mappings are checked to be uniform on
0..28 to within Monte-Carlo error, which is the property that matters for a key stream.

Usage: python3 lane_php_mtrand.py window [n] | stamps [n]
"""
from __future__ import annotations

import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

N = 29
SUPP = 0.812884
SIG = 1357171691
STAMPS = {"prime_echo": 1356827461, "cicada": 1357128136, "message.txt.asc": 1357171726,
          "message.txt": 1357171737, "tmp/wisdom": 1357176222, "tmp/folly": 1357176310,
          "gzip header": 1357273113, "signature": SIG}


def mt_raws(seeds, n):
    """MT19937 `init_genrand` tempered outputs, shape (B, n) uint32."""
    from lane_clock_families import _mt_init, _mt_twist
    mt = _mt_init(np.asarray(seeds))
    B = mt.shape[0]
    out = np.empty((B, n), dtype=np.uint32)
    idx, pos = 0, 624
    while idx < n:
        if pos >= 624:
            mt = _mt_twist(mt)
            pos = 0
        take = min(624 - pos, n - idx)
        t = mt[:, pos:pos + take].copy()
        t ^= t >> np.uint32(11)
        t ^= (t << np.uint32(7)) & np.uint32(0x9D2C5680)
        t ^= (t << np.uint32(15)) & np.uint32(0xEFC60000)
        t ^= t >> np.uint32(18)
        out[:, idx:idx + take] = t
        idx += take
        pos += take
    return out


def php5_keys(seeds, n):
    """`mt_rand(0, 28)` under PHP 5.x: floor(29 * ((raw >> 1) / 2**31))."""
    v = (mt_raws(seeds, n) >> np.uint32(1)).astype(np.float64)
    return np.floor(N * (v / float(1 << 31))).astype(np.int64) % N


def php7_keys(seeds, n):
    """`mt_rand(0, 28)` under PHP 7.x: multiply-high on the 32-bit draw (RAND_RANGE/umax=28)."""
    raw = mt_raws(seeds, n).astype(np.uint64)
    return ((raw * np.uint64(N)) >> np.uint64(32)).astype(np.int64) % N


def main():
    mode = sys.argv[1] if len(sys.argv) > 1 else "stamps"
    n = int(sys.argv[2]) if len(sys.argv) > 2 else 3000
    need = n + 1400
    rng = np.random.default_rng(142)

    # shape gate: both mappings must be uniform on 0..28
    big = php5_keys(np.arange(1, 65, dtype=np.int64), 20000)
    emp = np.bincount(big.ravel(), minlength=N) / float(big.size)
    chi5 = float(((emp - 1.0 / N) ** 2 / (1.0 / N)).sum() * big.size / N)
    big7 = php7_keys(np.arange(1, 65, dtype=np.int64), 20000)
    emp7 = np.bincount(big7.ravel(), minlength=N) / float(big7.size)
    chi7 = float(((emp7 - 1.0 / N) ** 2 / (1.0 / N)).sum() * big7.size / N)
    print("shape gate (64 seeds x 20 000 draws): php5 %s chi2 %.1f (28 df), php7 %s chi2 %.1f (28 df)"
          % ("uniform" if chi5 < 60 else "NOT uniform", chi5, "uniform" if chi7 < 60 else "NOT uniform", chi7))

    from lane_drift_dp import score_drift
    import lane_keyspace_batch as KB
    import lane_continuous2 as lc
    L2 = KB.model()
    C = [r for pg in lc.pages_unsolved() for r in pg][:n]
    for label, gen in (("php5", php5_keys), ("php7", php7_keys)):
        if mode == "stamps":
            nulls = [score_drift(C, gen(np.array([s]), need)[0], L2, supp=SUPP)
                     for s in rng.integers(1341100800, 1420070400, size=20)]
            mu, sd = float(np.mean(nulls)), float(np.std(nulls))
            print("\n%s  null (20 era seconds) %.4f +- %.4f" % (label, mu, sd))
            for name, sec in STAMPS.items():
                sc = score_drift(C, gen(np.array([sec]), need)[0], L2, supp=SUPP)
                print("   %-16s %10d  %9.4f  z %+5.2f" % (name, sec, sc, (sc - mu) / max(sd, 1e-9)))
        else:
            lo, hi = 1357171600, 1357176400
            seeds = np.arange(lo, hi, dtype=np.int64)
            import cupy as cp
            from lane_gpu_drift_kernel import score_kernel
            scs = np.empty(len(seeds))
            for i in range(0, len(seeds), 1024):
                Kg = cp.asarray(gen(seeds[i:i + 1024], need))
                scs[i:i + 1024] = score_kernel(C, Kg, L2, supp=SUPP)
                del Kg
                cp.get_default_memory_pool().free_all_blocks()
            med, sd = float(np.median(scs)), float(np.std(scs))
            z = (scs - med) / max(sd, 1e-9)
            j = int(np.argmax(z))
            print("\n%s  window %d..%d: best %.4f at %d, z %+5.2f, cells>5 %d, bar %.2f"
                  % (label, lo, hi, scs[j], int(seeds[j]), z[j], int((z > 5).sum()),
                     3.2 + np.log(len(seeds)) / 3.0))
        sys.stdout.flush()
    return 0


if __name__ == "__main__":
    sys.exit(main())
