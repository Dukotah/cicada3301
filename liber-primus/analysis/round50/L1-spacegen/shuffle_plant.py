"""UNSHUFFLE addendum: (1) null mu0/sd0 of adjacent length-class MI over random permutations of a length multiset;
(2) positive control: English word lengths counted in LETTERS (L3's finding) shuffled by each generator's exact
Fisher-Yates with a hidden TIME seed; ./sh must recover the seed in a 20,000-seed window. Writes shuffle_plant.json.
    python -X utf8 shuffle_plant.py
"""
import json
import math
import os
import random
import re
import subprocess

import numpy as np

import common as C

HERE = C.HERE
WD = "/mnt/c/Users/dukot/projects/cicada3301/liber-primus/analysis/round50/L1-spacegen"
ENV = dict(os.environ, MSYS_NO_PATHCONV="1")
rng = np.random.default_rng(2896)


def mi(c):
    c = np.asarray(c)
    j = np.zeros((8, 8))
    np.add.at(j, (c[:-1], c[1:]), 1)
    m = len(c) - 1
    A = j.sum(1, keepdims=True); B = j.sum(0, keepdims=True)
    nz = j > 0
    return float(np.sum(j[nz] / m * np.log(j[nz] * m / (A @ B)[nz])))


def null(lens, k=20000):
    c = np.minimum(np.asarray(lens), 8) - 1
    v = np.array([mi(rng.permutation(c)) for _ in range(k)])
    return float(v.mean()), float(v.std()), float(np.max((v - v.mean()) / v.std()))


# --- generators' exact shuffles (Python reference implementations)
def shuf_py27(x, seed):
    r = random.Random(seed)            # int seed: init_by_array, same as 2.7; random() identical
    x = list(x)
    for i in reversed(range(1, len(x))):
        j = int(r.random() * (i + 1))  # 2.7's shuffle (3.x uses _randbelow; NOT used here)
        x[i], x[j] = x[j], x[i]
    return x


def glibc_stream(seed, n):
    r = [0] * (344 + n)
    s = seed or 1
    r[0] = s
    for i in range(1, 31):
        hi, lo = divmod(r[i - 1], 127773)
        w = 16807 * lo - 2836 * hi
        r[i] = w + 2147483647 if w < 0 else w
    for i in range(31, 34):
        r[i] = r[i - 31]
    for i in range(34, 344 + n):
        r[i] = (r[i - 31] + r[i - 3]) & 0xFFFFFFFF
    return [(v & 0xFFFFFFFF) >> 1 for v in r[344:]]


def shuf_php5(x, seed):
    x = list(x)
    st = glibc_stream(seed, len(x))
    k = 0
    n_left = len(x)
    while True:
        n_left -= 1
        if n_left == 0:
            break
        j = int((n_left + 1.0) * (st[k] / 2147483648.0)); k += 1
        if j != n_left:
            x[n_left], x[j] = x[j], x[n_left]
    return x


def shuf_perl(x, seed):
    x = list(x)
    s = ((seed & 0xFFFFFFFF) << 16) | 0x330E
    index = len(x)
    while index > 1:
        s = (s * 0x5DEECE66D + 0xB) & 0xFFFFFFFFFFFF
        sw = int(s / 2.0 ** 48 * index)
        index -= 1
        x[sw], x[index] = x[index], x[sw]
    return x


SH = {"py27": shuf_py27, "glibc": shuf_php5, "d48": shuf_perl}


def sh(gen, lo, hi, fn, mu, sd, z):
    r = subprocess.run(["wsl", "-d", "Ubuntu", "--", "bash", "-c", f"cd {WD} && ./sh {gen} {lo} {hi} {fn} {mu} {sd} {z} 1"],
                       capture_output=True, text=True, env=ENV)
    return r.stdout


if __name__ == "__main__":
    out = {}
    LP2 = C.lengths()
    mu, sd, zmx = null(LP2)
    out["lp2_null"] = dict(mu0=mu, sd0=sd, max_z_in_20000_perms=zmx, observed_z=(mi(np.minimum(LP2, 8) - 1) - mu) / sd)
    print(out["lp2_null"], flush=True)
    txt = open(os.path.join(C.LP, "data", "keys", "self_reliance.txt"), encoding="utf-8", errors="ignore").read()
    words = [len(w) for w in re.findall(r"[A-Za-z]+", txt)]
    plants = []
    prng = random.Random(4242)
    for gen in ("py27", "glibc", "d48"):
        for t in range(2):
            st = prng.randrange(0, len(words) - 2896)
            true = words[st:st + 2896]
            pm, ps, _ = null(true, 3000)
            ztrue = (mi(np.minimum(true, 8) - 1) - pm) / ps
            seed = prng.randrange(1325376000, 1391212800)
            printed = SH[gen](true, seed)
            open(os.path.join(HERE, "plant_sh.txt"), "w").write("\n".join(map(str, printed)))
            lo = seed - prng.randrange(100, 19900)
            o = sh(gen, lo, lo + 20000, "plant_sh.txt", pm, ps, 4.5)
            passes = [l.split() for l in o.splitlines() if l.startswith("PASS")]
            summ = [l for l in o.splitlines() if l.startswith("SUMMARY")]
            rec = dict(gen=gen, seed=seed, z_true_order=ztrue, window=[lo, lo + 20000],
                       recovered=any(int(p[2]) == seed for p in passes),
                       wrong_passes=[" ".join(p) for p in passes if int(p[2]) != seed],
                       hit=[" ".join(p) for p in passes if int(p[2]) == seed], summary=summ[0][:160] if summ else o[:300])
            plants.append(rec)
            print(rec, flush=True)
    out["plants"] = plants
    json.dump(out, open(os.path.join(HERE, "shuffle_plant.json"), "w"), indent=1)
