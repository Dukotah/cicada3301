"""T3b: length-weighted OEIS power (L4 analyze.py rule: interp of detection over K at each real key's length,
lens<20 -> 0) for each plaintext representation, from t3_power_5103.json; plus L4's own power.json for reference;
plus bar uncertainty: GPD vs exponential tail on the null trial maxima (null_merged.npz) and bootstrap of the bar."""
import json, os
import numpy as np
from scipy import stats
L4 = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "round50", "L4-sequencezoo")
off = np.fromfile(os.path.join(L4, "data", "oeis_off.bin"), np.int64); lens = np.diff(off)
P = json.load(open("t3_power_5103.json"))
BAR = 8.362660924362736
def wpow(det):
    Ks = sorted(det); w = np.interp(np.minimum(lens, 200), Ks, [det[k] for k in Ks], left=0.0); w[lens < 20] = 0
    return float(w.mean())
out = {"length_weighted_power": {}}
for tx in ("EN_MODERN_ho", "EN_DIG_ho", "EN_LET_ho", "LP1_REAL_ho"):
    for v in ("W4_es", "W4_noes", "W8_es", "W8_noes"):
        det = {int(k.split("_")[0][1:]): P[k][v]["det"] for k in P if k.endswith(tx)}
        out["length_weighted_power"]["%s/%s" % (tx, v)] = round(wpow(det), 3)
    out["early_stop_changed_any_trial_" + tx] = int(sum(np.sum(np.array(P[k]["W4_es"]["z"]) != np.array(P[k]["W4_noes"]["z"])) for k in P if k.endswith(tx)))
    out["frac_true_z_lt_1_" + tx] = float(np.mean([np.mean(np.array(P[k]["W4_noes"]["z"]) < 1) for k in P if k.endswith(tx)]))
pw = json.load(open(os.path.join(L4, "power.json")))
for intr in (0, 1):
    for tx in ("EN_MODERN_ho", "EN_KJV_ho", "LP1_REAL_ho", "LATIN_ho"):
        det = {v["K"]: float(np.mean(np.array(v["z"]) >= BAR)) for k, v in pw.items() if v["text"] == tx and v["intr"] == intr}
        out["length_weighted_power"]["L4_power.json/%s/intr%d" % (tx, intr)] = round(wpow(det), 3)
# effect of the bar: detection vs bar for letter-wise
zl = {int(k.split("_")[0][1:]): np.array(P[k]["W4_es"]["z"]) for k in P if k.endswith("EN_LET_ho")}
zm = {int(k.split("_")[0][1:]): np.array(P[k]["W4_es"]["z"]) for k in P if k.endswith("EN_MODERN_ho")}
# null tail: exponential (L4) vs GPD on top 1 %
z = np.load(os.path.join(L4, "data", "null_merged.npz"))["best"].ravel(); z = z[z > -1e8]
N_REAL = 312897 * 8
u = np.quantile(z, 0.99); ex = z[z > u] - u; pu = (z > u).mean()
c, loc, sc = stats.genpareto.fit(ex, floc=0)
bar_gpd = u + stats.genpareto.isf(0.05 / (N_REAL * pu), c, 0, sc)
lam = 1 / ex.mean(); bar_exp = u + np.log(N_REAL * pu / 0.05) / lam
rng = np.random.default_rng(5)
bs = []
for _ in range(300):
    e = rng.choice(ex, len(ex)); cc, _, ss = stats.genpareto.fit(e, floc=0)
    bs.append((u + np.log(N_REAL * pu / 0.05) * e.mean(), u + stats.genpareto.isf(0.05 / (N_REAL * pu), cc, 0, ss)))
bs = np.array(bs)
# empirical check: expected number of null exceedances of 7.0 / 7.5 in 832k under each fit vs observed
obs = {t: int((z >= t).sum()) for t in (6.0, 6.5, 7.0, 7.5)}
pred_exp = {t: float(len(z) * pu * np.exp(-lam * (t - u))) for t in obs}
pred_gpd = {t: float(len(z) * pu * stats.genpareto.sf(t - u, c, 0, sc)) for t in obs}
out["bar"] = dict(n_null=int(len(z)), u=float(u), exp_bar=float(bar_exp), gpd_shape=float(c), gpd_bar=float(bar_gpd),
                  exp_bar_boot_95=np.quantile(bs[:, 0], [.025, .975]).tolist(), gpd_bar_boot_95=np.quantile(bs[:, 1], [.025, .975]).tolist(),
                  null_exceed_obs=obs, null_exceed_pred_exp=pred_exp, null_exceed_pred_gpd=pred_gpd)
for nm, b in (("exp", bar_exp), ("gpd", bar_gpd), ("gpd_hi", float(np.quantile(bs[:, 1], .975)))):
    out["bar"]["power_EN_LET_at_%s_bar" % nm] = round(wpow({K: float((v >= b).mean()) for K, v in zl.items()}), 3)
    out["bar"]["power_EN_MODERN_at_%s_bar" % nm] = round(wpow({K: float((v >= b).mean()) for K, v in zm.items()}), 3)
out["oeis_length_mix"] = {"lt30": float((lens < 30).mean()), "30_39": float(((lens >= 30) & (lens < 40)).mean()), "ge40": float((lens >= 40).mean())}
print(json.dumps(out, indent=1))
json.dump(out, open("t3_weight.json", "w"), indent=1)
