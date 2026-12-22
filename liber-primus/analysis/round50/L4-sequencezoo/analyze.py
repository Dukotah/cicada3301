"""R50-L4 analysis: OEIS real sweep vs bar.json, and arithmetic zoo real vs zoo null.

    python3 analyze.py oeis    -> results_oeis.json, trial_best.csv.gz
    python3 analyze.py zoo     -> results_zoo.json
"""
import gzip
import json
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
D = os.path.join(HERE, "data")
CELLS = ["v_s-1_i0", "v_s-1_i1", "v_s+1_i0", "v_s+1_i1", "v-1_s-1_i0", "v-1_s-1_i1", "v-1_s+1_i0", "v-1_s+1_i1"]
REG = ["ENG", "LAT"]


def unpack(a):
    return dict(start=int(a // 10000000), offset=int(a // 10000 % 1000), reg=REG[int(a // 1000 % 10)],
                L=int(a % 1000))


def oeis():
    bar = json.load(open(os.path.join(HERE, "bar.json")))
    B = bar["BAR"]
    r = np.load(os.path.join(D, "real_merged.npz"))
    n = np.load(os.path.join(D, "null_merged.npz"))
    ids = json.load(open(os.path.join(D, "oeis_ids.json")))
    off = np.fromfile(os.path.join(D, "oeis_off.bin"), np.int64)
    lens = np.diff(off)
    best, arg = r["best"], r["arg"]
    nb = n["best"]
    flat = best.ravel()
    order = np.argsort(-flat)[:40]
    top = []
    for f in order:
        k, c = divmod(int(f), 8)
        d = dict(z=float(flat[f]), ids=ids[k][:5], n_ids=len(ids[k]), terms=int(lens[k]), cell=CELLS[c])
        d.update(unpack(arg[k, c]))
        top.append(d)
    lv = [5.0, 5.5, 6.0, 6.5, 7.0, 7.5, 8.0, B]
    tails = {("%.2f" % v): dict(real=int((flat >= v).sum()),
                                null_scaled=float((nb.ravel() >= v).sum() * flat.size / nb.size)) for v in lv}
    # power weighted by the real length distribution (detection rate interpolated over K)
    dk = {int(k): v for k, v in bar["detection_by_K"].items()}
    Ks = sorted(dk)
    w = np.interp(np.minimum(lens - 0, 200), Ks, [dk[k] for k in Ks], left=0.0)
    w[lens < 20] = 0
    res = dict(BAR=B, n_trials=int(flat.size), n_keys=int(best.shape[0]), real_max=float(flat.max()),
               null_max=float(nb.max()), null_trials=int(nb.size), crossers=int((flat >= B).sum()),
               real_max_per_cell=dict(zip(CELLS, map(float, best.max(0)))),
               null_max_per_cell=dict(zip(CELLS, map(float, nb.max(0)))),
               tails=tails, top40=top, length_weighted_power=float(w.mean()),
               real_q=[float(np.quantile(flat, q)) for q in (0.5, 0.9, 0.99, 0.999, 0.9999)],
               null_q=bar["null_q"],
               hist_bins="z bins of 0.05 from -10; rows intr0/intr1", hist_real=r["hist"].tolist(),
               hist_null=n["hist"].tolist(), decodes_real=int(r["hist"].sum()), decodes_null=int(n["hist"].sum()))
    json.dump(res, open(os.path.join(HERE, "results_oeis.json"), "w"), indent=1)
    with gzip.open(os.path.join(HERE, "trial_best.csv.gz"), "wt") as f:
        f.write("anum,n_dup,terms," + ",".join("z_" + c for c in CELLS) + ",argmax_packed_best_cell\n")
        for k in range(best.shape[0]):
            c = int(np.argmax(best[k]))
            f.write("%s,%d,%d,%s,%d\n" % (ids[k][0], len(ids[k]), lens[k],
                                          ",".join("%.2f" % x for x in best[k]), arg[k, c]))
    print(json.dumps({k: v for k, v in res.items() if not k.startswith("hist")}, indent=1)[:6000])


def zoo():
    R = np.load(os.path.join(D, "zoo_real.npz"))
    Nn = np.load(os.path.join(D, "zoo_null.npz"))
    names = list(R["names"])
    r, nu = R["out"], Nn["out"]          # (keys, starts, off, cell, reg, 3)
    starts = R["starts"]
    lc = R["lcaps"]
    out = {}
    for stat, ix in (("ioc", 2), ("ll", 0)):
        # null mean/sd per (start, intr, reg), pooled over keys, offsets, v/v-1, signs
        a = nu[..., ix]
        b = r[..., ix]
        zr = np.empty_like(b); zn = np.empty_like(a)
        for intr in (0, 1):
            cs = [c for c in range(8) if c % 2 == intr]
            m = a[:, :, :, cs, :].mean(axis=(0, 2, 3), keepdims=True)
            s = a[:, :, :, cs, :].std(axis=(0, 2, 3), keepdims=True) + 1e-9
            zn[:, :, :, cs, :] = (a[:, :, :, cs, :] - m) / s
            zr[:, :, :, cs, :] = (b[:, :, :, cs, :] - m) / s
        ok = lc >= 50                           # ignore starts with < 50 runes to the section end
        zr = zr[:, ok]; zn = zn[:, ok]
        bar = float(zn.max())
        flat = zr.reshape(len(names), -1)
        kbest = flat.max(1)
        o = np.argsort(-kbest)[:15]
        top = []
        for k in o:
            j = int(np.argmax(flat[k]))
            si, of, c, rg = np.unravel_index(j, zr.shape[1:])
            top.append(dict(seq=names[k], z=float(kbest[k]), start=int(starts[ok][si]), offset=int(of),
                            cell=CELLS[c], reg=REG[rg], L=int(r[k, np.nonzero(ok)[0][si], of, c, rg, 1]),
                            raw=float(r[k, np.nonzero(ok)[0][si], of, c, rg, ix])))
        out[stat] = dict(bar_null_max=bar, real_max=float(zr.max()), crossers=int((zr > bar).sum()),
                         n_decodes=int(zr.size), top15=top,
                         null_q=[float(np.quantile(zn, q)) for q in (0.5, 0.99, 0.9999)])
    out["n_sequences"] = len(names)
    out["sequences"] = names
    out["n_starts_scored"] = int((lc >= 50).sum())
    json.dump(out, open(os.path.join(HERE, "results_zoo.json"), "w"), indent=1)
    print(json.dumps({k: {kk: vv for kk, vv in v.items() if kk != "top15"} if isinstance(v, dict) else v
                      for k, v in out.items() if k != "sequences"}, indent=1))
    for st in ("ioc", "ll"):
        for t in out[st]["top15"][:5]:
            print(st, t)


if __name__ == "__main__":
    {"oeis": oeis, "zoo": zoo}[sys.argv[1]]()
