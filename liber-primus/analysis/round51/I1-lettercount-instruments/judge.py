"""R51 I1: fit the paired null (null14_stream.jsonl) -> bar14, then judge pipeline_raw.jsonl and screen_power.json.
bar14(L, rel, N) = R41 bar of record(L, rel, N) + [Gumbel bar(panel-14 survivors) - Gumbel bar(panel-12 survivors)] (PREREG,
primary), R41/R34 tailfit (exponential POT above the 90th pct).  Bootstrap SE of the shift (200 resamples).
-> null14.json, results.json (pipeline + screen summary)"""
import json, math, os, sys, importlib.util
import numpy as np
sys.dont_write_bytecode = True
HERE = os.path.dirname(os.path.abspath(__file__))
AN = os.path.abspath(os.path.join(HERE, "..", ".."))
sp = importlib.util.spec_from_file_location("fit34", os.path.join(AN, "round34", "I1-v3-null", "fit.py")); FIT = importlib.util.module_from_spec(sp); sp.loader.exec_module(FIT)
sys.path.insert(0, os.path.join(AN, "round34", "I1-v3-null"))
from bars_v3 import bar_v3
A = -math.log1p(-0.01)
NS = {"N=1e6": 1e6, "N=131786": 131786}
RELS = ("keyskip1", "keyskip2")


def gbar(v, N):
    f = FIT.tailfit(v); return f["u"] + f["beta"] * math.log(f["p_u"]) + f["beta"] * math.log(N / A)


def wilson(k, n, z=1.96):
    if n == 0: return [0, 1]
    p = k / n; d = 1 + z * z / n; c = (p + z * z / (2 * n)) / d; h = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d
    return [round(c - h, 4), round(c + h, 4)]


rows = [json.loads(l) for l in open(os.path.join(HERE, "null14_stream.jsonl"))]
rng = np.random.default_rng(5108)
null = {"n_survivors": {p: sum(r["panel"] == p for r in rows) for p in (12, 14)}, "cells": {}}
BAR14 = {}
for rel in RELS:
    for L, key in ((120, rel), (240, rel + "_240")):
        v12 = np.array([r[key][0] for r in rows if r["panel"] == 12 and key in r])
        v14 = np.array([r[key][0] for r in rows if r["panel"] == 14 and key in r])
        reg14 = [r[key][1] for r in rows if r["panel"] == 14 and key in r]
        cell = {"n12": len(v12), "n14": len(v14), "median12": round(float(np.median(v12)), 4), "median14": round(float(np.median(v14)), 4),
                "q99_12": round(float(np.quantile(v12, .99)), 3), "q99_14": round(float(np.quantile(v14, .99)), 3),
                "max12": float(v12.max()), "max14": float(v14.max()),
                "argmax_new_register_frac14": round(float(np.mean([x >= 12 for x in reg14])), 4)}
        for nm, N in NS.items():
            if L == 240 and nm != "N=1e6": continue
            sh = gbar(v14, N) - gbar(v12, N)
            bs = [gbar(v14[rng.integers(0, len(v14), len(v14))], N) - gbar(v12[rng.integers(0, len(v12), len(v12))], N) for _ in range(200)]
            rec = bar_v3(N, L, rel, family="survivor12")
            cell[nm] = {"gumbel12_this_run": round(gbar(v12, N), 4), "gumbel14_this_run": round(gbar(v14, N), 4), "shift": round(sh, 4),
                        "shift_boot_se": round(float(np.std(bs, ddof=1)), 4), "bar_of_record12": round(rec, 4), "bar14": round(rec + sh, 4)}
            BAR14[(rel, L, nm)] = rec + sh
        null["cells"]["%s|L%d" % (rel, L)] = cell
null["harness_check_median12_L120_vs_R41"] = {rel: [null["cells"]["%s|L120" % rel]["median12"], {"keyskip1": 2.809, "keyskip2": 2.828}[rel]] for rel in RELS}
null["harness_check_pass_0.15"] = all(abs(a - b) <= 0.15 for a, b in null["harness_check_median12_L120_vs_R41"].values())
json.dump(null, open(os.path.join(HERE, "null14.json"), "w"), indent=1)
print(json.dumps(null, indent=1))

# ---------------- pipeline
P = [json.loads(l) for l in open(os.path.join(HERE, "pipeline_raw.jsonl"))] if os.path.exists(os.path.join(HERE, "pipeline_raw.jsonl")) else []
pipe = {}
for src in ("EN_LETTER", "KJV_LETTER", "LA_LETTER", "EN_DIGRAPH"):
    for rel in RELS:
        rr = [r for r in P if r["source"] == src and r["rel"] == rel]
        if not rr: continue
        c = {"n": len(rr), "with_skip_head24": round(float(np.mean([r["with_skip_head24"] for r in rr])), 3)}
        for L in (120, 240):
            for tag, n, bar in (("standing", 12, bar_v3(1e6, L, rel, family="survivor12")), ("with_letter_regs", 14, BAR14[(rel, L, "N=1e6")])):
                scr = [r["screen%d" % n] for r in rr]; pm = np.array([r["p%d_%d" % (n, L)] for r in rr])
                ok = [s and p >= bar for s, p in zip(scr, pm)]
                regs = [r["reg%d_%d" % (n, L)] for r in rr]
                c["%s|L%d" % (tag, L)] = {"bar_N1e6": round(bar, 4), "screen_pass": int(sum(scr)), "path_pass": int(sum(ok)), "power": round(sum(ok) / len(rr), 4),
                                          "wilson95": wilson(int(sum(ok)), len(rr)), "median_pmax": round(float(np.median(pm)), 3), "min_pmax": round(float(pm.min()), 3),
                                          "median_margin": round(float(np.median(pm) - bar), 3), "q10_margin": round(float(np.quantile(pm, .1) - bar), 3),
                                          "median_recovery": round(float(np.median([r["rec%d_%d" % (n, L)] for r in rr])), 4),
                                          "frac_pmax_ge_S2_claim_bar_7.6342": round(float(np.mean(pm >= 7.6342)), 4),
                                          "argmax_registers": {k: regs.count(k) for k in sorted(set(regs))}}
        pipe["%s|%s" % (src, rel)] = c
sp_ = json.load(open(os.path.join(HERE, "screen_power.json")))
res = {"lane": "round51/I1-lettercount-instruments", "date": "2026-12-21",
       "panel14_sha256": json.load(open(os.path.join(HERE, "out_build14.json")))["panel14_sha256"],
       "pf_v4_14": json.load(open(os.path.join(HERE, "frozen_op14.json")))["thr"],
       "calib_pf14": json.load(open(os.path.join(HERE, "calib_pf14.json"))),
       "screen_power": {k: {"pf_v4_12": v["pf_v4_12"]["power"], "pf_v4_14": v["pf_v4_14"]["power"], "frac_with_skip": v["frac_with_skip"],
                            "pf12_with_skip": v["pf_v4_12"]["with_skip_power"]} for k, v in sp_["cells"].items()},
       "null14": null, "pipeline": pipe}
for f in ("rerun_multiset.json", "rerun_skeleton.json", "rerun_composition.json", "drift.json"):
    p = os.path.join(HERE, f)
    if os.path.exists(p): res[f[:-5]] = json.load(open(p))
json.dump(res, open(os.path.join(HERE, "results.json"), "w"), indent=1)
for k, v in pipe.items():
    print(k, {t: (v[t]["power"], v[t]["median_margin"], v[t]["min_pmax"]) for t in v if "|L" in t})
