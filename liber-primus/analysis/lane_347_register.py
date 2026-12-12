"""Lane 347: can any objective see a number list, where the English one is measurably blind?

Lane 173 measured the blind spot: with a number-list plaintext the book's scorer ranks the true key 1 144 to 2 001
of 2 001, while prose and a digit stream come back at rank 1 (K-INST-21).  The obvious repair is to score a
candidate under more than one register model.  Before any corpus page is re-screened, the question is whether
such a model exists at all - and it can be answered on plants.

Five plaintexts of 240 runes each - prose, digits of pi, primes as a number list, the hex digits of a SHA-512, and
totients - are enciphered with a known four-rune periodic key under the repair model, and the true key is ranked
against 299 random keys by three objectives:

    english      mean rune-bigram log-probability under the book's own table (the current instrument)
    low-entropy  minus the per-symbol entropy of the decode: a number list uses ten to sixteen runes where noise
                 uses twenty-nine
    alphabet     minus the number of distinct runes in the decode, the crudest form of the same idea

If any of the three recovers a number list at rank 1 while the English one does not, the blind spot is closable and
the detector is cheap.  If none does, the blind spot is permanent for that register and the map should say so
rather than leave K-OPEN-21 as an invitation.
"""
import json
import math
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import lane_264_lp2_prime_scan as m264  # noqa: E402
import lane_277_master_gpos as m277  # noqa: E402
from lane_318_four_keys import dp_key, encode_periodic, ref_seq  # noqa: E402

N = 29
L = 240
KEYLEN = 4
KEY_BASE = [3, 11, 20, 7]
CANDIDATES = 300


def pi_digits(k):
    digits, q, r, t, kk, nn, ll = [], 1, 0, 1, 1, 3, 3
    while len(digits) < k:
        if 4 * q + r - t < nn * t:
            digits.append(nn)
            q, r, t, kk, nn, ll = 10 * q, 10 * (r - nn * t), t, kk, nn, ll
        else:
            q, r, t, kk, nn, ll = q * kk, (2 * q + r) * ll, t * ll, kk + 1, (q * (7 * kk + 2) + r * ll) // (t * ll), ll + 3
    return digits


def sieve(m):
    s = bytearray([1]) * (m + 1)
    s[0:2] = b"\x00\x00"
    for i in range(2, int(m ** 0.5) + 1):
        if s[i]:
            s[i * i::i] = bytearray(len(s[i * i::i]))
    return s


def plants():
    PR = sieve(20000)
    primes = [i for i in range(20000) if PR[i]]
    PHI = list(range(L * 4))
    for i in range(2, L * 4):
        if PHI[i] == i:
            for j in range(i, L * 4, i):
                PHI[j] -= PHI[j] // i
    sha = ("8d1b1c1e2f3a4b5c6d7e8f90112233445566778899aabbccddeeff00112233"
           "44556677889900112233445566778899aabbccddeeff00112233445566778899"
           "00112233445566778899aabbccddeeff00112233445566778899aabbccddeeff")
    hexd = [int(c, 16) % N for c in sha if c in "0123456789abcdef"]
    prose = ref_seq()[:L]
    return {
        "english": prose,
        "pi": [d % N for d in pi_digits(L)],
        "primes": [p % N for p in primes[:L]],
        "hex512": hexd[:L],
        "totient": [PHI[i] % N for i in range(2, 2 + L)],
    }


def entropy(seq):
    counts = np.bincount(np.array(seq, dtype=np.int32), minlength=N).astype(np.float64)
    p = counts / counts.sum()
    p = p[p > 0]
    return float(-(p * np.log(p)).sum())


def scores(path, LOG):
    a = np.array(path, dtype=np.int32)
    eng = float(LOG[a[:-1], a[1:]].mean()) if len(a) > 1 else -1e18
    h = entropy(path)
    return {"english": eng, "low_entropy": -h, "alphabet": -float(len(set(path))),
            "distinct": int(len(set(path))), "entropy": round(h, 3)}


def main():
    TAB = m264.bigram_table()
    LOG = TAB.reshape(N, N).astype(np.float64)
    rng = np.random.RandomState(3301)
    keys = [KEY_BASE] + [list(rng.randint(N, size=KEYLEN)) for _ in range(CANDIDATES - 1)]
    out = {"L": L, "key": KEY_BASE, "candidates": CANDIDATES, "cells": {}}
    for name, P in plants().items():
        c = encode_periodic(P, KEY_BASE, 0.775, np.random.RandomState(3301))
        rows = []
        for k in keys:
            s2, path = dp_key(c, k, LOG)
            m = scores(path, LOG)
            m["key"] = k
            rows.append(m)
        cell = {}
        for metric in ("english", "low_entropy", "alphabet"):
            order = sorted(rows, key=lambda r: -r[metric])
            rank = next(i + 1 for i, r in enumerate(order) if r["key"] == KEY_BASE)
            cell[metric] = {"rank_of_true_key": rank,
                            "true": round(next(r[metric] for r in rows if r["key"] == KEY_BASE), 4),
                            "best_impostor": round(order[0][metric], 4)}
        cell["truth_shape"] = {k: v for k, v in next(r for r in rows if r["key"] == KEY_BASE).items()
                               if k in ("distinct", "entropy")}
        out["cells"][name] = cell
        print("%-8s rank english %3d  low-entropy %3d  alphabet %3d  (truth: %d distinct runes, entropy %.2f)"
              % (name, cell["english"]["rank_of_true_key"], cell["low_entropy"]["rank_of_true_key"],
                 cell["alphabet"]["rank_of_true_key"], cell["truth_shape"]["distinct"],
                 cell["truth_shape"]["entropy"]), flush=True)
    with open(os.path.join(m264.LP, "analysis", "lane_347_register.json"), "w", encoding="utf-8") as fh:
        json.dump(out, fh, ensure_ascii=False, indent=1)


if __name__ == "__main__":
    main()
