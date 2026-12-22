"""R50-L4 part 2: arithmetic zoo, full-section skip-aware decodes, order-free IoC + LM recognizers.

    python3 run_zoo.py real|null|power      -> zoo_<mode>.json  (+ data/zoo_<mode>.npz raw per-decode stats)

Every key: 62 starts (page/section/paragraph), decode from the start to the end of its section (cap 3400 runes),
offsets 0..OFFZ-1 into the sequence, 8 cells (v / v-1, sign, F-interrupters), beam ranked by ENG and by LAT LM.
Statistics per decode: mean LM loglik (per register), L, IoC*29 of the decoded runes.
Null: one uniform random key (seed 50411) per zoo sequence, identical procedure.
Scores are z vs the null's per-(start, intr, register) mean/sd; bar = the null maximum of the same statistic
(same number of keys x decodes), reported alongside the real maximum.
"""
import ctypes as C
import json
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import zoolib as Z  # noqa: E402
import zoo_seq  # noqa: E402

OFFZ = 10
W = 4
CAP = 3400


def lib2():
    l = C.CDLL(os.path.join(HERE, "bin", "zoo2.so"))
    l.scanz.restype = None
    l.scanz.argtypes = [C.c_void_p, C.c_int, C.c_void_p, C.c_void_p, C.c_int, C.c_void_p, C.c_int, C.c_void_p,
                        C.c_int, C.c_int, C.c_int, C.c_void_p]
    return l


def setup():
    ct, starts, lm, meta = Z.load()
    sect = meta["sect_starts"] + [len(ct)]
    lc = []
    for s in starts:
        e = min(x for x in sect if x > s)
        lc.append(min(CAP, e - s))
    return ct, starts, np.array(lc, np.int32), lm


def run_keys(keys, ct, starts, lcaps, lm):
    L = lib2()
    out = np.zeros((len(keys), len(starts), OFFZ, 8, 2, 3), np.float32)
    for i, k in enumerate(keys):
        k = np.ascontiguousarray(k, np.int8)
        L.scanz(ct.ctypes.data, len(ct), starts.ctypes.data, lcaps.ctypes.data, len(starts), lm.ctypes.data, 2,
                k.ctypes.data, len(k), OFFZ, W, out[i].ctypes.data)
        print(i, flush=True) if i % 20 == 0 else None
    return out


def main():
    mode = sys.argv[1]
    ct, starts, lcaps, lm = setup()
    zs = zoo_seq.zoo()
    names = list(zs)
    if mode == "real":
        keys = [zs[k] for k in names]
    elif mode == "null":
        rng = np.random.default_rng(50411)
        keys = [rng.integers(0, 29, len(zs[k])) for k in names]
    elif mode == "power":
        # plants: held-out text enciphered under key-skip with a zoo key, written over a whole section
        corp = np.load(os.path.join(Z.D, "corp.npz"))
        rng = np.random.default_rng(50412)
        rows = []
        for tx in ("EN_MODERN_ho", "LP1_REAL_ho", "LATIN_ho"):
            T = corp[tx].astype(np.int64)
            for rep in range(6):
                nm = names[int(rng.integers(len(names)))]
                key = zs[nm]
                si = int(rng.integers(1, len(starts)))
                st, lc = int(starts[si]), int(lcaps[si])
                s = int(rng.choice([-1, 1]))
                pt = np.resize(T[int(rng.integers(0, max(1, len(T) - lc - 10))):], lc + 10)
                c, _ = Z.encrypt_keyskip(pt, key, s, int(ct[st - 1]))
                c2 = ct.copy()
                c2[st:st + lc] = c[:lc]
                k8 = np.ascontiguousarray(key, np.int8)
                o = np.zeros((1, 1, 8, 2, 3), np.float32)
                sa = np.array([st], np.int32)
                la = np.array([lc], np.int32)
                lib2().scanz(c2.ctypes.data, len(c2), sa.ctypes.data, la.ctypes.data, 1, lm.ctypes.data, 2, k8.ctypes.data, len(k8), 1,
                             W, o.ctypes.data)
                cell = (1 if s > 0 else 0) * 2
                rows.append(dict(text=tx, key=nm, start=st, L=int(o[0, 0, cell, 0, 1]),
                                 ioc=float(o[0, 0, cell, 0, 2]), ll_eng=float(o[0, 0, cell, 0, 0]),
                                 ll_lat=float(o[0, 0, cell, 1, 0])))
                print(rows[-1], flush=True)
        json.dump(rows, open(os.path.join(HERE, "zoo_power.json"), "w"), indent=1)
        return
    out = run_keys(keys, ct, starts, lcaps, lm)
    np.savez_compressed(os.path.join(Z.D, "zoo_%s.npz" % mode), out=out, names=np.array(names),
                        starts=starts, lcaps=lcaps)
    print("done", out.shape)


if __name__ == "__main__":
    main()
