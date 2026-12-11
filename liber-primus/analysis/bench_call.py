import os, sys, time
sys.path.insert(0, "/mnt/c/Users/Admin/.vibe/scratch/be5a1e5c-82de-4162-b54e-4323cdf2c74a/repo/liber-primus/analysis")
import numpy as np
import lane_continuous2 as lc, lane_keyspace_batch as KB
from lane_gpu_drift_kernel import php_keys_device, score_kernel
C = [r for pg in lc.pages_unsolved() for r in pg]; n = len(C); m = n + 1400
L2 = KB.model()
Kg = php_keys_device(np.arange(1356998400, 1356998400 + 8192, dtype=np.uint32), m, red=1)
_ = score_kernel(C, Kg, L2)              # warm
import cupy as cp; cp.cuda.Stream.null.synchronize()
for B in (1, 8, 64, 512, 2048, 8192):
    sub = Kg[:B]
    t0 = time.time(); _ = score_kernel(C, sub, L2); cp.cuda.Stream.null.synchronize()
    dt = time.time() - t0
    print("B=%5d  %.4f s  -> %9.0f seeds/s" % (B, dt, B / dt))
keep = np.array([5, 400, 4000])
t0 = time.time(); _ = score_kernel(C, Kg[keep], L2); cp.cuda.Stream.null.synchronize()
print("fancy-index 3 rows: %.4f s" % (time.time() - t0))
