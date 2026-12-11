#!/usr/bin/env python3
"""Lane 86 (q27e) -- the corrected sweep harness: both refusal variants, one space.

Lane 85 settled the two things that blocked the restart. The corrected scorer is
bit-identical to the gated numpy version (max |delta| 0.000e+00) and it is
*faster* on the GPU than the old one -- 41 126 candidates/s at B = 262 144 against
24 794 for `lane_gpu_block.py` -- because three transitions per offset replace
twenty-one with legality masks. The numpy slowness that made the correction look
expensive was Python loop overhead, not the model.

So this harness is `lane_gpu_block.py` with the corrected scorer substituted, and
the win is not only speed: the space it searches now contains *both* admissible
refusal variants. Under the old scorer a genuine two-draw solution scored +9.4
against a bar of 9.26, i.e. it was effectively invisible; under this one the same
solution sits near the English level and clears any bar the null will produce.

Everything that made the old harness trustworthy is kept: per-chunk checkpointing
so a kill costs one chunk, every flag above the threshold stored with its score
and z, and the null measured in-process from 256 random keys (the same convention
as every other lane). The flags are null samples; adjudication stays separate, in
`lane_glibc_adjudicate.py` and the length-growth rule.

Usage (WSL):
  python3 lane_gpu_v2_block.py py27_rr 0 4294967296 [--chunk 131072] [--ckpt path]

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


def main():
    if len(sys.argv) < 4:
        print(__doc__)
        return 2
    gen = sys.argv[1]
    lo, hi = int(sys.argv[2]), int(sys.argv[3])
    chunk = 131072
    ckpt = os.path.join(HERE, f"gpu_v2_{gen}.json")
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
    seq = [r for pg in KB.lc.pages_unsolved() for r in pg][:n]

    rng = np.random.default_rng(7)
    Kb0 = rng.integers(0, N, size=(256, n + S + 2), dtype=np.int64)
    sc0 = score_gpu_v2(seq, Kb0, L2, S=S, cp=cp)
    mu, sd = float(sc0.mean()), float(sc0.std())
    print(f"null %+.4f +- %.4f (256 keys, corrected scorer)" % (mu, sd), flush=True)

    start = lo
    best = (-1e9, None)
    flags = []
    if os.path.exists(ckpt):
        st = json.load(open(ckpt))
        start = st.get("next", lo)
        best = (st.get("best_score", -1e9), st.get("best_seed"))
        flags = st.get("flags", [])
        print(f"resuming at {start} (best {best[0]:+.4f} at {best[1]}, {len(flags)} flags)",
              flush=True)

    print(f"{gen} corrected-scorer block {lo}..{hi}, chunk {chunk}", flush=True)
    t0 = time.time()
    done = start - lo
    while start < hi:
        seeds = np.arange(start, min(start + chunk, hi), dtype=np.int64)
        if gen == "py27_rr":
            Kb = np.zeros((len(seeds), n + S + 2), dtype=np.int64)
            Kb[:, :n] = cp.asnumpy(PY27.streams_cp(seeds.astype(np.uint32), n, cp))
        else:
            Kb = KB.gen_streams(gen, seeds, n + S + 2)
        sc = score_gpu_v2(seq, Kb, L2, S=S, cp=cp)
        j = int(np.argmax(sc))
        z = (float(sc[j]) - mu) / sd
        if float(sc[j]) > best[0]:
            best = (float(sc[j]), int(seeds[j]))
        for b in range(len(seeds)):
            zb = (float(sc[b]) - mu) / sd
            if zb > 6.0:
                flags.append({"seed": int(seeds[b]), "score": float(sc[b]), "z": zb})
        start += len(seeds)
        done = start - lo
        el = time.time() - t0
        if done % (chunk * 8) < chunk or start >= hi:
            print("      %10d/%d, %7.0f/s, best %+.4f (seed %s), z %+.2f, %d flags"
                  % (done, hi - lo, done / max(el, 1e-9), best[0], best[1],
                     (best[0] - mu) / sd, len(flags)), flush=True)
        json.dump({"next": start, "best_score": best[0], "best_seed": best[1],
                   "flags": flags[-4000:], "null_mean": mu, "null_sd": sd},
                  open(ckpt, "w"))
    print("done; best %+.4f at seed %s; %d flags" % (best[0], best[1], len(flags)))
    return 0


if __name__ == "__main__":
    sys.exit(main())
