"""GPU port of the batched skip-aware scorer -- the one item upstream and the audit both called the verdict-changer.

Everything in this project's key-space work is bounded by one number: about 500 candidates per second per CPU
core, which makes 2**32 a 14-day job and puts the whole PRNG tail out of reach.  The scorer is a sequential DP
over 240 positions, so the parallelism has to come from the *batch*: 65,536 candidates in flight amortise the
240 kernel launches, which is exactly what a GPU is for.

Correctness first, speed second: the GPU result must equal the CPU result bit for bit on the same inputs, and
that is checked before any sweep.  Then the throughput is measured at several batch sizes, because the tool's
usefulness is the number, not the port.

Usage (in WSL, where the GPU and CuPy live):
  python3 lane_gpu_scorer.py verify   # CPU vs GPU on random keys, max |delta| must be 0
  python3 lane_gpu_scorer.py bench    # candidates/second at B = 2**k
"""
import math
import os
import random
import sys
import time

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import lane_keyspace_batch as KB        # noqa: E402

N = KB.N
S = KB.S
MAXSKIP = KB.MAXSKIP
SUPP = KB.SUPP
BIG = -1e9


def score_cpu(C, Kb, L2):
    return KB.score_batch(C, Kb, L2, S=S)


def score_gpu(C, Kb, L2, cp=None):
    """Same DP as `KB.score_batch`, vectorised with CuPy.  Returns a NumPy array (B,)."""
    if cp is None:
        import cupy as cp
    B = Kb.shape[0]
    n = len(C)
    Ca = cp.asarray(np.asarray(C, dtype=np.int64))
    Kb = cp.asarray(np.asarray(Kb, dtype=np.int64))
    L2g = cp.asarray(np.asarray(L2))
    A = cp.zeros((B, S + 1), dtype=cp.float64)
    Pprev = (Ca[0] - Kb[:, :S + 1]) % N
    logs = math.log(SUPP)
    lognf = math.log(max(1.0 - SUPP, 1e-12))
    for i in range(1, n):
        Pcur = (Ca[i] - Kb[:, i:i + S + 1]) % N
        best = cp.full((B, S + 1), BIG, dtype=cp.float64)
        same = bool(Ca[i] == Ca[i - 1])
        for k in range(MAXSKIP + 1):
            if k > S:
                break
            src = A[:, :S + 1 - k]
            pp = Pprev[:, :S + 1 - k]
            pc = Pcur[:, k:]
            term = L2g[pp, pc]
            if k == 0:
                if same:
                    term = term + lognf
            else:
                term = term + k * logs
                for t in range(1, k + 1):
                    idx = i + cp.arange(k, S + 1) - t
                    kv = Kb[:, idx]
                    term = cp.where(((pc + kv) % N) == Ca[i - 1], term, BIG)
            cand = src + term
            best[:, k:] = cp.maximum(best[:, k:], cand)
        A = best
        Pprev = Pcur
    return cp.asnumpy(A.max(axis=1)) / n


def verify():
    import cupy as cp
    L2 = KB.model()
    rng = random.Random(3301)
    n = 240
    C = [rng.randrange(N) for _ in range(n)]
    B = 512
    Kb = np.array([[rng.randrange(N) for _ in range(n + S + 2)] for _ in range(B)], dtype=np.int64)
    t = time.time()
    a = score_cpu(C, Kb, L2)
    t_cpu = time.time() - t
    t = time.time()
    b = score_gpu(C, Kb, L2, cp)
    t_gpu = time.time() - t
    d = float(np.max(np.abs(np.asarray(a) - np.asarray(b))))
    print(f"verify on {B} candidates: max |CPU - GPU| = {d:.3e}  "
          f"(cpu {t_cpu:.2f}s, gpu {t_gpu:.2f}s)")
    print("  " + ("IDENTICAL -- the port is the same function" if d == 0.0
                  else "MISMATCH -- do not use this port until fixed"))
    return 0 if d == 0.0 else 1


def bench():
    import cupy as cp
    L2 = KB.model()
    rng = random.Random(3302)
    n = 240
    C = [rng.randrange(N) for _ in range(n)]
    print(f"  {'batch':>8s} {'seconds':>9s} {'candidates/s':>14s}")
    best = 0.0
    for B in (16384, 65536, 131072, 262144, 524288):
        Kb = np.random.randint(0, N, size=(B, n + S + 2), dtype=np.int64)
        t = time.time()
        _ = score_gpu(C, Kb, L2, cp)
        el = time.time() - t
        rate = B / el
        best = max(best, rate)
        print(f"  {B:8d} {el:9.2f} {rate:14.0f}")
    print(f"\n  best {best:.0f} candidates/s on the GPU; the CPU figure measured elsewhere in this project")
    print(f"  is about 500 per core, so this is a factor of {best / 500:.0f} per machine.")
    print(f"  2**32 candidates at this rate = {2**32 / best / 3600:.1f} hours.")
    return 0


if __name__ == "__main__":
    mode = sys.argv[1] if len(sys.argv) > 1 else "verify"
    sys.exit(verify() if mode == "verify" else bench())
