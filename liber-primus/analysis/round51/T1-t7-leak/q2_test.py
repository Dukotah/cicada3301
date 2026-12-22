"""Q2 pre-registered profile test (PREREG.md): LLR of LP2's 28-bin non-zero lag-1 difference counts under each
non-flat candidate profile vs flat, multinomial null (100k), Holm; power by multinomial draws from the candidate."""
import json, numpy as np
from scipy.stats import chi2 as C2
rng = np.random.default_rng(5353)
R = json.load(open("leak_results.json")); nz = np.array(R["LP2"]["nz"]); Nn = int(nz.sum())
NULL = rng.multinomial(Nn, np.full(28, 1 / 28), size=100000)
e = Nn / 28; chi_null = ((NULL - e) ** 2 / e).sum(1); chi_obs = ((nz - e) ** 2 / e).sum()
out = dict(N_nz=Nn, flat_chi2=float(chi_obs), flat_chi2_p_asym=float(C2.sf(chi_obs, 27)),
           flat_chi2_p_mc=float((chi_null >= chi_obs).mean()),
           top=[(int(d) + 1, int(nz[d])) for d in np.argsort(-nz)[:3]], bottom=[(int(d) + 1, int(nz[d])) for d in np.argsort(nz)[:3]])
rows = {}
for k, v in R["cands"].items():
    pi = np.array(v["pi"]); M = v["n_diffs"]
    cs = float(((pi * M - M / 28) ** 2 / (M / 28)).sum()); pflat = float(C2.sf(cs, 27))
    D_ok = v["D_q005"] <= 86 <= v["D_q995"]
    row = dict(sim_flatness_chi2=cs, sim_flat_p=pflat, nonflat=pflat < 1e-3, D_mean=v["D_mean"], leak=v["leak"],
               D_ok=bool(D_ok), uni_chi_mean=v["uni_chi_mean"], uni_ok=bool(R["LP2"]["uni_chi"] <= v["uni_chi_q995"] and v["uni_chi_mean"] < 60),  # LP2 26.4; flat-unigram streams average ~27, q99.5 ~50,
               corr_dev_with_LP2=float(np.corrcoef(pi * 28 - 1, nz / e - 1)[0, 1]))
    if row["nonflat"]:
        w = np.log(pi * 28); llr_null = NULL @ w; llr = float(nz @ w)
        thr = np.quantile(llr_null, .95)
        alt = rng.multinomial(Nn, pi, size=20000) @ w
        row.update(LLR=llr, p=float((llr_null >= llr).mean()), power=float((alt > thr).mean()),
                   LLR_null_mean=float(llr_null.mean()), LLR_alt_mean=float(alt.mean()))
    rows[k] = row
tested = sorted([k for k in rows if "p" in rows[k]], key=lambda k: rows[k]["p"]); m = len(tested)
for i, k in enumerate(tested):
    rows[k]["holm_p"] = float(min(1, max(rows[t]["p"] * (m - j) for j, t in enumerate(tested[:i + 1]))))
    rows[k]["match"] = bool(rows[k]["D_ok"] and rows[k]["holm_p"] < 0.05 and rows[k]["power"] >= 0.5)
out["cands"] = rows
json.dump(out, open("q2_results.json", "w"), indent=1)
print(json.dumps({k: v for k, v in out.items() if k != "cands"}))
for k, r in rows.items():
    print("%-28s D=%6.1f leak=%.3f Dok=%d uni_ok=%d nonflat=%d corr=%+.2f %s" % (k, r["D_mean"], r["leak"], r["D_ok"], r["uni_ok"], r["nonflat"], r["corr_dev_with_LP2"],
          ("p=%.3f holm=%.3f power=%.2f" % (r["p"], r["holm_p"], r["power"])) if "p" in r else ""))
