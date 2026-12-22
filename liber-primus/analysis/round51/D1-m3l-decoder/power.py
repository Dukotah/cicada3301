"""Part 1: power of the M3L decoder (D1) vs the keyskip baseline (B1) and the standing beam_v3 (B0) on planted M3L
text with KNOWN key, and a candidate-key-family search (phi_primes at an unknown offset).  -> power.json"""
import json
import os
import sys
import time

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import m3l as M  # noqa: E402

os.environ.setdefault("BEAM_V3_PANEL", os.path.join(M.LP, "data", "panels", "panel-r36.npz"))
sys.path.insert(0, os.path.join(M.LP, "analysis", "round33", "I1-register-aware-beam"))
sys.path.insert(0, os.path.join(M.LP, "analysis", "round49", "T1-orderfree"))

FAST = "--fast" in sys.argv
LS = [int(x) for x in os.environ.get('D1_LS', '24,36,60,120,240').split(',')]
NNULL = int(os.environ.get("D1_NNULL", 3000 if FAST else 20000))
NPL = 40 if FAST else 150
NLA = 20 if FAST else 60
NB0 = int(os.environ.get("D1_NB0", 200 if FAST else 1500))
NFAM = int(os.environ.get("D1_NFAM", 10 if FAST else 40))
rng = np.random.default_rng(5151)

S = M.lp2()
CT = S["ct"]
HZB, HZC = M.hazard(S["lens"])
LMS = {"en_sp": M.lm("en", True), "en_nosp": M.lm("en", False), "la_sp": M.lm("latin", True)}
DEC = {   # name -> (lm, mode, lam_h, W)
    "D1": ("en_sp", 1, 0.0, 8),
    "D1h": ("en_sp", 1, 1.0, 8),
    "B1": ("en_nosp", 0, 0.0, 8),
    "D1la": ("la_sp", 1, 0.0, 8),
}


def dec(name, c, key, j0=0, s=-1, L=None):
    lmn, mode, lam, W = DEC[name]
    L = L or len(c)
    return M.decode_m3l(c, key, j0, s, L, W, LMS[lmn], M.IDENT, HZB, HZC, lam, mode, 3, 0, -1e18)[0]


