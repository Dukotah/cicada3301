#!/usr/bin/env python3
"""Lane 160b -- one process, one CuPy context, all the era lanes, resumable by construction.

Why this exists.  The four era sweeps were four Python processes.  Each one carries its own CuPy context, its own copy
of the bigram model and its own 235 MB key buffer, so the host side costs roughly 1.5 GB per lane and the WSL VM --
7 GB -- starts refusing new sessions while only a fraction of the GPU is actually busy (measured: `Wsl/Service/
WSAETIMEDOUT` on every management command while four lanes ran).  That is an operational fault with a measurable
cause, not bad luck: the thing being duplicated is host memory, and the lanes do not share anything except the card.

This driver keeps the same total GPU work and removes the duplication:

  * a lane spec is (name, family, lo, hi, red) and lives in a JSON checkpoint per lane;
  * the driver round-robins chunks across all lanes in one context, so the card is never idle between lanes;
  * after every chunk the lane's checkpoint is written atomically (write + rename), so a kill, a crash or a reboot
    loses at most one chunk (~2 s of work) and `--resume` continues from `next`, never from `lo`;
  * `--status` prints where every lane is without touching the GPU.

Interruption behaviour is the point, so it is explicit: a lane that already reached `hi` is skipped, a lane whose
checkpoint is missing starts at `lo`, and a checkpoint that cannot be parsed stops the driver instead of silently
restarting that lane from zero.

Usage:
  python3 lane_driver.py --specs specs.json [--resume] [--chunk 16384] [--status]
"""
from __future__ import annotations

import argparse
import json
import os
import sys
import time

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

import lane_continuous2 as lc            # noqa: E402
import lane_keyspace_batch as KB         # noqa: E402

N = 29


def atomic_json(path, obj):
    tmp = path + ".tmp"
    with open(tmp, "w", encoding="utf-8") as fh:
        json.dump(obj, fh)
    os.replace(tmp, path)


def load_lane(spec):
    path = os.path.join(HERE, spec["ckpt"])
    if not os.path.exists(path):
        st = {"lo": spec["lo"], "hi": spec["hi"], "next": spec["lo"], "best": -1e18, "best_seed": None,
              "flags": [], "counts": {}, "chunks": 0, "seconds": 0.0, "screened": 0, "survivors": 0,
              "pending": []}
    else:
        try:
            st = json.load(open(path, encoding="utf-8"))
        except Exception as e:
            raise SystemExit("checkpoint %s is unreadable (%s); refusing to restart the lane from lo" % (path, e))
    # checkpoints written by the older one-process-per-lane sweeps carry no name; the spec is the authority
    st["name"] = spec["name"]
    st["family"] = spec["family"]
    # the spec owns the window: widening `hi` in the spec extends a lane, and `next` still comes from the checkpoint
    st["lo"] = spec["lo"]
    st["hi"] = spec["hi"]
    st["ckpt"] = spec["ckpt"]
    st["red"] = spec.get("red", 0)
    st.setdefault("chunks", 0)
    st.setdefault("seconds", 0.0)
    st.setdefault("counts", {})
    st.setdefault("flags", [])
    return st


def keys_for(family, seeds, m, red):
    if family == "php":
        from lane_gpu_drift_kernel import php_keys_device
        return php_keys_device(seeds, m, red=red)
    if family == "php_php":
        from lane_gpu_drift_kernel import php_keys_device
        return php_keys_device(seeds, m, red=red, mode=1)
    if family == "py27":
        from lane_gpu_drift_kernel import py27_keys_device
        return py27_keys_device(seeds, m)
    if family == "glibc":
        from lane_gpu_drift_kernel import glibc_keys_device
        return glibc_keys_device(seeds, m)
    raise SystemExit("unknown family %r" % family)


# ---------------------------------------------------------------- periodic keystream deletion families
# The power audit (lane 196) measured this instrument at power 1.000 for the keyskip1 class it was
# built for, 0.265 for keyskip2, and 0.000 for `del2`/`del3` -- that is, a construction that throws
# away every k-th keystream rune is invisible here, not because it is undecidable but because the
# scan never generated that keystream. It is decidable: the deletion pattern is fixed, so the used
# sequence is just a fixed gather out of the generated one, and the same scan covers it at full
# power. A spec may carry "gap": k >= 2 to sweep the family "keystream minus every k-th rune".
_GAP_CACHE = {}


