"""R49-T1 aiming test.
(1) Blind-spot proof: a correct-key decode of a rune-TRANSPOSED plaintext scores at noise on the standing panel-R36.
(2) Power: the order-free IoC recognizer recovers ordered and transposed plants, all 12 registers, under key-skip.
(3) Null: wrong-key (uniform random keystream) beam decodes of the REAL LP2 heads at L = 120 and 240.
Writes aim.json.
"""
import json
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
R49 = os.path.dirname(HERE)
sys.path.insert(0, R49)
import r49lib as L                      # noqa: E402
import t1lib as T                       # noqa: E402

sys.path.insert(0, os.path.join(L.LP, "analysis", "round19", "I2"))
import adjudicate as A                  # noqa: E402

N = 29
W = 8


def mix_logf(C):
    u = np.mean([L.unigram(C[r][0]) for r in L.REGISTERS if len(C[r][0]) > 5000], axis=0)
    return np.log(u)


def main():
    C = L.corpora()
    logf = mix_logf(C)
    PAN = A.Panel(os.path.join(L.LP, "data", "panels", "panel-r36.npz"))
    S = L.lp2_structure()
    ct = S["ct"]
    rng = np.random.default_rng(49101)
    key = T.numeric_streams(30000)["phi_primes"]
    out = {"W": W, "plants": [], "null": {}}
    for reg in L.REGISTERS:
        ho = C[reg][1]
        if len(ho) < 3000:
            ho = np.concatenate([C[reg][0], C[reg][1]])
        for Lx in (120, 240):
            rec = {"ordered": [], "transposed": [], "panel_z_ordered": [], "panel_z_transposed": []}
            for rep in range(10):
                o = rng.integers(0, len(ho) - Lx - 1)
                pt = ho[o:o + Lx].copy()
                for kind in ("ordered", "transposed"):
                    p = pt if kind == "ordered" else rng.permutation(pt)
                    off = int(rng.integers(0, 20000))
                    s = int(rng.choice([-1, 1]))
                    c, _ = L.encrypt_keyskip(p, key[off:], sign=s)
                    ioc, _, _ = T.decode_ioc(c, key, off, s, Lx, W, logf)
                    rec[kind].append(float(ioc))
                    # what the standing instrument sees on the TRUE plaintext order
                    res = A.adjudicate(p, pan=PAN)
                    rec["panel_z_" + kind].append(float(res.get("pmax", res.get("z_max", np.nan)))
                                                  if isinstance(res, dict) else float("nan"))
            out["plants"].append(dict(register=reg, L=Lx, **{k: v for k, v in rec.items()}))
            print(reg, Lx, "ioc ord", np.round(np.median(rec["ordered"]), 3), "trans",
                  np.round(np.median(rec["transposed"]), 3), "panel ord/trans",
                  np.round(np.median(rec["panel_z_ordered"]), 2), np.round(np.median(rec["panel_z_transposed"]), 2),
                  flush=True)
    # null on real LP2 heads: 55 page starts + 8 section starts, random keys
    starts = sorted(set(S["page_starts"]) | set(S["sect_starts"]))
    for Lx in (120, 240):
        vals = []
        for rep in range(400):
            k = rng.integers(0, N, 4 * Lx)
            st = starts[rep % len(starts)]
            s = 1 if rep % 2 else -1
            vals.append(T.decode_ioc(ct[st:st + Lx], k, 0, s, Lx, W, logf)[0])
        v = np.array(vals)
        out["null"][str(Lx)] = dict(mean=float(v.mean()), sd=float(v.std()), max=float(v.max()),
                                    q999=float(np.quantile(v, 0.999)), n=len(v))
        print("null", Lx, out["null"][str(Lx)], flush=True)
    json.dump(out, open(os.path.join(HERE, "aim.json"), "w"), indent=1)


if __name__ == "__main__":
    main()
