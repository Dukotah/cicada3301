"""R51-S1: aggregate out/*.txt into results.json (coverage per cell, passes, per-config z max / histograms).
    python -X utf8 aggregate.py
"""
import collections, glob, json, os, re
HERE = os.path.dirname(os.path.abspath(__file__))
cells = collections.OrderedDict()
for fn in sorted(glob.glob(os.path.join(HERE, "out", "*.txt"))):
    txt = open(fn).read()
    if "SUMMARY" not in txt:
        continue
    pre = os.path.basename(fn)[:-4].rsplit("_", 1)[0]      # e.g. shA_py27, iid_d48
    summ = [l for l in txt.splitlines() if l.startswith("SUMMARY")][0]
    lo = int(re.search(r"lo=(\d+)", summ).group(1)); hi = int(re.search(r"hi=(\d+)", summ).group(1))
    c = cells.setdefault(pre, dict(chunks=0, seeds=0, ranges=[], passes=[], configs={}, sg_tests=[0, 0], survive_hist=None))
    c["chunks"] += 1; c["seeds"] += hi - lo; c["ranges"].append([lo, hi])
    c["passes"] += [l for l in txt.splitlines() if l.startswith("PASS")]
    if "multi" in summ:
        c["exhausted"] = c.get("exhausted", 0) + int(re.search(r"exhausted=(\d+)", summ).group(1))
        for l in txt.splitlines():
            if l.startswith("CFG"):
                nm = l.split()[1]; zm = float(re.search(r"zmax=([-\d.]+)", l).group(1))
                sz = int(re.search(r"seed_zmax=(\d+)", l).group(1))
                h = [int(x) for x in l.split("zhist=")[1].split(",")]
                d = c["configs"].setdefault(nm, dict(zmax=-99, seed_zmax=None, zhist=[0] * 40))
                if zm > d["zmax"]: d["zmax"], d["seed_zmax"] = zm, sz
                d["zhist"] = [a + b for a, b in zip(d["zhist"], h)]
    else:
        c["sg_tests"][0] += int(re.search(r"interval_tests=(\d+)", summ).group(1))
        c["sg_tests"][1] += int(re.search(r"bin_tests=(\d+)", summ).group(1))
        h = [int(x) for x in summ.split("survive_hist=")[1].split(",")]
        c["survive_hist"] = h if c["survive_hist"] is None else [a + b for a, b in zip(c["survive_hist"], h)]
for c in cells.values():
    rs = sorted(c["ranges"]); merged = []
    for a, b in rs:
        if merged and merged[-1][1] == a: merged[-1][1] = b
        else: merged.append([a, b])
    c["ranges"] = merged
    c["crossers"] = [p for p in c["passes"] if "z=" in p and float(p.split("z=")[1]) >= 10]
    if c["survive_hist"]:
        c["max_words_survived_interval"] = max(i for i, v in enumerate(c["survive_hist"]) if v)
out = dict(cells=cells,
           totals=dict(seeds_sh=sum(c["seeds"] for k, c in cells.items() if k.startswith("sh")),
                       seeds_sg=sum(c["seeds"] for k, c in cells.items() if not k.startswith("sh")),
                       crossers=sum(len(c["crossers"]) for c in cells.values()),
                       sg_stage1_passes=sum(len(c["passes"]) for k, c in cells.items() if not k.startswith("sh"))))
for f in ("plant_s1.json", "validate_sh2.json", "nulls.json"):
    p = os.path.join(HERE, f)
    if os.path.exists(p): out[f] = json.load(open(p))
json.dump(out, open(os.path.join(HERE, "results.json"), "w"), indent=1)
for k, c in cells.items():
    zs = {n: round(d["zmax"], 2) for n, d in c["configs"].items()}
    print(k, c["seeds"], c["ranges"], "passes", len(c["passes"]), "crossers", len(c["crossers"]), zs or c.get("max_words_survived_interval"))
print(out["totals"])
