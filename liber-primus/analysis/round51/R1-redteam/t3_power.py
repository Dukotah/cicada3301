"""T3 (run under WSL python3): re-measure R50-L4 OEIS power with their own zoo.so pipeline, varying ONLY
(i) early stop (abz=1.0 as configured vs off), (ii) beam W=4 (as run) vs 8, (iii) plaintext representation:
EN_MODERN_ho (their plants, digraph GP via detectors), EN_DIG (same words, l3lib digraph) and EN_LET
(same words, one rune per Latin letter = the plaintext Round 50 itself says LP2 uses).
Identical plant (key, sign, start, text offset) across all variants of a rep.  intr=0 cells only.
Bar = 8.3627 (bar.json).  Usage: python3 t3_power.py [reps] [seed]"""
import json, os, sys
import numpy as np
L4 = "/mnt/c/Users/dukot/projects/cicada3301/liber-primus/analysis/round50/L4-sequencezoo"
sys.path.insert(0, L4)
import zoolib as Z
import run_scan as RS
SCR = os.environ.get("R1_CORPUS", "/mnt/c/Users/dukot/AppData/Local/Temp/claude/s/464848423963/scratchpad/corp")
BAR = 8.362660924362736
reps = int(sys.argv[1]) if len(sys.argv) > 1 else 60
seed = int(sys.argv[2]) if len(sys.argv) > 2 else 5103
ct, starts, lm, _ = Z.load(); keys, off = Z.oeis_keys(); lens = np.diff(off)
mu, sd = Z.load_calib()
corp = dict(np.load(os.path.join(Z.D, "corp.npz")))
corp.update(dict(np.load(os.path.join(SCR, "t3_plants.npz"))))
TEXTS = ["EN_MODERN_ho", "EN_DIG_ho", "EN_LET_ho", "LP1_REAL_ho"]
VARS = {"W4_es": (4, 1.0), "W4_noes": (4, -1000.0), "W8_es": (8, 1.0), "W8_noes": (8, -1000.0)}
rng = np.random.default_rng(seed)
out = {}
for K in (20, 30, 40, 60, 100):
    pool = np.nonzero(lens >= K)[0]
    for tx in TEXTS:
        T = corp[tx].astype(np.int64); res = {v: [] for v in VARS}
        for _ in range(reps):
            ki = int(rng.choice(pool)); key = keys[off[ki]:off[ki] + K].astype(np.int64)
            s = int(rng.choice([-1, 1]))
            st = int(rng.choice(starts[(starts > 0) & (starts + 210 < len(ct))]))
            a = int(rng.integers(0, len(T) - 400))
            c, _ = Z.encrypt_keyskip(T[a:a + 400], key, s, int(ct[st - 1]), intr=False)
            c2 = ct.copy(); c2[st:st + len(c)] = c
            kk, oo = Z.pack([key.astype(np.int8)])
            cell = (1 if s > 0 else 0) * 2
            for v, (W, abz) in VARS.items():
                best, arg, _, _ = Z.scan(c2, np.array([st], np.int32), lm, kk, oo, 0, 1, 1, RS.LCAP, RS.LMIN,
                                         W, 0, 0, mu.ravel(), sd.ravel(), abz=abz)
                res[v].append(float(best[0, cell]))
        k_ = "K%d_%s" % (K, tx)
        out[k_] = {v: dict(z=z, det=float(np.mean(np.array(z) >= BAR)), z_med=float(np.median(z)),
                           frac_z_lt_1=float(np.mean(np.array(z) < 1.0))) for v, z in res.items()}
        print(k_, {v: (round(d["det"], 3), round(d["z_med"], 2)) for v, d in out[k_].items()}, flush=True)
json.dump(out, open("t3_power_%d.json" % seed, "w"))
