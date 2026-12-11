#!/usr/bin/env python3
"""Lane 141 -- every byte alignment of a multi-megabyte author pad, on the GPU.

Lane 133 closed `761.mp3` at one-byte alignment over its first 4 KiB and put the rest of the alignment space out of
reach: on the CPU, 4 million offsets at 3.5 s/cell is 160 days. That bound was a *cost* bound, not a fact, and the
GPU changes it by three orders of magnitude -- the drift DP costs the same per cell regardless of how long the key is,
so a 4 MB pad can be scanned at **every** alignment in a single sitting.

This lane does that for the pads where the author's own addressing says alignment matters: `DATA/_560.00` (3 992 970 B),
`DATA/560.17` (1 183 811 B) and the official `761.mp3` (4 010 732 B). Every offset `o` with `o + m <= len` is a cell,
scored by the same CUDA kernel the sweeps use, judged against the run's own distribution with an extreme-value bar for
the number of cells scanned.

Usage: python3 lane_gpu_pad_offsets.py <file> [n] [chunk] [limit] [transform]

`transform` is the lane-140 lesson applied to alignments: the pad's bytes are only one hypothesis about the object the
author fed to the adder. `cumsum` treats the file as a stream of *steps* (a chain cipher, lane 140: `C_i = P_i +
cumsum(step)_i`), and `diff` treats it as the running sum of a key. Both are single passes over the file, so scanning
every alignment of a pad under all three transforms costs three times one scan.
"""
from __future__ import annotations

import json
import os
import sys
import time

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

N = 29
SUPP = 0.812884
TMP = "/mnt/c/Users/Admin/AppData/Local/Temp"


def main():
    path = sys.argv[1]
    n = int(sys.argv[2]) if len(sys.argv) > 2 else 3000
    chunk = int(sys.argv[3]) if len(sys.argv) > 3 else 1024
    limit = int(sys.argv[4]) if len(sys.argv) > 4 else 0
    tf = sys.argv[5] if len(sys.argv) > 5 else "id"
    need = n + 1400
    import cupy as cp
    import lane_keyspace_batch as KB
    import lane_continuous2 as lc
    from lane_gpu_drift_kernel import score_kernel
    L2 = KB.model()
    C = [r for pg in lc.pages_unsolved() for r in pg][:n]
    raw = np.frombuffer(open(path, "rb").read(), dtype=np.uint8).astype(np.int64) % N
    if tf == "cumsum":
        raw = np.cumsum(raw) % N
    elif tf == "diff":
        raw = np.diff(raw, prepend=0) % N
    raw = raw.astype(np.int8)
    hi = len(raw) - need
    if limit:
        hi = min(hi, limit)
    print("%s [%s]: %d bytes, offsets 0..%d (n=%d, len(K)=%d)"
          % (os.path.basename(path), tf, len(raw), hi, n, need))
    t0 = time.time()
    best, best_o = -1e18, -1
    scores = []
    o = 0
    while o <= hi:
        b = min(chunk, hi - o + 1)
        Kg = cp.asarray(np.lib.stride_tricks.as_strided(
            raw[o:], shape=(b, need), strides=(1, 1)).copy())
        sc = score_kernel(C, Kg, L2, supp=SUPP)
        scores.append(sc)
        j = int(np.argmax(sc))
        if float(sc[j]) > best:
            best, best_o = float(sc[j]), o + j
        del Kg
        cp.get_default_memory_pool().free_all_blocks()
        o += b
        if (o // chunk) % 128 == 0:
            done = o
            print("  %9d/%d  %.0f cells/s  best %.4f @ %d  (%.0f s)"
                  % (done, hi + 1, done / max(time.time() - t0, 1e-9), best, best_o, time.time() - t0))
            sys.stdout.flush()
    allsc = np.concatenate(scores)
    med, sd = float(np.median(allsc)), float(np.std(allsc))
    z = (best - med) / max(sd, 1e-9)
    bar = 3.2 + np.log(len(allsc)) / 3.0
    print("scanned %d offsets: median %.4f sd %.4f; best %.4f at offset %d, z %+.2f; EVT bar %.2f -> %s"
          % (len(allsc), med, sd, best, best_o, z, bar, "CANDIDATE" if z > bar else "NUL"))
    json.dump({"file": path, "n": n, "need": need, "offsets": len(allsc), "median": med, "sd": sd,
               "best": best, "best_offset": best_o, "z": z, "bar": float(bar)},
              open("pad_offsets_%s_%s.json" % (os.path.basename(path).replace(".", "_"), tf), "w", encoding="utf-8"), indent=1)
    return 0


if __name__ == "__main__":
    sys.exit(main())
