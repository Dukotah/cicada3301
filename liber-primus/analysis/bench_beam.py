#!/usr/bin/env python3
"""Lane 160 -- where the two days actually go, measured instead of assumed.

Three questions, in the order they matter:

  1. is the cost in key generation or in the beam?          (measured separately)
  2. does a kernel variant that removes the per-position candidate buffer help?  (measured; it does not)
  3. is the launch actually filling the card?               (batch x block sweep)

Question 3 is the one that can still move the number.  One thread per seed and 12 956 sequential positions per thread
means the kernel is a latency chain: 8 192 seeds give 64 blocks over 46 SMs, so most SMs hold a single block and the
dependent chain is exposed.  More seeds per launch buys occupancy without changing a single score.

Usage: python3 bench_beam.py [reps]
"""
from __future__ import annotations

import math
import os
import sys
import time

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

import lane_continuous2 as lc           # noqa: E402
import lane_keyspace_batch as KB        # noqa: E402
import lane_gpu_drift_kernel as GK      # noqa: E402

N = 29
SUPP = 0.812884
BATCHES = (4096, 8192, 16384, 32768, 65536)
THREADS = (64, 128, 256)


def main():
    import cupy as cp
    reps = int(sys.argv[1]) if len(sys.argv) > 1 else 2

    L2 = KB.model()
    C = [r for pg in lc.pages_unsolved() for r in pg]
    n = len(C)
    m = n + 1400
    Cg = cp.asarray(np.asarray(C, dtype=np.int8))
    L2T = cp.asarray(np.ascontiguousarray(L2.T), dtype=cp.float32)
    logs = np.float32(math.log(SUPP))
    lognf = np.float32(math.log(max(1e-12, 1.0 - SUPP)))

    print("manifest %d runes, key width %d, reps %d" % (n, m, reps))
    free, total = cp.cuda.runtime.memGetInfo()
    print("VRAM %.1f GB free of %.1f GB" % (free / 1e9, total / 1e9))

    # steady-state key generation: warm the JIT first, then time it
    seeds0 = np.arange(1356998400, 1356998400 + 8192, dtype=np.uint32)
    _ = GK.php_keys_device(seeds0, m, red=1)
    cp.cuda.Stream.null.synchronize()
    t0 = time.time()
    Kg0 = GK.php_keys_device(seeds0, m, red=1)
    cp.cuda.Stream.null.synchronize()
    dt = time.time() - t0
    print("\nkeygen steady state: %6.3f s for %d seeds -> %7.0f seeds/s (%.2f GB)"
          % (dt, 8192, 8192 / dt, Kg0.nbytes / 1e9))
    print("keygen cost per seed: %.1f%% of a 9 000 seeds/s lane" % (100.0 * (dt / 8192) * 9000))

    print("\nbatch x block sweep (kernel `beam`, the production one):")
    best = None
    for B in BATCHES:
        if B * m > 3.0e9:
            print("  B=%6d  skipped, keys would need %.1f GB" % (B, B * m / 1e9))
            continue
        seeds = np.arange(1356998400, 1356998400 + B, dtype=np.uint32)
        Kg = GK.php_keys_device(seeds, m, red=1)
        out = cp.empty(B, dtype=cp.float32)
        for threads in THREADS:
            k = cp.RawKernel(GK.SRC, "beam")
            k((int((B + threads - 1) // threads),), (threads,),
              (Kg, Cg, L2T, np.int32(B), np.int32(n), np.int32(m), np.int64(m), logs, lognf, out))
            cp.cuda.Stream.null.synchronize()
            best_dt = None
            for _ in range(reps):
                t0 = time.time()
                k((int((B + threads - 1) // threads),), (threads,),
                  (Kg, Cg, L2T, np.int32(B), np.int32(n), np.int32(m), np.int64(m), logs, lognf, out))
                cp.cuda.Stream.null.synchronize()
                dt = time.time() - t0
                best_dt = dt if best_dt is None else min(best_dt, dt)
            rate = B / best_dt
            sc = out.get()
            print("  B=%6d threads %3d blocks %5d  %6.3f s -> %7.0f seeds/s  mean %.4f  max %.4f"
                  % (B, threads, (B + threads - 1) // threads, best_dt, rate, float(sc.mean()), float(sc.max())))
            if best is None or rate > best[2]:
                best = (B, threads, rate)
        del Kg
        cp.get_default_memory_pool().free_all_blocks()

    print("\nbest: B=%d threads=%d at %.0f seeds/s" % best)
    print("implied cost per family over the 189 388 800-second plausible era: %.2f h" % (189388800 / best[2] / 3600.0))
    print("note: these numbers are taken while three other lanes run, so they are a lower bound on an idle card")
    return 0


if __name__ == "__main__":
    sys.exit(main())
