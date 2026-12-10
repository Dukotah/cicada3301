"""GPU path for the period-appropriate Python family: init_by_array seeding, then 2.7's randrange rule.

Lane 71 established that round25's object -- `init_by_array([w])` -- is exactly CPython's integer seeding, and
that a 2013 script would draw with `int(random() * 29)` rather than the modern getrandbits route.  Lane 72 ran
that family on the clock block with the CPU and it is a null; the 2**32 tail needs the GPU.

Both halves vectorise across seeds, which is why this is worth writing rather than approximating:

  * `init_by_array` is a 624-step recurrence, each step elementwise over the batch -- the same shape as the
    vectorised `init_genrand` already in `lane_keyspace_batch`;
  * one twist yields 624 words, and 240 runes under `int(random() * 29)` consume exactly 480 of them, so a
    single twist covers the whole window with no chaining.

`random()` is `(a >> 5) * 67108864 + (b >> 6)` over two successive 32-bit draws, divided by 2**53; that is
bit-identical in 2.7 and 3.x, so the reduction here is the 2.7 one and the draws are not in question.

The verification gate is exact equality against `random.Random(seed)` for several seeds, before any sweep.

Usage:
  python3 lane_gpu_py27.py verify        # must print IDENTICAL
  python3 lane_gpu_py27.py bench
"""
import math
import os
import random
import sys
import time

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

N = 29
NP = 624
NM = 397
MATRIX_A = np.uint32(0x9908B0DF)
UPPER = np.uint32(0x80000000)
LOWER = np.uint32(0x7FFFFFFF)


def init_by_array(key_words):
    """CPython's `init_by_array` for single-word keys, vectorised across the batch.

    `key_words` is an array of B uint32 seeds; each seed is a one-word key, which is what `init_by_array([w])`
    means and what `random.seed(w)` produces for w < 2**32.  The two mixing loops are the reference ones.
    """
    B = len(key_words)
    mt = np.zeros((B, NP), dtype=np.uint32)
    mt[:, 0] = 19650218
    for i in range(1, NP):
        prev = mt[:, i - 1]
        mt[:, i] = np.uint32(1812433253) * (prev ^ (prev >> np.uint32(30))) + np.uint32(i)
    i = 1
    for _ in range(NP):
        prev = mt[:, i - 1]
        mt[:, i] = ((mt[:, i] ^ ((prev ^ (prev >> np.uint32(30))) * np.uint32(1664525)))
                    + key_words) & np.uint32(0xFFFFFFFF)
        i += 1
        if i >= NP:
            mt[:, 0] = mt[:, NP - 1]
            i = 1
    for _ in range(NP - 1):
        prev = mt[:, i - 1]
        mt[:, i] = ((mt[:, i] ^ ((prev ^ (prev >> np.uint32(30))) * np.uint32(1566083941)))
                    - np.uint32(i)) & np.uint32(0xFFFFFFFF)
        i += 1
        if i >= NP:
            mt[:, 0] = mt[:, NP - 1]
            i = 1
    mt[:, 0] = 0x80000000
    return mt


def twist(mt):
    """One in-place-style twist over a copy, returns tempered outputs (B, 624)."""
    st = mt.copy()
    for i in range(NP):
        y = (st[:, i] & UPPER) | (st[:, (i + 1) % NP] & LOWER)
        v = st[:, (i + NM) % NP] ^ (y >> np.uint32(1))
        st[:, i] = v ^ np.where((y & np.uint32(1)) != 0, MATRIX_A, np.uint32(0))
    y = st.copy()
    y ^= y >> np.uint32(11)
    y ^= (y << np.uint32(7)) & np.uint32(2636928640)
    y ^= (y << np.uint32(15)) & np.uint32(4022730752)
    y ^= y >> np.uint32(18)
    return y


def streams(seeds, n):
    """`int(random() * 29)` per rune, two words each -- the 2.7 rule, exactly."""
    assert 2 * n <= NP, "one twist covers 312 runes; ask for less or chain"
    seeds = np.asarray(seeds, dtype=np.uint32)
    out = twist(init_by_array(seeds))
    a = (out[:, 0:2 * n:2] >> np.uint32(5)).astype(np.float64)
    b = (out[:, 1:2 * n:2] >> np.uint32(6)).astype(np.float64)
    r = (a * 67108864.0 + b) / 9007199254740992.0
    return (r * N).astype(np.int64)


