"""Collect sweep outputs (out/*.txt), stage-2 any stage-1 passer on 1,024 words, write results.json.
    python -X utf8 aggregate.py
"""
import glob
import json
import os
import re
import subprocess

import numpy as np

import common as C

HERE = C.HERE
WD = "/mnt/c/Users/dukot/projects/cicada3301/liber-primus/analysis/round50/L1-spacegen"
ENV = dict(os.environ, MSYS_NO_PATHCONV="1")
GB = {"py27": 53, "mtg53": 53, "mt32": 32, "php5": 31, "d48": 48, "glibc": 31, "bash42": 15, "bash50": 15, "msvc": 15}
LP2 = C.lengths()
SHUF = np.array([int(x) for x in open(os.path.join(HERE, "shuf_lengths.txt")).read().split()])


def keys(gen, seed, n):
    r = subprocess.run(["wsl", "-d", "Ubuntu", "--", "bash", "-c", f"cd {WD} && ./sg dump {gen} {seed} {n}"],
                       capture_output=True, text=True, env=ENV)
    return [int(x) for x in r.stdout.split()]


def interval_E(u, L):
    o = np.argsort(np.array(u, dtype=object).astype(float), kind="stable")
    s = L[o]
    return int(1 + np.sum(s[1:] != s[:-1]) - len(set(L.tolist())))


def stage2(line, lens, nw=1024):
    p = line.split()
    gen, seed, mode, test, n, off = p[1], int(p[2]), p[3], p[4], int(p[5]), int(p[6])
    ks = keys(gen, seed, 8 * nw + 64)
    L = lens[:nw]
    if test == "interval":
        if mode == "mode0":
            idx = [off + w for w in range(nw)]
        else:
            idx, q = [], off
            for w in range(nw):
                idx.append(q); q += 1 + int(L[w])
        return dict(line=line, stat="E", value=interval_E([ks[i] for i in idx], L))
    tab, V = {}, 0
    for w in range(nw):
        k = ks[off + w]
        b = k % n if test == "modbin" else (k * n) >> GB[gen]
        if b not in tab:
            tab[b] = L[w]
        elif tab[b] != L[w]:
            V += 1
    return dict(line=line, stat="V", value=V)


cells = {}
shcells = {}
shpass = []
passes = []
for f in sorted(glob.glob(os.path.join(HERE, "out", "*.txt"))):
    name = os.path.basename(f)[:-4]
    txt = open(f).read()
    sm = [l for l in txt.splitlines() if l.startswith("SUMMARY")]
    if not sm:
        continue
    m = dict(re.findall(r"(\w+)=([^ ]+)", sm[0]))
    cell = re.sub(r"_\d+$", "", name)
    if cell.startswith("shuf_"):
        zh = np.array([int(x) for x in sm[0].split("=")[-1].split(",")])
        c = shcells.setdefault(cell, dict(gen=m["gen"], seeds=0, ranges=[], passes_z7=0, zmax=-99, seed_zmax=None,
                                          zhist_floor_zplus10=np.zeros(40, dtype=np.int64)))
        c["seeds"] += int(m["hi"]) - int(m["lo"]); c["ranges"].append([int(m["lo"]), int(m["hi"])])
        c["passes_z7"] += int(m["passes"]); c["zhist_floor_zplus10"] += zh
        if float(m["zmax"]) > c["zmax"]:
            c["zmax"] = float(m["zmax"]); c["seed_zmax"] = int(m["seed_zmax"])
        for l in txt.splitlines():
            if l.startswith("PASS"):
                z = float(l.split("z=")[1])
                shpass.append(dict(cell=cell, line=l, z=z, crosser=z >= 10))
        continue
    c = cells.setdefault(cell, dict(gen=m["gen"], mode=int(m["mode"]), OI=int(m["OI"]), OB=int(m["OB"]),
                                    seeds=0, ranges=[], interval_tests=0, bin_tests=0, stage1_passes=0,
                                    survive_hist=np.zeros(65, dtype=np.int64)))
    c["seeds"] += int(m["hi"]) - int(m["lo"])
    c["ranges"].append([int(m["lo"]), int(m["hi"])])
    c["interval_tests"] += int(m["interval_tests"])
    c["bin_tests"] += int(m["bin_tests"])
    c["stage1_passes"] += int(m["passes"])
    c["survive_hist"] += np.array([int(x) for x in m["survive_hist"].split(",")])
    for l in txt.splitlines():
        if l.startswith("PASS"):
            passes.append((cell, l))

stage2_rows = []
crossers = []
for cell, l in passes:
    lens = SHUF if cell.startswith("null") else LP2
    r = stage2(l, lens)
    r["cell"] = cell
    r["crosser"] = r["value"] <= 12
    stage2_rows.append(r)
    if r["crosser"] and not cell.startswith("null"):
        crossers.append(r)

for c in cells.values():
    h = c["survive_hist"]
    c["interval_max_words_survived"] = int(np.max(np.nonzero(h)[0])) if h.sum() else None
    c["interval_frac_survive_ge16"] = float(h[16:].sum() / max(h.sum(), 1))
    c["survive_hist"] = h.tolist()
    # merge ranges
    rs = sorted(c["ranges"])
    mr = []
    for a, b in rs:
        if mr and a <= mr[-1][1]:
            mr[-1][1] = max(mr[-1][1], b)
        else:
            mr.append([a, b])
    c["ranges"] = mr

for c in shcells.values():
    c["zhist_floor_zplus10"] = c["zhist_floor_zplus10"].tolist()
crossers += [p for p in shpass if p["crosser"]]
out = dict(unshuffle_cells=shcells, unshuffle_passes=shpass, cells=cells, stage1_pass_lines=[l for _, l in passes], stage2=stage2_rows, crossers=crossers,
           total_seeds=sum(c["seeds"] for k, c in cells.items() if not k.startswith("null")),
           total_interval_tests=sum(c["interval_tests"] for k, c in cells.items() if not k.startswith("null")),
           total_bin_tests=sum(c["bin_tests"] for k, c in cells.items() if not k.startswith("null")))
json.dump(out, open(os.path.join(HERE, "sweep_results.json"), "w"), indent=1)
for k, c in cells.items():
    print(f"{k:16s} seeds={c['seeds']:>11,} itests={c['interval_tests']:>13,} btests={c['bin_tests']:>13,} "
          f"pass1={c['stage1_passes']} maxsurv={c['interval_max_words_survived']}")
for k, c in shcells.items():
    print(f"{k:16s} seeds={c['seeds']:>11,} z>=7: {c['passes_z7']}  zmax={c['zmax']:.2f} @ {c['seed_zmax']}")
print("stage-1 passes:", len(passes), "crossers:", len(crossers))