def null_scores(name, L, n):
    lmn, mode, lam, W = DEC[name]
    out = []
    per = 100
    for _ in range(n // per):
        st = int(rng.integers(0, len(CT) - L))
        c = np.ascontiguousarray(CT[st:st + L])
        keys = rng.integers(0, 29, (per, 5 * L))
        v = np.zeros(per); ab = np.zeros(per, np.int64)
        M.sweep_keys(c, keys, 0, -1, L, W, LMS[lmn], M.IDENT, HZB, HZC, lam, mode, 3, 0, -1e18, v, ab)
        out.append(v)
    return np.concatenate(out)


def tail_bar(z, T, alpha=0.05):
    z = np.sort(z)
    t99 = np.quantile(z, 0.99)
    top = z[z > t99]
    beta = float((top - t99).mean())
    return float(t99 + beta * np.log(0.01 * T / alpha)), float(t99), beta


# ---- B0 (beam_v3)
_B = None


def b0_score(c, key, s=-1):
    global _B
    if _B is None:
        import beam_v3 as B
        _B = B
    r = _B.beam_decode_v3(list(map(int, c)), list(map(int, key)), 1, design="panel_max", sign=-s, beam_w=64)
    x = np.asarray(r["plain_idx"], dtype=np.int64)
    pan = _B.panel()
    mu, sd, _, _ = pan.cal(len(x))
    return float(((pan.raw(x) - mu) / sd).max()), x


def plant(reg, L):
    book = M.EN[rng.integers(4)] if reg == "en" else None
    ws = M.heldout_words(reg, book)
    w = M.plant_words(ws, L, rng)
    K = rng.integers(0, 29, 5 * L)
    c, _ = M.encrypt_m3l(w, K, -1)
    return c[:L], K, np.concatenate([np.array(x) for x in w])[:L]


def main():
    t0 = time.time()
    out = dict(config=dict(LS=LS, NNULL=NNULL, NPL=NPL, NLA=NLA, NB0=NB0, NFAM=NFAM, floor=M.FLOOR), L={})
    for L in LS:
        res = {}
        nulls = {}
        for name in DEC:
            z = null_scores(name, L, NNULL)
            nulls[name] = (z.mean(), z.std())
            zz = (z - z.mean()) / z.std()
            bar7, t99, beta = tail_bar(zz, 1e7)
            bar3k = tail_bar(zz, 3000)[0]
            res[name] = dict(null_mu=float(z.mean()), null_sd=float(z.std()), t99=t99, beta=beta, bar_T1e7=bar7,
                             bar_T3000=bar3k, q999=float(np.quantile(zz, 0.999)), null_max=float(zz.max()))
            print(L, name, "null", res[name], round(time.time() - t0), flush=True)
        # B0 null
        zb = []
        for _ in range(NB0):
            st = int(rng.integers(0, len(CT) - L))
            zb.append(b0_score(CT[st:st + L], rng.integers(0, 29, 5 * L))[0])
        zb = np.array(zb)
        zzb = (zb - zb.mean()) / zb.std()
        bar7, t99, beta = tail_bar(zzb, 1e7)
        res["B0"] = dict(null_mu=float(zb.mean()), null_sd=float(zb.std()), t99=t99, beta=beta, bar_T1e7=bar7,
                         q999=float(np.quantile(zzb, 0.999)), null_max=float(zzb.max()))
        nulls["B0"] = (zb.mean(), zb.std())
        print(L, "B0 null", res["B0"], round(time.time() - t0), flush=True)
        # plants
        for reg, n in (("en", NPL), ("la", NLA)):
            zs = {k: [] for k in list(DEC) + ["B0"]}
            acc = []
            for _ in range(n):
                c, K, pt = plant(reg, L)
                for name in DEC:
                    zs[name].append((dec(name, c, K) - nulls[name][0]) / nulls[name][1])
                zb0, xb = b0_score(c, K)
                zs["B0"].append((zb0 - nulls["B0"][0]) / nulls["B0"][1])
                p, _ = M.decode_path(c, K, 0, -1, L, 8, LMS["en_sp" if reg == "en" else "la_sp"], M.IDENT, HZB, HZC,
                                     0.0, 1, 3)
                acc.append(float((p == pt).mean()))
            for name, v in zs.items():
                v = np.array(v)
                bar = res[name]["bar_T1e7"]
                res[name]["plant_" + reg] = dict(median_z=float(np.median(v)), q10_z=float(np.quantile(v, .1)),
                                                 power_a1e3=float((v > res[name]["q999"]).mean()),
                                                 power_T1e7=float((v > bar).mean()),
                                                 margin_median=float(np.median(v) - bar))
            res["D1_acc_" + reg] = dict(median=float(np.median(acc)), frac_ge95=float(np.mean(np.array(acc) >= .95)))
            print(L, reg, {k: (round(res[k]["plant_" + reg]["median_z"], 2), res[k]["plant_" + reg]["power_T1e7"])
                           for k in zs}, res["D1_acc_" + reg], round(time.time() - t0), flush=True)
        # candidate-key-family search: phi_primes at unknown offset, 1500 offsets x 2 signs
        import t1lib as T1
        fam = T1.numeric_streams(1500 + 6 * L)["phi_primes"]
        offs = np.arange(1500, dtype=np.int64)
        for name in ("D1", "B1"):
            lmn, mode, lam, W = DEC[name]
            hit = 0
            zt = []
            for _ in range(NFAM):
                o = int(rng.integers(0, 1500))
                ws = M.heldout_words("en", M.EN[rng.integers(4)])
                w = M.plant_words(ws, L, rng)
                c, _ = M.encrypt_m3l(w, fam, -1, j0=o)
                c = np.ascontiguousarray(c[:L])
                best = (-1e9, None)
                for s in (-1, 1):
                    v = np.zeros(len(offs)); ab = np.zeros(len(offs), np.int64)
                    M.sweep_offsets(c, fam, offs, s, L, W, LMS[lmn], M.IDENT, HZB, HZC, lam, mode, 3, 0, -1e18, v, ab)
                    z = (v - nulls[name][0]) / nulls[name][1]
                    k = int(np.argmax(z))
                    if z[k] > best[0]:
                        best = (float(z[k]), (int(offs[k]), s))
                zt.append(best[0])
                if best[1] == (o, -1) and best[0] > res[name]["bar_T3000"]:
                    hit += 1
            res[name]["family_search"] = dict(n=NFAM, detected=hit, power=hit / NFAM,
                                              median_top_z=float(np.median(zt)))
            print(L, name, "family", res[name]["family_search"], round(time.time() - t0), flush=True)
        out["L"][str(L)] = res
        json.dump(out, open(os.path.join(HERE, os.environ.get("D1_OUT", "power.json")), "w"), indent=1)
    print("done", round(time.time() - t0), flush=True)


if __name__ == "__main__":
    main()