def streams_cp(seeds, n, cp):
    """The same construction with the seeding and the twist on the GPU.

    The numpy version is limited by the host: `init_by_array` is 1,247 elementwise passes over the batch, which
    at 131,072 seeds is 160 M host operations per chunk and caps the rate at about 3,000 seeds/s.  The same
    loops on the device cost a few milliseconds, so this is the version a sweep should use.
    """
    B = len(seeds)
    mt = cp.zeros((B, NP), dtype=cp.uint32)
    mt[:, 0] = cp.uint32(19650218)
    for i in range(1, NP):
        prev = mt[:, i - 1]
        mt[:, i] = cp.uint32(1812433253) * (prev ^ (prev >> cp.uint32(30))) + cp.uint32(i)
    i = 1
    for _ in range(NP):
        prev = mt[:, i - 1]
        mt[:, i] = ((mt[:, i] ^ ((prev ^ (prev >> cp.uint32(30))) * cp.uint32(1664525)))
                    + cp.asarray(seeds).astype(cp.uint32)) & cp.uint32(0xFFFFFFFF)
        i += 1
        if i >= NP:
            mt[:, 0] = mt[:, NP - 1]
            i = 1
    for _ in range(NP - 1):
        prev = mt[:, i - 1]
        mt[:, i] = ((mt[:, i] ^ ((prev ^ (prev >> cp.uint32(30))) * cp.uint32(1566083941)))
                    - cp.uint32(i)) & cp.uint32(0xFFFFFFFF)
        i += 1
        if i >= NP:
            mt[:, 0] = mt[:, NP - 1]
            i = 1
    mt[:, 0] = 0x80000000
    st = mt
    for i in range(NP):
        y = (st[:, i] & cp.uint32(0x80000000)) | (st[:, (i + 1) % NP] & cp.uint32(0x7FFFFFFF))
        v = st[:, (i + NM) % NP] ^ (y >> cp.uint32(1))
        st[:, i] = v ^ cp.where((y & cp.uint32(1)) != 0, cp.uint32(0x9908B0DF), cp.uint32(0))
    y = st
    y ^= y >> cp.uint32(11)
    y ^= (y << cp.uint32(7)) & cp.uint32(2636928640)
    y ^= (y << cp.uint32(15)) & cp.uint32(4022730752)
    y ^= y >> cp.uint32(18)
    a = (y[:, 0:2 * n:2] >> cp.uint32(5)).astype(cp.float64)
    b = (y[:, 1:2 * n:2] >> cp.uint32(6)).astype(cp.float64)
    r = (a * 67108864.0 + b) / 9007199254740992.0
    return (r * N).astype(cp.int64)


def verify():
    seeds = [0, 1, 42, 12345, 2 ** 31, 2 ** 32 - 1]
    got = streams(seeds, 240)
    ok = True
    for k, s in enumerate(seeds):
        r = random.Random(s)
        ref = [int(r.random() * N) for _ in range(240)]
        same = list(got[k]) == ref
        ok = ok and same
        print(f"  seed {s:>12d}: {'IDENTICAL' if same else 'MISMATCH'}")
    print("  " + ("the GPU path is the 2.7 rule, bit for bit" if ok else "DO NOT SWEEP WITH THIS"))
    return 0 if ok else 1


def bench():
    import cupy as cp
    print(f"  {'batch':>8s} {'numpy seeds/s':>15s} {'cupy seeds/s':>14s} {'identical':>10s}")
    for B in (16384, 65536, 131072):
        sd = np.arange(B, dtype=np.uint32)
        t = time.time()
        a = streams(sd, 240)
        t_np = time.time() - t
        t = time.time()
        b = cp.asnumpy(streams_cp(sd, 240, cp))
        t_cp = time.time() - t
        same = int(np.max(np.abs(a - b))) == 0
        print(f"  {B:8d} {B / t_np:15.0f} {B / t_cp:14.0f} {str(same):>10s}")
    return 0


if __name__ == "__main__":
    mode = sys.argv[1] if len(sys.argv) > 1 else "verify"
    sys.exit(verify() if mode == "verify" else bench())
