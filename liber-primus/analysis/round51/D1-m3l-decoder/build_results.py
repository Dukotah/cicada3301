"""Collect part 1 + part 2 into results.json and trial_best.csv.gz (per family x start x sign x rmap best z)."""
import csv
import gzip
import json
import os

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "out")
bar = json.load(open(os.path.join(HERE, "BAR.json")))


def j(f):
    p = os.path.join(HERE, f)
    return json.load(open(p)) if os.path.exists(p) else None


res = dict(bar=bar, power_24_36=j("power_24_36.json"), power_60_240=j("power_60_240.json"), coin=j("coin_power.json"),
           pipeline_pc=j("pipeline_pc.json"), calib=j("calib.json"), families={})
rows = []
null = json.load(open(os.path.join(OUT, "null_F1.json")))
nh = np.sum([u["hist"] for u in null["units"].values()], axis=0)
bins = np.array(null["hist_bins"])
res["null"] = dict(trials=sum(u["n_trials"] for u in null["units"].values()),
                   max=max(u["best"]["best_z"] for u in null["units"].values()),
                   n_ge4=int(nh[bins[:-1] >= 4].sum()), n_ge3=int(nh[bins[:-1] >= 3].sum()))
crossers = []
for tag in ("F1", "F2", "F3", "F1la"):
    p = os.path.join(OUT, f"real_{tag}.json")
    if not os.path.exists(p):
        continue
    d = json.load(open(p))
    h = np.sum([u["hist"] for u in d["units"].values()], axis=0)
    n = sum(u["n_trials"] for u in d["units"].values())
    best = max(((k, u["best"]) for k, u in d["units"].items()), key=lambda x: x[1]["best_z"])
    top = sorted(((u["best"]["best_z"], k) for k, u in d["units"].items()), reverse=True)[:5]
    res["families"][tag] = dict(units=len(d["units"]), trials=n, best_unit=best[0], best=best[1], top5=top,
                                n_ge4=int(h[bins[:-1] >= 4].sum()), n_ge3=int(h[bins[:-1] >= 3].sum()))
    for k, u in d["units"].items():
        for r in u["rows"]:
            rows.append([tag, k, r.get("start"), r.get("s"), r.get("rmap", "id"), r["best_z"],
                         r.get("best_off", r.get("phrase", "")), r["n"]])
            if r["best_z"] > bar["bar"]:
                crossers.append([tag, k, r])
res["crossers"] = crossers
res["T_run"] = sum(f["trials"] for f in res["families"].values())
json.dump(res, open(os.path.join(HERE, "results.json"), "w"), indent=1)
with gzip.open(os.path.join(HERE, "trial_best.csv.gz"), "wt", newline="") as f:
    w = csv.writer(f)
    w.writerow(["family_group", "unit", "start", "sign", "rmap", "best_z", "best_offset_or_phrase", "n_trials"])
    w.writerows(rows)
print(json.dumps({k: v for k, v in res["families"].items()}, indent=1))
print("null", res["null"], "T_run", res["T_run"], "crossers", len(crossers))
