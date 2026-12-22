"""R51-S1: per-config null of adjacent length-class MI (round45 w1lib.mi classes min(L,8)) under WRONG seeds,
i.e. independent uniform permutations WITHIN each unit (whole text = one unit). 20,000 perms per config.
Writes nulls.json and cfg_real.txt (the sh2 multi config file for real LP2).   python -X utf8 nulls.py
"""
import json, os
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__))
rng = np.random.default_rng(51001)

def mi(c):
    j = np.zeros((8, 8)); np.add.at(j, (c[:-1], c[1:]), 1)
    m = len(c) - 1; A = j.sum(1, keepdims=True); B = j.sum(0, keepdims=True); nz = j > 0
    return float(np.sum(j[nz] / m * np.log(j[nz] * m / (A @ B)[nz])))

def rd(fn): return [int(x) for x in open(os.path.join(HERE, fn)).read().split()]

def null(lens, units, k=20000):
    c = np.minimum(np.asarray(lens), 8) - 1
    bounds = list(zip(units, units[1:] + [len(c)]))
    v = np.empty(k)
    for t in range(k):
        y = c.copy()
        for a, b in bounds: y[a:b] = rng.permutation(y[a:b])
        v[t] = mi(y)
    return float(v.mean()), float(v.std()), float(((v - v.mean()) / v.std()).max()), float((mi(c) - v.mean()) / v.std())

CFGS = [("J_whole", "join", None, "whole"), ("J_sect_cont", "join", "sect", "cont"), ("J_sect_reseed", "join", "sect", "reseed"),
        ("J_page_cont", "join", "page", "cont"), ("S_whole", "split", None, "whole"), ("S_sect_cont", "split", "sect", "cont"),
        ("S_page_cont", "split", "page", "cont")]

def build(lenfile_by_conv, out_cfg, cache={}):
    lines, res = [], {}
    for nm, conv, u, md in CFGS:
        lf = lenfile_by_conv[conv]; uf = f"units_{u}_{conv}.txt" if u else "-"
        key = (lf, uf)
        if key not in cache:
            cache[key] = null(rd(lf), rd(uf) if u else [0])
        mu, sd, zmx, zobs = cache[key]
        res[nm] = dict(lenfile=lf, unitfile=uf, mode=md, mu0=mu, sd0=sd, max_z_20000=zmx, printed_order_z=zobs)
        lines.append(f"{nm} {lf} {uf} {md} {mu!r} {sd!r}")
    open(os.path.join(HERE, out_cfg), "w").write("\n".join(lines) + "\n")
    return res

if __name__ == "__main__":
    r = build({"join": "lens_join.txt", "split": "lens_split.txt"}, "cfg_real.txt")
    json.dump(r, open(os.path.join(HERE, "nulls.json"), "w"), indent=1)
    print(json.dumps(r, indent=1))
