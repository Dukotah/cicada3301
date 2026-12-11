#!/usr/bin/env python3
"""Lane 93 -- the corrected sweep harness: full-width keys, and a null of its own kind.

Lane 91 recorded two defects in `lane_gpu_v2_block.py` while watching its flag
count. Both are fixed here rather than after the run finishes:

  * **the key matrix is filled to the full width.** The old harness generated `n`
    runes and copied them into `Kb[:, :n]`, leaving the `n .. n+S` drift window as
    zeros, so a path that skips near the end of the window read key symbols that
    were not key symbols. Now `n + S + 2` symbols are generated -- still inside one
    CPython twist (258 <= 312), so nothing about the generator changes.
  * **the null is measured on the same kind of key the sweep walks.** Lane 78
    measured that a PRNG stream's exceedance rate above z = 6 is half the iid rate,
    so scaling a stream sweep by an iid null misstates every z. The null here comes
    from 256 random seeds through the same generator, and the iid null is printed
    beside it so the offset stays visible.

The bar is not set here. Thresholds are fixed from the matching bar run
(`lane_gpu_v2_bar_streams.py`), and a flag is stored with its seed, score and z so
that adjudication happens afterwards, by the length-growth rule, not inline.

Usage (WSL):
  python3 lane_gpu_v2_block2.py py27_rr 0 4294967296 [--chunk 131072] [--ckpt path]

Resume is automatic from the checkpoint.
"""
from __future__ import annotations

import json
import os
import sys
import time

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

import lane_keyspace_batch as KB          # noqa: E402
import lane_gpu_py27 as PY27              # noqa: E402
from lane_gpu_v2 import score_gpu_v2      # noqa: E402

N = KB.N
S = 16
FLAG_Z = 6.0
COUNT_LEVELS = (5.5, 6.0, 6.5, 7.0, 7.5)


def _counts_from_sc(z, counts):
    """Exceedance counts at several levels, so the tail can be refitted from the run itself."""
    for lvl in COUNT_LEVELS:
        counts[str(lvl)] = counts.get(str(lvl), 0) + int(np.sum(z > lvl))
    return counts


def main():
    if len(sys.argv) < 4:
        print(__doc__)
        return 2
    gen = sys.argv[1]
    lo, hi = int(sys.argv[2]), int(sys.argv[3])
    chunk = 131072
    ckpt = os.path.join(HERE, f"gpu_v2b_{gen}.json")
    for flag, var in (("--chunk", "chunk"), ("--ckpt", "ckpt")):
        if flag in sys.argv:
            v = sys.argv[sys.argv.index(flag) + 1]
            if var == "chunk":
                chunk = int(v)
            else:
                ckpt = v

    import cupy as cp

    L2 = KB.model()
    n = 240
    width = n + S + 2
    seq = [r for pg in KB.lc.pages_unsolved() for r in pg][:n]

    rng = np.random.default_rng(7)
    iid = rng.integers(0, N, size=(256, width), dtype=np.int64)
    v = score_gpu_v2(seq, iid, L2, S=S, cp=cp)
    mu_i, sd_i = float(v.mean()), float(v.std())
    seed0 = rng.integers(0, 2 ** 32, size=256, dtype=np.int64).astype(np.uint32)
    if gen == "py27_rr":
        Kb0 = cp.asnumpy(PY27.streams_cp(seed0, width, cp)).astype(np.int64)
    else:
        Kb0 = KB.gen_streams(gen, seed0, width)
    v = score_gpu_v2(seq, Kb0, L2, S=S, cp=cp)
    mu, sd = float(v.mean()), float(v.std())
    print("null from %s streams: %+.4f +- %.4f   (iid reference %+.4f +- %.4f)"
          % (gen, mu, sd, mu_i, sd_i), flush=True)

    start = lo
    best = (-1e9, None)
    flags = []
    counts = {}
    if os.path.exists(ckpt):
        st = json.load(open(ckpt))
        start = st.get("next", lo)
        best = (st.get("best_score", -1e9), st.get("best_seed"))
        flags = st.get("flags", [])
        counts = st.get("counts", {})
        print("resuming at %d (best %+.4f at %s, %d flags)"
              % (start, best[0], best[1], len(flags)), flush=True)

    print("%s corrected harness %d..%d, chunk %d, width %d, flag z > %.1f"
          % (gen, lo, hi, chunk, width, FLAG_Z), flush=True)
    t0 = time.time()
    while start < hi:
        seeds = np.arange(start, min(start + chunk, hi), dtype=np.int64)
        if gen == "py27_rr":
            Kb = cp.asnumpy(PY27.streams_cp(seeds.astype(np.uint32), width, cp)).astype(np.int64)
        else:
            Kb = KB.gen_streams(gen, seeds, width)
        sc = score_gpu_v2(seq, Kb, L2, S=S, cp=cp)
        j = int(np.argmax(sc))
        z = (sc - mu) / sd
        if float(sc[j]) > best[0]:
            best = (float(sc[j]), int(seeds[j]))
        counts = _counts_from_sc(z, counts)
        hi_z = np.where(z > FLAG_Z)[0]
        for b in hi_z:
            flags.append({"seed": int(seeds[b]), "score": float(sc[b]), "z": float(z[b])})
        start += len(seeds)
        done = start - lo
        el = time.time() - t0
        if done % (chunk * 8) < chunk or start >= hi:
            print("      %10d/%d, %7.0f/s, best %+.4f (seed %s), z %+.2f, %d flags"
                  % (done, hi - lo, done / max(el, 1e-9), best[0], best[1],
                     (best[0] - mu) / sd, len(flags)), flush=True)
        json.dump({"next": start, "best_score": best[0], "best_seed": best[1],
                   "flags": flags[-4000:], "null_mean": mu, "null_sd": sd,
                   "null_mean_iid": mu_i, "null_sd_iid": sd_i, "width": width,
                   "counts": counts},
                  open(ckpt, "w"))
    print("done; best %+.4f at seed %s; %d flags" % (best[0], best[1], len(flags)))
    return 0


if __name__ == "__main__":
    sys.exit(main())
