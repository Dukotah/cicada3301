"""R50-L4 power: plant held-out English/Latin under key-skip with a REAL OEIS keystream truncated to K terms, at a
real LP2 start (real previous-rune filter context), and score the correct key exactly as the sweep does
(max over ENG/LAT register z, offset 0, correct cell).  Also records IoC*29 of the decode for comparison.

    python3 power.py [reps]     -> power.json
"""
import json
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import zoolib as Z  # noqa: E402
import run_scan as RS  # noqa: E402

TEXTS = ["EN_MODERN_ho", "EN_KJV_ho", "LP1_REAL_ho", "LATIN_ho"]
KS = [20, 30, 40, 60, 100]


def main():
    reps = int(sys.argv[1]) if len(sys.argv) > 1 else 60
    ct, starts, lm, _ = Z.load()
    keys, off = Z.oeis_keys()
    lens = np.diff(off)
    mu, sd = Z.load_calib()
    corp = np.load(os.path.join(Z.D, "corp.npz"))
    rng = np.random.default_rng(50407)
    out = {}
    for K in KS:
        pool = np.nonzero(lens >= K)[0]
        for tx in TEXTS:
            T = corp[tx].astype(np.int64)
            for intr in (0, 1):
                zs, Ls, iocs, rawL = [], [], [], []
                for _ in range(reps):
                    ki = int(rng.choice(pool))
                    key = keys[off[ki]:off[ki] + K].astype(np.int64)
                    s = int(rng.choice([-1, 1]))
                    st = int(rng.choice(starts[(starts > 0) & (starts + 210 < len(ct))]))
                    a = int(rng.integers(0, len(T) - 400))
                    c, _ = Z.encrypt_keyskip(T[a:a + 400], key, s, int(ct[st - 1]), intr=bool(intr))
                    c2 = ct.copy()
                    c2[st:st + len(c)] = c
                    kk, oo = Z.pack([key.astype(np.int8)])
                    best, arg, _, _ = Z.scan(c2, np.array([st], np.int32), lm, kk, oo, 0, 1, 1, RS.LCAP, RS.LMIN,
                                             RS.W, 1, 0, mu.ravel(), sd.ravel(), abz=RS.ABZ)
                    cell = (1 if s > 0 else 0) * 2 + intr
                    zs.append(float(best[0, cell]))
                    Ls.append(int(arg[0, cell] % 1000))
                    _, _, cnt, _ = Z.decode(c2, st, key, 0, s, 0, intr, lm, 0, RS.LCAP, counts=True)
                    t = cnt.sum()
                    iocs.append(float(29 * (cnt * (cnt - 1)).sum() / max(1, t * (t - 1))))
                    rawL.append(len(c))
                key_ = f"K{K}_{tx}_intr{intr}"
                out[key_] = dict(K=K, text=tx, intr=intr, reps=reps, z=zs, L=Ls, ioc=iocs, plant_len=rawL,
                                 z_median=float(np.median(zs)), z_p10=float(np.quantile(zs, 0.1)),
                                 L_median=float(np.median(Ls)))
                print(key_, "z med %.2f p10 %.2f  L med %.0f  ioc med %.2f" % (
                    np.median(zs), np.quantile(zs, 0.1), np.median(Ls), np.median(iocs)), flush=True)
    json.dump(out, open(os.path.join(HERE, "power.json"), "w"))


if __name__ == "__main__":
    main()
