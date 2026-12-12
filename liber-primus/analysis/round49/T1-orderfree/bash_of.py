"""R49-T1b: the bash 4.2 $RANDOM auto-seed orbit (the repo's highest-prior PRNG family) under the order-free IoC
recognizer. Same seed set as R35/R36/R37 (74 x 2^20 = 77,594,624 seeds per ABI: tv_sec prefixes of 2012-01-01 ..
2014-06-01), LP2 offset 0 (C[0]-aligned), BOTH signs (the standing sweeps ran sign -1 only), keyskip1 and keyskip2,
no head screen (every seed is decoded at L=120), so the pf_v4 limits (<= 2 skips in 24 runes, ordered-trigram
registers) do not apply.

    python bash_of.py selftest
    python bash_of.py sweep LP64|ILP32 [sign] [adv]     -> bash_<abi>_s<sign>_a<adv>.json
"""
import json
import os
import sys
import time

import numpy as np
from numba import njit, prange

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
sys.path.insert(0, HERE)
import r49lib as L          # noqa: E402
import t1lib as T           # noqa: E402

N = 29
L1 = 120
NK = 4 * L1
SEC0, SEC1 = 1325376000, 1401580800
PREF = list(range(SEC0 >> 20, (SEC1 >> 20) + 1))
assert len(PREF) == 74
TOPK = 200


@njit(cache=True)
def bash42_keys(seed, n, ilp32, out):
    mask = np.uint64(0xFFFFFFFF) if ilp32 else np.uint64(0xFFFFFFFFFFFFFFFF)
    s = np.uint64(seed) & mask
    last = 0
    k = 0
    while k < n:
        if s == 0:
            s = np.uint64(123459876)
        h = s // np.uint64(127773)
        l = s % np.uint64(127773)
        s = (np.uint64(16807) * l - np.uint64(2836) * h) & mask
        rv = int(s & np.uint64(32767))
        if rv == last:
            continue
        last = rv
        out[k] = rv % 29
        k += 1


@njit(parallel=True, cache=True)
def sweep_block(ct, base, count, ilp32, sign, adv, logf, res):
    for t in prange(count):
        key = np.empty(NK, np.int64)
        bash42_keys(base + t, NK, ilp32, key)
        res[t] = T.decode_ioc_adv(ct, key, 0, sign, L1, 8, logf, adv)


def setup():
    C = L.corpora()
    logf = np.log(np.mean([L.unigram(C[r][0]) for r in L.REGISTERS if len(C[r][0]) > 5000], axis=0))
    ct = np.ascontiguousarray(L.lp2_structure()["ct"][:L1])
    return logf, ct


def selftest():
    sys.path.insert(0, os.path.join(L.LP, "analysis", "round19", "G1"))
    import gen_bash as GB
    for seed in (1, 12345, 1354603465, (PREF[3] << 20) | 777):
        for v, il in (("bash4.2", False), ("bash4.2_i32", True)):
            ref = [r % 29 for r in GB.raws(seed, 200, v)]
            out = np.empty(200, np.int64)
            bash42_keys(seed, 200, il, out)
            assert list(out) == ref, (seed, v)
    # plant: transposed English under a bash key at a random orbit seed, both relations
    logf, ct = setup()
    C = L.corpora()
    rng = np.random.default_rng(49401)
    got = []
    for rep in range(12):
        seed = (int(rng.choice(PREF)) << 20) | int(rng.integers(1 << 20))
        il = bool(rep % 2)
        adv = 1 + (rep // 2) % 2
        sign = -1 if rep % 3 else 1
        reg = ["EN_MODERN", "LATIN", "GREEK", "EN_NOVOWEL"][rep % 4]
        ho = C[reg][1]
        o = rng.integers(0, len(ho) - 400)
        pt = rng.permutation(ho[o:o + L1])
        key = np.empty(NK, np.int64)
        bash42_keys(seed, NK, il, key)
        c = encrypt_adv(pt, key, sign, adv)
        res = np.zeros(1)
        # decode the plant through the sweep path itself (block of 1 seed)
        sweep_block(np.ascontiguousarray(c), seed, 1, il, sign, adv, logf, res)
        got.append(dict(seed=seed, ilp32=il, adv=adv, sign=sign, register=reg, ioc=float(res[0])))
    json.dump(dict(generator_match="4 seeds x 2 ABIs x 200 draws identical to round19/G1/gen_bash.raws",
                   plants=got), open(os.path.join(HERE, "bash_selftest.json"), "w"), indent=1)
    print("selftest ok; plant iocs", [round(g["ioc"], 2) for g in got])


def encrypt_adv(pt, key, sign, adv):
    c = np.empty(len(pt), np.int64)
    j = 0
    last = -1
    for i, p in enumerate(pt):
        while True:
            v = (p + sign * key[j]) % N
            if v != last:
                j += 1
                break
            j += adv
        c[i] = v
        last = v
    return c


def sweep(abi, sign, adv):
    il = abi == "ILP32"
    logf, ct = setup()
    out_path = os.path.join(HERE, f"bash_{abi}_s{sign}_a{adv}.json")
    bins = np.linspace(0.5, 3.0, 251)
    hist = np.zeros(250, np.int64)
    top = []
    done = 0
    t0 = time.time()
    res = np.zeros(1 << 20)
    for p in PREF:
        base = p << 20
        sweep_block(ct, base, 1 << 20, il, sign, adv, logf, res)
        hist += np.histogram(res, bins)[0]
        idx = np.argpartition(-res, TOPK)[:TOPK]
        top.extend((float(res[i]), int(base + i)) for i in idx)
        top.sort(reverse=True)
        top = top[:TOPK]
        done += 1
        if done % 4 == 0 or done == len(PREF):
            json.dump(dict(abi=abi, sign=sign, adv=adv, L=L1, prefixes_done=done, prefixes_total=len(PREF),
                           seeds_decoded=done << 20, bins=bins.tolist(), hist=hist.tolist(), top=top),
                      open(out_path, "w"))
            print(abi, sign, adv, done, "/", len(PREF), "best", round(top[0][0], 3), top[0][1],
                  round(time.time() - t0), "s", flush=True)


if __name__ == "__main__":
    if sys.argv[1] == "selftest":
        selftest()
    else:
        sweep(sys.argv[2], int(sys.argv[3]) if len(sys.argv) > 3 else -1, int(sys.argv[4]) if len(sys.argv) > 4 else 1)
