"""Lane 462: the transposition detector - a decode whose frequencies match English but whose order does not.

K-INST-77's register test catches a decode that is a short list.  It cannot catch the other shape that
keeps the full alphabet: a decode that is a *transposition* of English, with every rune present in
English proportions and in the wrong order.  That is exactly what a two-layer construction leaves behind -
transpose first, encipher additively second - and the map has never had an instrument for it.

The instrument is the oldest one in the subject: compare the decode's rune frequencies with the book's
own English.  A decode made with a wrong key is uniform, and its chi-square against English is about the
number of degrees of freedom; a transposition of English is English, and its chi-square collapses.  The
separation is measured first on a plant - a cleartext passage shuffled, then enciphered with a six-rune
key - and then applied to every key in the swept pools at every rotation.
"""
import glob
import json
import os
import re
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(os.path.dirname(HERE), "src"))
import lane_384_phrase_keys as l384  # noqa: E402
import lane_451_em_shared_key as l451  # noqa: E402
import lane_452_soft_em as l452  # noqa: E402

N = 29
IDX = l384.IDX
L = 6
PATH = os.path.join(HERE, "lane_462_freq_match.json")


def english():
    pages = l384.m277.parse_master()
    cnt = np.zeros(N)
    for page in sorted(l384.CLEARTEXT):
        for c in pages[page - 1]:
            if c in IDX:
                cnt[IDX[c]] += 1
    return cnt / cnt.sum()


Q = english()


def chi2(p):
    n = len(p)
    obs = np.bincount(p, minlength=N)
    exp = Q * n
    return float(((obs - exp) ** 2 / exp).sum()), float(N * ((obs / n) ** 2).sum())


def pool_stat(ct, keys):
    """Best (lowest chi-square) decode over keys and rotations."""
    n = len(ct)
    pos = np.arange(n)
    best = (1e18, None, None, None)
    for rot in range(L):
        k = keys[:, (pos + rot) % L]
        p = (ct[None, :] - k) % N
        hist = np.zeros((len(keys), N))
        rows = np.repeat(np.arange(len(keys)), n)
        np.add.at(hist, (rows, p.reshape(-1)), 1.0)
        exp = Q * n
        c2 = ((hist - exp) ** 2 / exp).sum(axis=1)
        ioc = N * ((hist / n) ** 2).sum(axis=1)
        j = int(np.argmin(c2))
        if c2[j] < best[0]:
            best = (float(c2[j]), rot, int(j), round(float(ioc[j]), 3))
    return best


def pools():
    out = {}
    for path in sorted(glob.glob(os.path.join(HERE, "lane_417_page*_shard0.json"))):
        page = int(re.search(r"page(\d+)_", path).group(1))
        try:
            st = json.load(open(path))
        except Exception:
            continue
        pool = st.get("pool") or []
        if len(pool) < 100:
            continue
        out[page] = pool
    return out


def main():
    out = json.load(open(PATH)) if os.path.exists(PATH) else dict(L=L, q=[round(x, 4) for x in Q], blocks={})
    if "plant" not in out:
        pt = l452.markov(240, 41)
        rng = np.random.default_rng(4620)
        shuffled = pt[rng.permutation(len(pt))]        # a transposition of English
        key = rng.integers(0, N, size=L)
        ct = (shuffled + key[np.arange(len(shuffled)) % L]) % N
        keys = np.asarray([key])
        c2, rot, j, ioc = pool_stat(ct, keys)
        rand = np.random.default_rng(4621).integers(0, N, size=(2000, L))
        r2 = pool_stat(ct, rand)
        pt_c2, pt_ioc = chi2(shuffled)
        rec = dict(plant_chi2=round(c2, 1), plant_ioc=ioc, truth_ioc=round(pt_ioc, 3),
                   truth_chi2=round(pt_c2, 1), random_key_best_chi2=round(r2[0], 1),
                   random_key_best_ioc=r2[3], separation=round(r2[0] - c2, 1))
        out["plant"] = rec
        print("plant transposition: chi2 %.1f (IoC %.3f) at the true key | best of 2000 random keys %.1f (IoC %.3f) "
              "| separation %.1f | raw cleartext chi2 %.1f IoC %.3f"
              % (c2, ioc, r2[0], r2[3], rec["separation"], pt_c2, pt_ioc), flush=True)
        with open(PATH, "w") as fh:
            json.dump(out, fh, indent=2, sort_keys=True)
            fh.write("\n")

    for page, pool in pools().items():
        tag = str(page)
        if tag in out["blocks"]:
            continue
        ct = l451.block(page)
        idx = np.asarray([p[0] for p in pool[:4000]], dtype=np.int64)
        keys = np.stack(np.unravel_index(idx, (N,) * L), axis=1).astype(np.int64)
        c2, rot, j, ioc = pool_stat(ct, keys)
        rng = np.random.default_rng(4630 + page)
        r2 = pool_stat(ct, rng.integers(0, N, size=(len(keys), L)))
        out["blocks"][tag] = dict(len=int(len(ct)), chi2=round(c2, 1), ioc=ioc, rot=rot,
                                  null_chi2=round(r2[0], 1), null_ioc=r2[3],
                                  key=l384.translit(keys[j]))
        print("page %-3s len=%3d | best chi2 %7.1f IoC %.3f | 4000 random keys %7.1f IoC %.3f"
              % (page, len(ct), c2, ioc, r2[0], r2[3]), flush=True)
        with open(PATH, "w") as fh:
            json.dump(out, fh, indent=2, sort_keys=True)
            fh.write("\n")
    return 0


if __name__ == "__main__":
    sys.exit(main())
