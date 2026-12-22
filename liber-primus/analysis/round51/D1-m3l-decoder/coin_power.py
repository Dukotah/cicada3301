"""Coordinator request (R1 red team): power of D1 / B1 / B0 when the plaintext is letter-wise but the filter is the
COIN model (global anti-repeat filter, NOT reset at word starts; a would-be doublet is rejected w.p. s = 0.8075, else
kept), i.e. D1's M3L assumptions (doublet => word start; no skip at word starts) are FALSE.  Known key, held-out EN.
Null mu/sd/bars reused from power_24_36.json / power_60_240.json (same decoders, same LP2 random-key nulls).
Also: part-2 pipeline positive control with coin plants scored against the real BAR.json.  -> coin_power.json"""
import json
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
os.environ.setdefault("D1_LS", "24")
import power as P  # noqa: E402
import m3l as M  # noqa: E402

SCOIN = 0.8075
rng = np.random.default_rng(5252)


def encrypt_coin(words, key, s=-1, j0=0, sc=SCOIN):
    c = []
    j = j0
    last = -1
    for w in words:
        for p in w:
            while True:
                v = (p + s * key[j]) % 29
                j += 1
                if v != last or rng.random() >= sc:
                    break
            c.append(v)
            last = v
    return np.array(c, dtype=np.int64)


def main():
    pw = {}
    for f in ("power_24_36.json", "power_60_240.json"):
        pw.update(json.load(open(os.path.join(HERE, f)))["L"])
    out = dict(s_coin=SCOIN, L={})
    NPL = 80
    for L in (24, 36, 60, 120, 240):
        res = pw[str(L)]
        zs = {k: [] for k in ("D1", "B1", "B0")}
        ndbl_in = 0
        for _ in range(NPL):
            ws = M.heldout_words("en", M.EN[rng.integers(4)])
            w = M.plant_words(ws, L, rng)
            K = rng.integers(0, 29, 5 * L)
            c = encrypt_coin(w, K)[:L]
            ws_ = np.zeros(L, bool)
            ws_[np.cumsum([0] + [len(x) for x in w])[:-1][np.cumsum([0] + [len(x) for x in w])[:-1] < L]] = True
            d = np.flatnonzero(c[1:] == c[:-1]) + 1
            ndbl_in += int((~ws_[d]).sum())
            for name in ("D1", "B1"):
                zs[name].append((P.dec(name, c, K) - res[name]["null_mu"]) / res[name]["null_sd"])
            zs["B0"].append((P.b0_score(c, K)[0] - res["B0"]["null_mu"]) / res["B0"]["null_sd"])
        row = {}
        for k, v in zs.items():
            v = np.array(v)
            row[k] = dict(median_z=float(np.median(v)), q10_z=float(np.quantile(v, .1)),
                          power_T1e7=float((v > res[k]["bar_T1e7"]).mean()),
                          m3l_median_z=res[k]["plant_en"]["median_z"])
        row["in_word_doublets_per_plant"] = ndbl_in / NPL
        out["L"][str(L)] = row
        print(L, {k: (round(v["median_z"], 2), round(v["m3l_median_z"], 2), v["power_T1e7"]) for k, v in row.items()
                  if isinstance(v, dict)}, row["in_word_doublets_per_plant"], flush=True)
        json.dump(out, open(os.path.join(HERE, "coin_power.json"), "w"), indent=1)
    # part-2 pipeline PC with coin plants against the real bar
    import adj as A
    bar = json.load(open(os.path.join(HERE, "BAR.json")))["bar"]
    num = A.numeric()
    sts = A.starts()
    real = A.CT.copy()
    pcs = []
    for rep in range(8):
        name = ["phi_primes", "primes", "phi_primes_m1", "fibonacci"][rep % 4]
        key = num[name]
        st = int(sts[rng.integers(len(sts))])
        offs = A.f1_offsets(st)
        o = int(offs[rng.integers(len(offs))])
        s = int(rng.choice([-1, 1]))
        w = M.plant_words(M.heldout_words("en", M.EN[rng.integers(4)]), A.L, rng)
        c = encrypt_coin(w, key, s, j0=o)
        A.CT = real.copy()
        A.CT[st:st + A.L] = c[:A.L]
        r, _ = A.run_unit(key, st, offs, "en", ("id",))
        best = max(r, key=lambda x: x["best_z"])
        ok = best["best_off"] == o and best["s"] == s and best["best_z"] > bar
        pcs.append(dict(family=name, start=st, off=o, s=s, best=best, recovered_over_bar=bool(ok)))
        print("coinPC", name, st, o, s, "->", best["best_z"], best["best_off"], best["s"], ok, flush=True)
    A.CT = real
    out["pipeline_pc_coin"] = dict(cases=pcs, recovered=sum(x["recovered_over_bar"] for x in pcs), n=len(pcs), bar=bar)
    json.dump(out, open(os.path.join(HERE, "coin_power.json"), "w"), indent=1)


if __name__ == "__main__":
    main()
