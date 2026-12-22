"""Descriptive stage 2 for unshuffle z>=7 passers: re-derive the unshuffled order in Python (independent of sh.c),
recompute MI z, and the prose signature acf1 z (English windows: -5.7..-11, phaseA2.json). Writes sh_stage2.json."""
import glob, json, os, random
import numpy as np
import common as C, shuffle_plant as S
L = list(C.lengths()); n = len(L)
rng = np.random.default_rng(9)
def unshuf_py27(y, seed):
    r = random.Random(seed); J = [int(r.random() * (i + 1)) for i in reversed(range(1, n))]
    x = list(y)
    for k in range(n - 2, -1, -1):
        i = n - 1 - k; x[i], x[J[k]] = x[J[k]], x[i]
    return x
def acf(x): x = np.array(x, float); return np.corrcoef(x[:-1], x[1:])[0, 1]
nul = [acf(rng.permutation(L)) for _ in range(2000)]; m, s = np.mean(nul), np.std(nul)
mu0, sd0 = 0.008555094369545529, 0.0017387190169980051
rows = []
for f in sorted(glob.glob(os.path.join(C.HERE, "out", "shuf_*.txt"))):
    for l in open(f):
        if l.startswith("PASS"):
            _, g, sd, z = l.split()
            if g != "py27": continue
            x = unshuf_py27(L, int(sd))
            assert sorted(x) == sorted(L)
            rows.append(dict(gen=g, seed=int(sd), z_sh=float(z[2:]),
                             z_python=(S.mi(np.minimum(x, 8) - 1) - mu0) / sd0, acf1_z=(acf(x) - m) / s))
json.dump(rows, open(os.path.join(C.HERE, "sh_stage2.json"), "w"), indent=1)
for r in rows: print(r)
