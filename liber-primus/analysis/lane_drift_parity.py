#!/usr/bin/env python3
"""Lane 135 -- CPU vs GPU parity for the drift DP itself. The project never gated this pair.

`lane_gpu_drift_kernel.score_kernel` (CUDA) and `lane_drift_dp.score_drift` (CPU, numpy) are used interchangeably
across lanes: the sweeps score on the GPU against a GPU-measured band, the pad lanes score on the CPU against a
CPU-measured band, and two lanes (131 standalone timestamps, 132 window sweep) report the *same* seed at different
scores -- -4.6908 on the CPU, -4.7159 on the GPU, a 0.025-nat gap that is 0.7 of the window's own sd.

Lane 113 gated parity for the V-DELETE twooffset kernel (max |delta| 4.7e-07), not for the drift DP. This lane does
the drift DP: the same batch of keys through both implementations, over random, structured (English-like) and planted
streams, and reports max |delta| in nats.

Usage: python3 lane_drift_parity.py [n] [count]
"""
from __future__ import annotations

import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

N = 29
SUPP = 0.812884


def main():
    n = int(sys.argv[1]) if len(sys.argv) > 1 else 3000
    cnt = int(sys.argv[2]) if len(sys.argv) > 2 else 6
    import cupy as cp
    import lane_keyspace_batch as KB
    import lane_continuous2 as lc
    from lane_drift_dp import score_drift
    from lane_gpu_drift_kernel import score_kernel
    L2 = KB.model()
    C = [r for pg in lc.pages_unsolved() for r in pg][:n]
    need = n + 1400
    rng = np.random.default_rng(135)
    keys = [rng.integers(0, N, need).astype(np.int8) for _ in range(cnt)]
    # plus one structured stream: a real English text reduced mod 29, and one constant
    txt = ("the key is all around you and the path lies in the plain sight of those who read "
           "carefully because the book was made to be read by the patient") * 40
    keys.append(np.frombuffer(txt.encode()[:need], dtype=np.uint8).astype(np.int64).__mod__(N).astype(np.int8))
    keys.append(np.zeros(need, dtype=np.int8))
    cpu = np.array([score_drift(C, k, L2, supp=SUPP) for k in keys])
    gpu = np.array(score_kernel(C, cp.asarray(np.ascontiguousarray(np.stack(keys))), L2, supp=SUPP))
    d = np.abs(cpu - gpu)
    print("keys %d  n=%d len(K)=%d" % (len(keys), n, need))
    for i in range(len(keys)):
        print("  %2d  cpu %9.4f  gpu %9.4f  delta %+8.5f" % (i, cpu[i], gpu[i], cpu[i] - gpu[i]))
    print("max |cpu-gpu| = %.6f nats   (sd of a null at this length is ~0.02-0.04)" % d.max())
    return 0


if __name__ == "__main__":
    sys.exit(main())
