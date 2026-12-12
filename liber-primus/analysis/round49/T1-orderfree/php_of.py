"""R49-T1e: PHP 5.x mt_rand, the FULL 2^32 seed space, under the order-free IoC recognizer.

Cell of record: legacy 'php' twist (PHP <= 7.0, the 2012-2014 era) with mt_rand(0,28) = (n*29) >> 31 ('scale');
optional 'mod' (mt_rand() % 29) and canonical 'mt' twist. Generator transcribed from round32/B2-php-mtrand/php_mt.py
(validated there against numpy MT19937 and PHP 5.6) and checked against it in `selftest`. LP2 offset 0, keyskip1,
L=120, every seed decoded (no screen). The standing PHP sweeps covered the 48,036-seed prior-dense tier and ~0.97 %
of 2^32 (R32-B2, R36-B2), under ordered-LM screens.

    python php_of.py selftest
    python php_of.py sweep php|mt scale|mod sign     -> php_<twist>_<red>_s<sign>.json  (resumable by chunk)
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

N29 = 29
L1 = 120
NK = 4 * L1
MTN, MTM = 624, 397
CHUNK = 1 << 24
TOPK = 200


@njit(cache=True)
def php_keys(seed, legacy, scale, out, n):
    s = np.empty(MTN, np.uint32)
    s[0] = np.uint32(seed)
    for i in range(1, MTN):
        p = s[i - 1]
        s[i] = np.uint32(np.uint32(1812433253) * (p ^ (p >> np.uint32(30))) + np.uint32(i))
    k = 0
    while k < n:
        for p in range(MTN):
            u = s[p]
            v = s[(p + 1) % MTN]
            m = s[(p + MTM) % MTN]
            y = (u & np.uint32(0x80000000)) | (v & np.uint32(0x7FFFFFFF))
            lo = (u if legacy else v) & np.uint32(1)
            s[p] = m ^ (y >> np.uint32(1)) ^ (np.uint32(0x9908B0DF) if lo else np.uint32(0))
        for p in range(MTN):
            if k >= n:
                break
            y = s[p]
            y ^= y >> np.uint32(11)
            y ^= (y << np.uint32(7)) & np.uint32(0x9D2C5680)
            y ^= (y << np.uint32(15)) & np.uint32(0xEFC60000)
            y ^= y >> np.uint32(18)
            n31 = np.uint64(y >> np.uint32(1))
            out[k] = (n31 * np.uint64(29)) >> np.uint64(31) if scale else n31 % np.uint64(29)
            k += 1


@njit(parallel=True, cache=True)
def sweep_block(ct, base, count, legacy, scale, sign, logf, res):
    for t in prange(count):
        key = np.empty(NK, np.int64)
        php_keys(np.uint32((base + t) & 0xFFFFFFFF), legacy, scale, key, NK)
        res[t] = T.decode_ioc(ct, key, 0, sign, L1, 8, logf)[0]


L2 = 240
SCREEN = 1.40


@njit(parallel=True, cache=True)
def sweep_block_fast(ct240, base, count, legacy, scale, sign, logf, res, res2):
    """Fast path for the 2^32 sweep: IoC at L=120 with decode_fast (<= 4 consecutive rejections, exit at 60 runes
    below 1.10); every seed at or above SCREEN is re-decoded at L=240 (res2), else res2 = 0."""
    for t in prange(count):
        key = np.empty(2 * NK, np.int64)
        php_keys(np.uint32((base + t) & 0xFFFFFFFF), legacy, scale, key, 2 * NK)
        v = T.decode_fast(ct240, key, 0, sign, L1, logf, 4, 60, 1.10)
        res[t] = v
        res2[t] = T.decode_fast(ct240, key, 0, sign, L2, logf, 4, 0, 0.0) if v >= SCREEN else 0.0


def setup(n=L1):
    C = L.corpora()
    logf = np.log(np.mean([L.unigram(C[r][0]) for r in L.REGISTERS if len(C[r][0]) > 5000], axis=0))
    return logf, np.ascontiguousarray(L.lp2_structure()["ct"][:n])


def selftest():
    import importlib.util
    p = os.path.join(L.LP, "analysis", "round32", "B2-php-mtrand", "php_mt.py")
    sp = importlib.util.spec_from_file_location("php_mt_ref", p)
    PM = importlib.util.module_from_spec(sp)
    sp.loader.exec_module(PM)
    for seed in (1, 777, 3301, 1325734783, 4294967295):
        for tw in ("php", "mt"):
            for red in ("scale", "mod"):
                ref = PM.ks(seed, tw, red, 700)
                out = np.empty(700, np.int64)
                php_keys(np.uint32(seed), tw == "php", red == "scale", out, 700)
                assert list(out) == ref, (seed, tw, red)
    logf, ct = setup()
    C = L.corpora()
    rng = np.random.default_rng(49501)
    got = []
    for rep in range(8):
        seed = int(rng.integers(0, 1 << 32))
        reg = ["EN_MODERN", "LATIN", "GREEK", "EN_NOVOWEL"][rep % 4]
        sign = -1 if rep % 2 else 1
        ho = C[reg][1]
        o = rng.integers(0, len(ho) - 400)
        pt = rng.permutation(ho[o:o + L1])
        key = np.empty(NK, np.int64)
        php_keys(np.uint32(seed), True, True, key, NK)
        c, _ = L.encrypt_keyskip(pt, key, sign=sign)
        res = np.zeros(1)
        sweep_block(np.ascontiguousarray(c), seed, 1, True, True, sign, logf, res)
        got.append(dict(seed=seed, register=reg, sign=sign, ioc=float(res[0])))
    json.dump(dict(generator_match="5 seeds x 2 twists x 2 reductions x 700 draws identical to round32 php_mt.ks",
                   plants=got), open(os.path.join(HERE, "php_selftest.json"), "w"), indent=1)
    print("selftest ok; plant iocs", [round(g["ioc"], 2) for g in got])


def sweep(twist, red, sign):
    logf, ct240 = setup(L2)
    out_path = os.path.join(HERE, f"php_{twist}_{red}_s{sign}.json")
    st = json.load(open(out_path)) if os.path.exists(out_path) else dict(
        twist=twist, reduction=red, sign=sign, L=L1, L2=L2, screen=SCREEN, decoder="decode_fast mmax=4 exit@60<1.10",
        chunks_done=[], seeds_decoded=0, bins=np.linspace(0.5, 3.0, 251).tolist(), hist=[0] * 250, candidates=[])
    bins = np.array(st["bins"])
    hist = np.array(st["hist"], np.int64)
    res = np.zeros(CHUNK)
    res2 = np.zeros(CHUNK)
    t0 = time.time()
    for ci in range((1 << 32) // CHUNK):
        if ci in st["chunks_done"]:
            continue
        sweep_block_fast(ct240, ci * CHUNK, CHUNK, twist == "php", red == "scale", sign, logf, res, res2)
        hist += np.histogram(res, bins)[0]
        for i in np.nonzero(res2 > 0)[0]:
            st["candidates"].append([int(ci * CHUNK + i), float(res[i]), float(res2[i])])
        st["chunks_done"].append(ci)
        st["seeds_decoded"] += CHUNK
        st["hist"] = hist.tolist()
        json.dump(st, open(out_path, "w"))
        b2 = max((c[2] for c in st["candidates"]), default=0.0)
        print(twist, red, sign, "chunk", ci, len(st["chunks_done"]), "/ 256 cands", len(st["candidates"]),
              "best L240", round(b2, 3), round(time.time() - t0), "s", flush=True)


if __name__ == "__main__":
    if sys.argv[1] == "selftest":
        selftest()
    else:
        sweep(sys.argv[2], sys.argv[3], int(sys.argv[4]))