def _gap_columns(m, k):
    """Column indices of the keystream this family actually consumes (0-based, length m)."""
    key = (m, k)
    idx = _GAP_CACHE.get(key)
    if idx is None:
        idx = np.array([i + i // k for i in range(m)], dtype=np.int64)
        _GAP_CACHE[key] = idx
    return idx


def keys_with_gap(family, seeds, m, red, gap):
    if not gap or gap <= 1:
        return keys_for(family, seeds, m, red)
    idx = _gap_columns(m, gap)
    need = int(idx[-1]) + 4
    K = keys_for(family, seeds, need, red)
    return K[:, idx]



def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--specs", required=True)
    ap.add_argument("--chunk", type=int, default=8192)
    ap.add_argument("--prefix", type=int, default=1500,
                    help="screen on the first P runes and full-score only survivors (0 disables)")
    ap.add_argument("--prebar", type=float, default=5.0,
                    help="prefix z a seed must reach to be full-scored")
    ap.add_argument("--flush", type=int, default=512,
                    help="how many screened survivors to accumulate before a full-scoring batch")
    ap.add_argument("--flushmin", type=int, default=4,
                    help="also confirm a pending batch this small, so a single real survivor is never stranded")
    ap.add_argument("--flushchunks", type=int, default=64,
                    help="and confirm at least every this many chunks, however few survivors queued")
    ap.add_argument("--status", action="store_true")
    ap.add_argument("--budget", type=float, default=None, help="stop after this many seconds (default: run to completion)")
    args = ap.parse_args()

    specs = json.load(open(args.specs, encoding="utf-8"))
    lanes = [load_lane(s) for s in specs]

    if args.status:
        tot = 0
        for s in lanes:
            span = s["hi"] - s["lo"]
            done = min(max(0, s["next"] - s["lo"]), span)
            tot += span - done
            print("%-10s %-6s %12d/%12d  %6.2f%%  best %9.4f at %s  flags %d  chunks %d"
                  % (s["name"], s["family"], s["next"], s["hi"], 100.0 * done / max(1, span),
                     s["best"], s["best_seed"], len(s["flags"]), s["chunks"]))
        print("seeds left across lanes: %d" % tot)
        return 0

    import cupy as cp
    from lane_gpu_drift_kernel import score_kernel

    L2 = KB.model()
    C = [r for pg in lc.pages_unsolved() for r in pg]
    m = len(C) + 1400
    print("manifest %d runes, key width %d, %d lanes, chunk %d" % (len(C), m, len(lanes), args.chunk))

    t_start = time.time()
    for s in lanes:
        s["run_seeds"] = 0
        s["run_seconds"] = 0.0
    active = [s for s in lanes if s["next"] < s["hi"]]
    for s in lanes:
        if s["next"] >= s["hi"]:
            print("lane %-10s already finished at %d" % (s["name"], s["hi"]))
    if not active:
        print("nothing to do")
        return 0

    while active:
        for s in list(active):
            if s["next"] >= s["hi"]:
                active.remove(s)
                print("lane %-10s finished; best %.4f at %s" % (s["name"], s["best"], s["best_seed"]))
                continue
            lo = s["next"]
            hi = min(lo + args.chunk, s["hi"])
            t0 = time.time()
            # int64 then cast: a chunk that ends at 2**32 has no uint32 representation for its stop
            # value, so the naive `np.arange(lo, hi, dtype=np.uint32)` raises on the last chunk of a
            # full-range sweep.
            seeds = np.arange(lo, hi, dtype=np.int64).astype(np.uint32)
            Kg = keys_with_gap(s["family"], seeds, m, s.get("red", 0), s.get("gap", 1))
            if args.prefix and args.prefix < len(C) and "null_median" in s:
                # Screen on the first P runes; survivors queue up and are confirmed in batches, because a single row
                # costs 0.42 s (one GPU thread carries the whole 12 956-position chain alone) while 512 rows cost 0.60 s.
                sp = np.asarray(score_kernel(C[:args.prefix], Kg, L2))
                zp = (sp - float(np.median(sp))) / max(float(np.std(sp)), 1e-9)
                keep = np.flatnonzero(zp > args.prebar)
                s["screened"] = s.get("screened", 0) + int(seeds.size)
                s["survivors"] = s.get("survivors", 0) + int(keep.size)
                s.setdefault("pending", [])
                s["pending"].extend(int(x) for x in seeds[keep])
                s["best_op"] = s.get("best_op", "screened")
                sc = None
            else:
                sc = score_kernel(C, Kg, L2)
                s["pending"] = s.get("pending", [])
                s["best_op"] = "full"
            if "null_median" not in s:
                # the first chunk of every lane is full-scored, so the null is measured on the same statistic the
                # ledger records, never on screened values
                s["null_median"] = float(np.median(sc))
                s["null_sd"] = float(np.std(sc))
                print("lane %-10s null from first chunk (full-scored): median %.4f sd %.4f"
                      % (s["name"], s["null_median"], s["null_sd"]))
            if sc is not None:
                b = int(np.argmax(sc))
                if float(sc[b]) > s["best"]:
                    s["best"], s["best_seed"] = float(sc[b]), int(seeds[b])
                z = (sc - s["null_median"]) / max(s["null_sd"], 1e-9)
                for t in (5.0, 5.5, 6.0, 6.5, 7.0):
                    key = "%.1f" % t
                    s["counts"][key] = s["counts"].get(key, 0) + int((z > t).sum())
                if float(z.max()) > 5.0:
                    j = int(np.argmax(z))
                    s["flags"].append({"seed": int(seeds[j]), "score": float(sc[j]), "z": float(z[j])})
            s["since_flush"] = s.get("since_flush", 0) + 1
            pend_n = len(s.get("pending", []))
            # A real detection produces *one* survivor, so a flush rule that waits for 512 would strand it forever --
            # measured: 5 survivors in 14.3 M screened seeds, i.e. a 512-batch would never form.  Hence three triggers:
            # a full batch, a small non-empty batch, or a bounded number of chunks.  A 4-row confirmation costs ~0.45 s,
            # which at one per ~350 chunks is 0.6 % of the lane.
            if pend_n and (pend_n >= args.flush or pend_n >= args.flushmin
                           or s["since_flush"] >= args.flushchunks or s["next"] >= s["hi"]):
                pend = np.asarray(s["pending"], dtype=np.uint32)
                s["pending"] = []
                s["since_flush"] = 0
                Kgp = keys_with_gap(s["family"], pend, m, s.get("red", 0), s.get("gap", 1))
                scp = np.asarray(score_kernel(C, Kgp, L2))
                del Kgp
                bp = int(np.argmax(scp))
                if float(scp[bp]) > s["best"]:
                    s["best"], s["best_seed"] = float(scp[bp]), int(pend[bp])
                zp = (scp - s["null_median"]) / max(s["null_sd"], 1e-9)
                for t in (5.0, 5.5, 6.0, 6.5, 7.0):
                    key = "%.1f" % t
                    s["counts"][key] = s["counts"].get(key, 0) + int((zp > t).sum())
                if float(zp.max()) > 5.0:
                    jj = int(np.argmax(zp))
                    s["flags"].append({"seed": int(pend[jj]), "score": float(scp[jj]), "z": float(zp[jj])})
                print("lane %-10s confirmed %d queued survivors: best %.4f (%s)"
                      % (s["name"], pend.size, float(scp.max()), int(pend[bp])))
            s["next"] = int(seeds[-1]) + 1
            s["chunks"] = s.get("chunks", 0) + 1
            s["seconds"] = s.get("seconds", 0.0) + (time.time() - t0)
            s["run_seeds"] = s.get("run_seeds", 0) + int(seeds.size)
            s["run_seconds"] = s.get("run_seconds", 0.0) + (time.time() - t0)
            atomic_json(os.path.join(HERE, s["ckpt"]), s)
            del Kg
            # Deliberately *not* freeing the pool every chunk: measured at 0.19 s per chunk of churn that the timed
            # region never saw, which made the reported rate 5x the achieved one.  The pool reuses the 117 MB buffer
            # between chunks, and 8 GB holds every lane's working set at once.
            span = s["hi"] - s["lo"]
            done = s["next"] - s["lo"]
            wall = time.time() - t_start
            rate = s["run_seeds"] / max(s["run_seconds"], 1e-9)
            rate_wall = s["run_seeds"] / max(wall, 1e-9)
            eta = (s["hi"] - s["next"]) / max(1.0, rate_wall)
            surv = ""
            if s.get("screened"):
                surv = "  survivors %d/%d (%.3f%%)" % (s["survivors"], s["screened"],
                                                      100.0 * s["survivors"] / max(1, s["screened"]))
            print("%-10s %12d/%12d %6.2f%%  %.0f/s  best %9.4f (%s) flags %d  eta %.1f h%s"
                  % (s["name"], s["next"], s["hi"], 100.0 * done / max(1, span),
                     rate, s["best"], s["best_seed"], len(s["flags"]), eta / 3600.0, surv))
            sys.stdout.flush()
            if args.budget is not None and time.time() - t_start > args.budget:
                print("budget reached; checkpoints are current")
                return 0
    print("all lanes finished in %.1f h" % ((time.time() - t_start) / 3600.0))
    return 0


if __name__ == "__main__":
    sys.exit(main())
