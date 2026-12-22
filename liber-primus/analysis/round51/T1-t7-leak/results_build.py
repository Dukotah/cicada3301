"""Collect lane outputs into results.json."""
import json
L = lambda f: json.load(open(f))
t7 = L("t7_results.json"); q2 = L("q2_results.json"); lk = L("leak_results.json")
A = t7["A"]
out = dict(
    lane="R51-T1 T7+LEAK", date="2026-12-21", prereg_sha256=open("prereg.sha256").read().split()[0],
    Q1=dict(
        verdict="DOES NOT REPRODUCE (pre-registered rule: every condition p_T7 < 0.01)",
        homogeneous=t7["homogeneous"], positive_control=t7["positive_control"], equivalence=t7["equiv"],
        A_max=max((v["p_T7"], k) for k, v in A.items()), A_pooled_hits=sum(round(v["p_T7"] * v["n"]) for v in A.values()),
        A_pooled_reps=sum(v["n"] for v in A.values()), A_cv_range=[min(v["cv1000_mean"] for v in A.values()), max(v["cv1000_mean"] for v in A.values())],
        B={k: dict(p_T7=v["p_T7"], cv1000=v["cv1000_mean"], D_mean=v["D_mean"]) for k, v in t7["B"].items()},
        pools=t7["pools"],
        C={k: dict(p_T7=v["p_T7"], cv1000=v["cv1000_mean"]) for k, v in t7["C"].items()},
        D_leak_inside_words={k: dict(p_T7=v["p_T7"], D_mean=v["D_mean"]) for k, v in t7["D"].items()},
        D_note="q was set from (86 - rho*W/29)*29/(n-W), but the coin leak also applies at non-reset word starts, so realised D is 86-110 (not exactly 86). Irrelevant to the verdict (all p_T7 <= 0.001).",
        stretch=t7["stretch_note"], stretch_P_le2_fixed="see RESULTS.md (np.math missing; recomputed there)",
        exploratory=dict(sparse_LP2_multiset=L("explore_sparse.json"), contrast=L("explore_contrast.json"),
                         noreset_stretch=L("explore_noreset.json"), partial_reset_stretch=L("explore_partial.json"),
                         changepoint_fit=L("explore_cpfit.json"))),
    Q2=dict(verdict="NO MATCH: no D-compatible procedure predicts a detectable profile; the only profile-matching ones (Latin mod-26 + transliteration) are excluded by D and unigram",
            LP2=q2 | {"uni_chi": lk["LP2"]["uni_chi"]},
            candidates={k: {a: b for a, b in v.items()} | {"D_q005": lk["cands"][k]["D_q005"], "D_q995": lk["cands"][k]["D_q995"]} for k, v in q2["cands"].items()}))
out["Q2"]["LP2"].pop("cands", None)
json.dump(out, open("results.json", "w"), indent=1)
print("ok")
