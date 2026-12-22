"""R50-L1 positive control: plant decoy spacing drawn by each generator x model with a hidden seed, then run the
SAME sg binary + thresholds over a 40,000-seed window containing the plant. Pass = the planted seed (and only it,
at the planted offset/test) is reported. Also runs each window on the real LP2 lengths? No: plants only. Writes
plant_results.json.   python -X utf8 plant.py
"""
import json
import os
import random
import subprocess

import numpy as np

import common as C

HERE = C.HERE
WD = "/mnt/c/Users/dukot/projects/cicada3301/liber-primus/analysis/round50/L1-spacegen"
ENV = dict(os.environ, MSYS_NO_PATHCONV="1")
GB = {"py27": 53, "mtg53": 53, "mt32": 32, "php5": 31, "d48": 48, "glibc": 31, "bash42": 15, "bash50": 15, "msvc": 15}
INT = {"mt32", "php5", "glibc", "bash42", "bash50", "msvc"}
rng = random.Random(330150)
LP2 = C.lengths()
vals, cnts = np.unique(LP2, return_counts=True)
P = cnts / cnts.sum()


def wsl(cmd):
    r = subprocess.run(["wsl", "-d", "Ubuntu", "--", "bash", "-c", f"cd {WD} && {cmd}"], capture_output=True,
                       text=True, env=ENV)
    return r.stdout


def keys(gen, seed, n):
    return [int(x) for x in wsl(f"./sg dump {gen} {seed} {n}").split()]


def make(gen, seed, model, n_or_off, corrupt):
    B = GB[gen]
    ks = keys(gen, seed, 4000)
    nr = np.random.default_rng(seed)
    out = []
    if model in ("interval", "mode1"):
        order = nr.permutation(len(vals))               # table in an arbitrary (random) order
        cdf = np.cumsum(P[order])
        off = n_or_off if model == "interval" else 0
        p = off
        for w in range(2896):
            u = ks[p] / 2.0 ** B
            L = int(vals[order][min(np.searchsorted(cdf, u, side="right"), len(cdf) - 1)])
            out.append(L)
            p = p + 1 if model == "interval" else p + 1 + L
            if p >= len(ks):
                break
    else:
        n = n_or_off
        tab = nr.choice(vals, size=n, p=P)
        for w in range(2896):
            k = ks[w]
            b = (k % n) if model == "modbin" else (k * n) >> B
            out.append(int(tab[b]))
    if corrupt:
        for _ in range(corrupt):        # mis-transcribed lengths inside the tested prefix
            i = nr.integers(0, 60)
            out[i] = int(out[i] + (1 if out[i] < 3 else -1))
    return out


cases = []
for gen in GB:
    T0, T1 = 1325376000, 1391212800
    cases.append((gen, rng.randrange(T0, T1), "interval", rng.randrange(0, 16), 0))
    cases.append((gen, rng.randrange(T0, T1), "interval", 0, 1))
    cases.append((gen, rng.randrange(T0, T1), "bin", rng.choice([12, 23, 37, 64, 100]), 0))
    if gen in INT:
        cases.append((gen, rng.randrange(T0, T1), "modbin", rng.choice([16, 29, 50]), 0))
cases.append(("py27", rng.randrange(1325376000, 1391212800), "mode1", 0, 0))
cases.append(("php5", rng.randrange(1325376000, 1391212800), "mode1", 0, 0))

results = []
for gen, seed, model, par, corrupt in cases:
    L = make(gen, seed, model, par, corrupt)
    fn = f"plant_tmp.txt"
    open(os.path.join(HERE, fn), "w").write("\n".join(map(str, L)))
    lo = seed - rng.randrange(1000, 39000)
    hi = lo + 40000
    mode = 1 if model == "mode1" else 0
    txt = wsl(f"./sg {gen} {lo} {hi} {fn} {mode} 16 1 1")
    passes = [l.split() for l in txt.splitlines() if l.startswith("PASS")]
    hit = [p for p in passes if int(p[2]) == seed]
    wrong = [p for p in passes if int(p[2]) != seed]
    rec = dict(gen=gen, seed=seed, model=model, param=par, corrupt=corrupt, window=[lo, hi],
               recovered=bool(hit), hit_lines=[" ".join(p) for p in hit][:6], wrong_seed_passes=len(wrong),
               summary=[l for l in txt.splitlines() if l.startswith("SUMMARY")][0][:200])
    results.append(rec)
    print(gen, model, par, corrupt, "recovered" if hit else "MISSED", "wrong:", len(wrong), flush=True)

tot = dict(n_cases=len(results), recovered=sum(r["recovered"] for r in results),
           wrong_seed_passes=sum(r["wrong_seed_passes"] for r in results),
           seeds_tested=40000 * len(results))
json.dump(dict(total=tot, cases=results), open(os.path.join(HERE, "plant_results.json"), "w"), indent=1)
print(tot)
