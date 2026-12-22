"""R51 I1 M-A calibration: pf_v4_14 thresholds at per-relation FPR 0.0005 (R37 protocol: 2^18 wrong-key heads per ABI on
the real LP2 C[:24]; random 50/50 split, thresholds from the calibration half, FPR on the other).  Same run re-derives
pf_v4_12 thresholds as a harness check.  -> frozen_op14.json, calib_pf14.json"""
import json, time
import numpy as np
import r51h as H

t0 = time.time()
rng = np.random.default_rng(5101)
NPER = 1 << 19   # addendum A1: raised from 2^18 to R37's 2^19 after attempt 1 failed the +-0.15 check (calib_pf14_attempt1_failedcheck.json)
L = {12: {1: [], 2: []}, 14: {1: [], 2: []}}
for fam in ("bash4.2", "bash4.2_i32"):
    for s0 in range(0, NPER, 16384):
        seeds = H.I.seeds_for(fam, rng, 16384)
        K = H.I.heads_K(seeds, fam, 28)
        for n in (12, 14):
            for a in (1, 2):
                L[n][a].append(H.lse_heads(H.U, K, n, a))
    print(fam, round(time.time() - t0), flush=True)
out = {"n_heads": 2 * NPER, "per_relation_fpr": 0.0005}
split = rng.random(2 * NPER) < 0.5
fro = {}
for n in (12, 14):
    out[n] = {}
    for a in (1, 2):
        v = np.concatenate(L[n][a])
        t = float(np.quantile(v[split], 1 - 0.0005))
        out[n]["a%d" % a] = {"thr": t, "fpr_heldout": float((v[~split] > t).mean())}
    both = (np.concatenate(L[n][1]) > out[n]["a1"]["thr"]) | (np.concatenate(L[n][2]) > out[n]["a2"]["thr"])
    out[n]["total_fpr_heldout"] = float(both[~split].mean())
    out[n]["frozen_fpr_heldout_at_R37_thr"] = None
fz = H.FR["thr"]
b12 = (np.concatenate(L[12][1]) > fz["a1"]) | (np.concatenate(L[12][2]) > fz["a2"])
out["pf_v4_12_frozen_total_fpr_this_draw"] = float(b12.mean())
out["check_12_thr_within_0.15"] = all(abs(out[12]["a%d" % a]["thr"] - fz["a%d" % a]) <= 0.15 for a in (1, 2))
b14 = None
json.dump(out, open("calib_pf14.json", "w"), indent=1)
# addendum A1 (primary rule): matched FPR -- thr14_a = quantile of lse14 at the per-relation exceedance rate that the FROZEN
# pf_v4_12 thresholds realise on these same keys, so both screens have identical per-relation FPR on identical wrong keys.
out["matched"] = {}
for a in (1, 2):
    v12 = np.concatenate(L[12][a]); v14 = np.concatenate(L[14][a]); r = float((v12 > fz["a%d" % a]).mean())
    out["matched"]["a%d" % a] = {"frozen12_rate": r, "thr14": float(np.quantile(v14, 1 - r))}
mb = (np.concatenate(L[14][1]) > out["matched"]["a1"]["thr14"]) | (np.concatenate(L[14][2]) > out["matched"]["a2"]["thr14"])
out["matched"]["total_fpr_14"] = float(mb.mean())
json.dump(out, open("calib_pf14.json", "w"), indent=1)
fr14 = dict(H.FR); fr14["thr"] = {"a1": out["matched"]["a1"]["thr14"], "a2": out["matched"]["a2"]["thr14"]}
fr14.update({"panel": "analysis/round51/I1-lettercount-instruments/models/panel-r51-14.npz", "panel_sha256": H.lw.sha(H.lw.P14),
             "n_registers": 14, "fpr_measured": out["matched"]["total_fpr_14"],
             "calibration": "2^19 wrong-key heads per ABI (bash4.2, bash4.2_i32), real C[:24], matched to the frozen pf_v4_12 per-relation exceedance rate on the same keys (R51 I1 calib_pf14.py, addendum A1)"})
fr14.pop("fpr_heldout_wilson95", None)
json.dump(fr14, open("frozen_op14.json", "w"), indent=1)
print(json.dumps(out, indent=1), round(time.time() - t0))
