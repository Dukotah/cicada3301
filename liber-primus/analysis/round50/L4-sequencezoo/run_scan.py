"""R50-L4 OEIS skip-aware sweep driver (WSL python3).

    python3 run_scan.py calib            # null mean/sd of per-rune LM loglik by (register, intr, L) -> data/calib.npz
    python3 run_scan.py null  [workers]  # random keys, OEIS length distribution, NULL_FRAC of the real key count
    python3 run_scan.py real  [workers]  # all unique OEIS residue keys
    python3 run_scan.py merge null|real  # -> data/<mode>_merged.npz + summary json

Blocks of BLK keys are written to data/out_<mode>/blk_<i>.npz (resume = skip existing blocks); progress in
progress_<mode>.txt.  Parameters are frozen in PREREG.md.
"""
import json
import os
import sys
import time
from multiprocessing import Pool

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import zoolib as Z  # noqa: E402

OFFMAX = 3       # sequence offsets 0,1,2 (drop 0-2 leading terms)
LCAP = 200
LMIN = 16
W = 4
INTR_MAX = 1
VM1_MAX = 1
ABZ = 1.0        # two-stage: continue past the first LMIN runes only if z16 >= ABZ (PREREG addendum)
BLK = 1000
NULL_FRAC = 1.0
SEED_NULL = 50404
SEED_CAL = 50401


def keyset(mode):
    keys, off = Z.oeis_keys()
    if mode == "real":
        return keys, off
    lens = np.diff(off)
    rng = np.random.default_rng(SEED_NULL)
    n = int(len(lens) * NULL_FRAC)
    L = rng.choice(lens, n)
    return Z.pack([rng.integers(0, 29, l).astype(np.int8) for l in L])


def calib():
    ct, starts, lm, _ = Z.load()
    rng = np.random.default_rng(SEED_CAL)
    kl = [rng.integers(0, 29, rng.integers(LMIN, LCAP + 12)).astype(np.int8) for _ in range(20000)]
    keys, off = Z.pack(kl)
    _, _, _, acc = Z.scan(ct, starts, lm, keys, off, 0, len(kl), 1, LCAP, LMIN, W, INTR_MAX, 0, calib=True)
    n, s1, s2 = acc[..., 0], acc[..., 1], acc[..., 2]
    mu = np.where(n > 0, s1 / np.maximum(n, 1), 0)
    sd = np.sqrt(np.maximum(s2 / np.maximum(n, 1) - mu ** 2, 1e-12))
    # smooth sparse ends: carry nearest well-populated L
    for r in range(2):
        for i in range(2):
            good = np.nonzero(n[r, i] >= 500)[0]
            for L in range(Z.LMAXZ):
                if n[r, i, L] < 500:
                    g = good[np.argmin(np.abs(good - L))]
                    mu[r, i, L] = mu[r, i, g]
                    sd[r, i, L] = sd[r, i, g] * (np.sqrt(g / L) if L > 0 and L < g else 1.0)
    np.savez(os.path.join(Z.D, "calib.npz"), mu=mu, sd=sd, n=n)
    rows = {f"reg{r}_intr{i}": {str(L): [round(float(mu[r, i, L]), 4), round(float(sd[r, i, L]), 4), int(n[r, i, L])]
                                for L in (16, 20, 30, 40, 60, 100, 150, 200)} for r in range(2) for i in range(2)}
    json.dump(rows, open(os.path.join(HERE, "calib_summary.json"), "w"), indent=1)
    print(json.dumps(rows, indent=1))


_G = {}


def _init(mode):
    ct, starts, lm, _ = Z.load()
    keys, off = keyset(mode)
    mu, sd = Z.load_calib()
    _G.update(ct=ct, starts=starts, lm=lm, keys=keys, off=off, mu=mu.ravel(), sd=sd.ravel(), mode=mode)


def _blk(b):
    g = _G
    out = os.path.join(Z.D, "out_" + g["mode"], "blk_%05d.npz" % b)
    if os.path.exists(out):
        return b, 0.0
    k0 = b * BLK
    k1 = min(k0 + BLK, len(g["off"]) - 1)
    t = time.time()
    best, arg, hist, _ = Z.scan(g["ct"], g["starts"], g["lm"], g["keys"], g["off"], k0, k1, OFFMAX, LCAP, LMIN, W,
                                INTR_MAX, VM1_MAX, g["mu"], g["sd"], abz=ABZ)
    np.savez(out + ".tmp.npz", best=best, arg=arg, hist=hist, k0=k0, k1=k1)
    os.replace(out + ".tmp.npz", out)
    return b, time.time() - t


def sweep(mode, workers):
    os.makedirs(os.path.join(Z.D, "out_" + mode), exist_ok=True)
    _, off = keyset(mode)
    nb = (len(off) - 1 + BLK - 1) // BLK
    t0 = time.time()
    done = 0
    with Pool(workers, initializer=_init, initargs=(mode,)) as P:
        for b, dt in P.imap_unordered(_blk, range(nb)):
            done += 1
            with open(os.path.join(HERE, "progress_%s.txt" % mode), "w") as f:
                f.write("%s blocks %d/%d elapsed %.0fs last %.1fs\n" % (mode, done, nb, time.time() - t0, dt))


def merge(mode):
    d = os.path.join(Z.D, "out_" + mode)
    fs = sorted(os.listdir(d))
    best, arg, hist = [], [], 0
    for f in fs:
        z = np.load(os.path.join(d, f))
        best.append(z["best"]); arg.append(z["arg"]); hist = hist + z["hist"]
    best = np.concatenate(best); arg = np.concatenate(arg)
    np.savez(os.path.join(Z.D, mode + "_merged.npz"), best=best, arg=arg, hist=hist)
    print(mode, best.shape, "max", best.max(), "decodes(hist)", int(hist.sum()))


if __name__ == "__main__":
    m = sys.argv[1]
    if m == "calib":
        calib()
    elif m in ("null", "real"):
        sweep(m, int(sys.argv[2]) if len(sys.argv) > 2 else 2)
    elif m == "merge":
        merge(sys.argv[2])
