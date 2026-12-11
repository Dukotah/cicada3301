#!/usr/bin/env python3
"""Lane 136 -- do the CPU and GPU drift DPs have the same *power*? Planted-true, both instruments.

Lane 135 found the two implementations disagree by up to 0.139 nats on random keys, while agreeing exactly on a
constant stream. Two implementations of "the same" DP that differ on noise will differ on signal too, and the
quantity every sweep's verdict rests on is the *margin*: planted-true minus the band its own instrument measures.
This lane measures that margin separately for each instrument, on the same planted corpus (`_plant`: pdfTeX key
stream, English plaintext, 0.812884 skip filter), against 16 random keys scored by the same instrument at
`len(K) = n + 1400`.

Usage: python3 lane_drift_power_parity.py [n] [nnull]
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
    nnul = int(sys.argv[2]) if len(sys.argv) > 2 else 16
    import cupy as cp
    import lane_keyspace_batch as KB
    from lane_drift_dp import score_drift
    from lane_gpu_drift_kernel import _plant, score_kernel
    L2 = KB.model()
    C, K, P, drift = _plant(n)
    m = len(C) + 1400
    Ktrue = np.array(K[:m], dtype=np.int8)
    rng = np.random.default_rng(136)
    nulls = [rng.integers(0, N, m).astype(np.int8) for _ in range(nnul)]
    batch = np.ascontiguousarray(np.stack([Ktrue] + nulls))
    gpu = score_kernel(C, cp.asarray(batch), L2, supp=SUPP)
    cpu = np.array([score_drift(C, k, L2, supp=SUPP) for k in batch])
    cu_n, gp_n = cpu[1:], gpu[1:]
    cu_mu, cu_sd = float(cu_n.mean()), float(cu_n.std())
    gp_mu, gp_sd = float(gp_n.mean()), float(gp_n.std())
    print("planted corpus: |C|=%d, true-key drift %d, len(K)=%d, null keys %d" % (len(C), drift, m, nnul))
    print("  CPU: true %9.4f  null %9.4f +- %.4f  margin %+7.4f nats  z %+6.2f" %
          (cpu[0], cu_mu, cu_sd, cpu[0] - cu_mu, (cpu[0] - cu_mu) / max(cu_sd, 1e-9)))
    print("  GPU: true %9.4f  null %9.4f +- %.4f  margin %+7.4f nats  z %+6.2f" %
          (gpu[0], gp_mu, gp_sd, gpu[0] - gp_mu, (gpu[0] - gp_mu) / max(gp_sd, 1e-9)))
    print("  delta on the true key: %+.5f nats;  on null keys: mean %+.5f, max|.| %.5f" %
          (cpu[0] - gpu[0], float((cu_n - gp_n).mean()), float(np.abs(cu_n - gp_n).max())))
    return 0


if __name__ == "__main__":
    sys.exit(main())
