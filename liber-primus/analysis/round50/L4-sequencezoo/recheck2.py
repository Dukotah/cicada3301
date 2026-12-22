"""Re-check of the 27 zoo IoC crossers (all F-interrupter cells): F-excluded IoC, longer length, intr-off twin,
and the same statistic on 200 random keys at the same start/length/cell (key-matched control). -> recheck2.json"""
import json, os, sys
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import zoolib as Z, zoo_seq, run_zoo as RZ
ct, starts, lcaps, lm = RZ.setup(); zoo = zoo_seq.zoo(); rng = np.random.default_rng(50414)
def stats(key, st, of, s, vm1, intr, rg, L):
    ll, Ld, c, _ = Z.decode(ct, st, key, of, s, vm1, intr, lm, rg, L, W=4, counts=True)
    t = c.sum(); nf = c[1:]; tn = nf.sum()
    return dict(L=int(Ld), ioc=float(29 * (c * (c - 1)).sum() / (t * (t - 1))),
                ioc_noF=float(28 * (nf * (nf - 1)).sum() / (tn * (tn - 1))), F_frac=float(c[0] / t), ll=float(ll / Ld))
cases = [("diff[n]", 1874, 0, 1, 0, 1), ("diff[n]", 9640, 0, 1, 0, 1), ("p", 1207, 2, 1, 1, 0), ("p", 1207, 4, 1, 1, 0),
         ("p", 1207, 5, 1, 1, 0), ("sigma(p-1)", 9172, 5, 1, 1, 1)]
out = []
for nm, st, of, s, vm1, rg in cases:
    key = zoo[nm]; L = int(lcaps[list(starts).index(st)])
    row = dict(seq=nm, start=st, offset=of, sign=s, vm1=vm1, reg=["ENG", "LAT"][rg], section_L=L)
    row["intr1"] = stats(key, st, of, s, vm1, 1, rg, L)
    row["intr0_twin"] = stats(key, st, of, s, vm1, 0, rg, L)
    row["intr1_long3400"] = stats(key, st, of, s, vm1, 1, rg, 3400)
    row["intr0_long3400"] = stats(key, st, of, s, vm1, 0, rg, 3400)
    ctl = [stats(rng.integers(0, 29, len(key)), st, of, s, vm1, 1, rg, L) for _ in range(200)]
    row["random_key_ctl_intr1"] = {k: [float(np.mean([c[k] for c in ctl])), float(np.std([c[k] for c in ctl])),
                                       float(np.max([c[k] for c in ctl]))] for k in ("ioc", "ioc_noF", "F_frac")}
    out.append(row); print(json.dumps(row))
json.dump(out, open(os.path.join(HERE, "recheck2.json"), "w"), indent=1)
