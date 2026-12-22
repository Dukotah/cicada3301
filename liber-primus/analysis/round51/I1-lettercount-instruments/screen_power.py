"""R51 I1 M-A: natural-rate head-screen power of pf_v4_12 (frozen) and pf_v4_14 (frozen_op14) on letter-wise plants.
500 plants per source x relation x encoder (bash 4.2 LP64/ILP32 alternating, R37 design), only filter = realised C[:40]
doublet-free, pass = either relation's threshold.  Encoders: M3L (lw.enc_m3l) and coin (R37's enc_exact/enc_pair, supp .83).
References reproducing R37: EN_MODERN / LATIN test halves of panel-R36 under coin.   -> screen_power.json"""
import json, time, random
import numpy as np
import r51h as H
from r51h import lw, I, C1

NPL = 500
t0 = time.time()
S = H.plant_sources()
T36 = np.load(I.os.path.join(lw.LP, "data", "panels", "testhalves-r36.npz"))
for r in ("EN_MODERN", "LATIN"):
    a = T36[r].astype(np.int64)
    S[r + "_R36"] = (a, None)
PREF = I.PREF
res = {}
for src, (arr, ws) in S.items():
    for enc in (("m3l", "coin") if ws is not None else ("coin",)):
        for rel in ("keyskip1", "keyskip2"):
            rng = random.Random(hash((src, enc, rel)) & 0xFFFF if False else 5102 + 7 * len(res))
            Cs, Ks, wsk = [], [], []
            for j in range(NPL):
                for _ in range(1000):
                    v = ("bash4.2", "bash4.2_i32")[j % 2]
                    ps = (rng.choice(PREF) << 20) | rng.randrange(1 << 20); K = C1.ks(ps, v, 160)
                    if ws is not None:
                        st = int(rng.choice(np.flatnonzero(ws[:len(arr) - 400]).tolist()[:: 7]))
                        P = arr[st:st + 60].tolist()
                        C = lw.enc_m3l(P, K, ws[st:st + 60], rel)
                    else:
                        st = rng.randrange(0, len(arr) - 400); P = arr[st:st + 60].tolist()
                        C = (C1.enc_exact if rel == "keyskip1" else C1.enc_pair)(P, K, seed=rng.randrange(1, 10 ** 9))
                    if any(C[i] == C[i + 1] for i in range(39)): continue
                    break
                naive = [(P[i] + K[i]) % 29 for i in range(24)]
                wsk.append(int(any(C[i] != naive[i] for i in range(24))))
                Cs.append(C[:24]); Ks.append(K[:28])
            Cc = np.array(Cs, dtype=np.int32).T; Kc = np.array(Ks, dtype=np.int32).T
            row = {"n": NPL, "frac_with_skip": float(np.mean(wsk))}
            for n in (12, 14):
                ok = np.zeros(NPL, bool); st_ = {}
                for a in (1, 2):
                    s = H.lse_cols(Cc, Kc, n, a); ok |= s > H.thr(n, a); st_["a%d_median" % a] = round(float(np.median(s)), 3)
                w = np.array(wsk, bool)
                row["pf_v4_%d" % n] = {"hits": int(ok.sum()), "power": round(float(ok.mean()), 4), "wilson95": H.wilson(int(ok.sum()), NPL),
                                       "skip_free_power": round(float(ok[~w].mean()), 4) if (~w).any() else None,
                                       "with_skip_power": round(float(ok[w].mean()), 4) if w.any() else None, **st_}
            res["%s|%s|%s" % (src, enc, rel)] = row
            print(src, enc, rel, row["pf_v4_12"]["power"], row["pf_v4_14"]["power"], round(time.time() - t0), flush=True)
json.dump({"design": __doc__, "thr12": H.FR["thr"], "thr14": H.FR14["thr"], "cells": res}, open("screen_power.json", "w"), indent=1)
