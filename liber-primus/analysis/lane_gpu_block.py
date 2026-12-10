"""GPU block sweep with checkpointing: the space a CPU cannot reach in a week, in a day and a half.

Lane 74 verified the GPU port of the scorer bit-for-bit against the CPU and measured ~31,000 candidates/s at
B = 262,144 -- 63 times a single core.  This is the harness that turns that into a closed seed space: it walks
a contiguous seed range, keeps a checkpoint per chunk so a kill costs one chunk, and records every candidate
above a running threshold together with its z, because a sweep whose flags are not stored cannot be adjudicated
afterwards.

Nothing about the verdict is decided here.  The flags this writes are samples from the null tail; the
adjudication is the length rule in `lane_glibc_adjudicate.py`, and it is applied afterwards, not folded in.

Usage (WSL):
  python3 lane_gpu_block.py mt_init_genrand 0 4294967296 [--chunk 262144] [--ckpt path]

Resume is automatic: the checkpoint holds the next seed to examine and the best score so far.
"""
import json
import os
import sys
import time

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import lane_keyspace_batch as KB        # noqa: E402
import lane_gpu_scorer as G             # noqa: E402
import lane_gpu_py27 as PY27            # noqa: E402

N = KB.N
S = KB.S


def main():
    if len(sys.argv) < 4:
        print(__doc__)
        return 2
    gen = sys.argv[1]
    lo, hi = int(sys.argv[2]), int(sys.argv[3])
    chunk = 262144
    ckpt = os.path.join(HERE, f"gpu_block_{gen}.json")
    if "--chunk" in sys.argv:
        chunk = int(sys.argv[sys.argv.index("--chunk") + 1])
    if "--ckpt" in sys.argv:
        ckpt = sys.argv[sys.argv.index("--ckpt") + 1]

    import cupy as cp
    L2 = KB.model()
    n = 240
    seq = [r for pg in KB.lc.pages_unsolved() for r in pg][:n]

    # the null, measured in this process with this scorer, 256 keys -- the same convention as the CPU lanes
    rng = np.random.default_rng(7)
    Kb0 = rng.integers(0, N, size=(256, n + S + 2), dtype=np.int64)
    sc0 = G.score_gpu(seq, Kb0, L2, cp)
    mu, sd = float(np.mean(sc0)), float(np.std(sc0))

    start = lo
    best = (-1e9, None)
    flags = []
    if os.path.exists(ckpt):
        state = json.load(open(ckpt))
        start = state.get("next", lo)
        best = (state.get("best_score", -1e9), state.get("best_seed"))
        flags = state.get("flags", [])
        print(f"resuming at {start} (best so far {best[0]:+.4f} at {best[1]})", flush=True)

    print(f"{gen} block {lo}..{hi}, chunk {chunk}, null {mu:+.4f} +- {sd:.4f}", flush=True)
    t0 = time.time()
    done = start - lo
    while start < hi:
        seeds = np.arange(start, min(start + chunk, hi), dtype=np.int64)
        if gen == "py27_rr":
            Kb = np.zeros((len(seeds), n + S + 2), dtype=np.int64)
            Kb[:, :n] = cp.asnumpy(PY27.streams_cp(seeds.astype(np.uint32), n, cp))
        else:
            Kb = KB.gen_streams(gen, seeds, n + S + 2)
        sc = G.score_gpu(seq, Kb, L2, cp)
        j = int(np.argmax(sc))
        z = (float(sc[j]) - mu) / sd
        if sc[j] > best[0]:
            best = (float(sc[j]), int(seeds[j]))
        # store anything above a generous running threshold so adjudication has candidates to work with
        if z > 6.0:
            flags.append({"seed": int(seeds[j]), "score": float(sc[j]), "z": z})
        start = int(seeds[-1]) + 1
        done += len(seeds)
        if done % (chunk * 20) == 0:
            el = time.time() - t0
            print(f"  {done:>12d}/{hi - lo}, {done / el:8.0f}/s, best {best[0]:+.4f} "
                  f"(seed {best[1]}), z {(best[0] - mu) / sd:+.2f}, {len(flags)} flags", flush=True)
            json.dump({"next": start, "best_score": best[0], "best_seed": best[1], "flags": flags[-200:]},
                      open(ckpt, "w"))
    el = time.time() - t0
    json.dump({"next": start, "best_score": best[0], "best_seed": best[1], "flags": flags[-200:]},
              open(ckpt, "w"))
    print(f"done {done} seeds in {el:.0f}s = {done / el:.0f}/s; best {best[0]:+.4f} at seed "
          f"{best[1]}, z {(best[0] - mu) / sd:+.2f}; {len(flags)} flags above z 6 written to {ckpt}",
          flush=True)
    return 0


if __name__ == "__main__":
    sys.exit(main())
