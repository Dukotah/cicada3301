#!/usr/bin/env python3
"""Lane 218 -- hash-expanded keystreams, the family the coverage ledger has never touched.

Everything now points at a keystream that is *flat*: the corpus monogram is uniform to 0.06 %
(K-STAT-15), which excludes every human-language key at 23 sigma (K-EX-12) and every arithmetic
sequence whose residues are skewed (K-EX-13). What is left is a stream that is pseudorandom by
construction. The classic PRNGs are being swept on the GPU. A cryptographic hash is not, and it is
squarely in this book's vocabulary: every page of Liber Primus carries a PGP block beginning
`Hash: SHA1`, and the solved pages' cipher keywords (`DIVINITY`, `FIRFUMFERENFE`) are the kind of
short secret one would feed a hash.

So: expand a short secret into a keystream and test it. Three expansion modes, all standard:

  chain    -- s0 = H(secret), s_{i+1} = H(s_i)          (the PGP-ish reading)
  counter  -- s_i = H(secret || i)                      (the usual KDF reading)
  digest29 -- s0 = base-29 digits of H(secret) alone    (the naive reading)

Symbols are taken from digest bytes by rejection (drop bytes >= 232 = 8*29), so the stream is
exactly uniform over 29 and a bias cannot masquerade as a cipher property. Candidates are screened
on the first 400 runes and only survivors are decoded in full, because 13 000 runes times tens of
thousands of candidates is a numpy problem, not a python one.

Usage: python3 lane_218_hash_streams.py [--hashes sha1,sha256,md5] [--prefix 400]
"""
from __future__ import annotations

import hashlib
import json
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(os.path.dirname(HERE), "src"))

from lp import gematria as gp  # noqa: E402
from lp import score as SC  # noqa: E402
import lane_205_corpus_segmentation as L205  # noqa: E402

N = gp.N
NGRAM = SC.default()
LEN = 12956
BYTES = 232  # largest multiple of 29 below 256


def corpus():
    out = []
    slots = L205.krisyotam_slots()
    for index, chunk in enumerate(slots):
        if index >= len(slots) - 2:
            break
        out.extend(gp.RUNE_TO_IDX[ch] for ch in chunk if ch in gp.RUNE_TO_IDX)
    return np.array(out[:LEN], dtype=np.int64)


def symbols_from(digest):
    return [b % N for b in digest if b < BYTES]


def stream(secret, mode, algo, need):
    """Expand `secret` into `need` uniform symbols over Z_29."""
    h = getattr(hashlib, algo)
    out = []
    if mode == "chain":
        cur = h(secret.encode("utf-8", "ignore")).digest()
        while len(out) < need:
            out.extend(symbols_from(cur))
            cur = h(cur).digest()
    elif mode == "counter":
        i = 0
        while len(out) < need:
            out.extend(symbols_from(h(secret.encode("utf-8", "ignore") + str(i).encode()).digest()))
            i += 1
    elif mode == "digest29":
        # a single digest has too few uniform symbols, so extend it with the counter of the digest
        base = h(secret.encode("utf-8", "ignore")).digest()
        out.extend(symbols_from(base))
        i = 0
        while len(out) < need:
            out.extend(symbols_from(h(base + str(i).encode()).digest()))
            i += 1
    else:
        raise SystemExit("unknown mode %r" % mode)
    return out[:need]


def candidates(limit=None):
    """Short secrets the book actually suggests, plus the obvious integers."""
    words = [
        "CICADA", "CICADA3301", "LIBERPRIMUS", "LIBER", "PRIMUS", "INTUS", "ANEND",
        "PARABLE", "INSTAR", "TUNNELING", "SURFACE", "CIRCUMFERENCES", "DIVINITY", "EMERGE",
        "WISDOM", "FOOL", "SACRED", "PRIMES", "TOTIENT", "SHADOWS", "PILGRIM", "JOURNEY",
        "THEPRIMESARESACRED", "THETOTIENTFUNCTIONISSACRED", "ALLTHINGSSHOULDBEENCRYPTEDNOW",
        "SOMEWISDOMTHEPRIMESARESACRED", "FIRFUMFERENFE", "KOAN", "MASTER", "STUDENT",
        "GREATJOURNEY", "ENDOFALLTHINGS", "NECESSARY", "BELIEVE", "WARN", "TRUTH", "DEEPWEB",
        "HASHESTO", "DUTY", "SEE", "THIS", "PAGE", "3301", "1033", "2012", "2013", "2014",
        "1595277641", "THEINSTAREMERGENCE", "764", "761",
    ]
    nums = []
    for n in list(range(2, 300)) + [3301, 1033, 2012, 2013, 2014, 1500, 1234567890, 1595277641]:
        nums.append(str(n))
    primes = [2, 3, 5, 7, 11, 13, 17, 19, 23, 29, 31, 37, 41, 43, 47, 53, 59, 61, 67, 71, 109]
    nums += ["".join(str(p) for p in primes[:k]) for k in range(1, 8)]
    seen, out = set(), []
    for c in words + nums:
        if c and c not in seen:
            seen.add(c)
            out.append(c)
    return out[:limit] if limit else out


def main(argv):
    algos = ["sha1", "sha256", "md5"]
    prefix = 400
    for i, arg in enumerate(argv):
        if arg == "--hashes":
            algos = argv[i + 1].split(",")
        elif arg == "--prefix":
            prefix = int(argv[i + 1])

    data = corpus()
    head = data[:prefix]
    print("corpus %d runes, screening on the first %d" % (len(data), prefix))

    secrets = candidates()
    modes = ["chain", "counter", "digest29"]
    print("candidates: %d secrets x %d modes x %d hashes = %d streams"
          % (len(secrets), len(modes), len(algos), len(secrets) * len(modes) * len(algos)))

    rows = []
    for secret in secrets:
        for mode in modes:
            for algo in algos:
                sym = np.array(stream(secret, mode, algo, prefix), dtype=np.int64)
                if len(sym) < prefix:
                    continue
                for sign in (-1, 1):
                    idx = (head + sign * sym) % N
                    text = "".join(gp.IDX_TO_TRANS[i] for i in idx)
                    sc = NGRAM.score_norm(text)
                    rows.append({"secret": secret, "mode": mode, "algo": algo, "sign": sign,
                                 "prefix_score": sc})
    rows.sort(key=lambda r: -r["prefix_score"])
    print("\nbest prefix scores (noise on 400 runes is about -7.4, readable about -4.2):")
    for row in rows[:10]:
        print("  %7.3f  %-16s %-9s %-7s %+d"
              % (row["prefix_score"], row["secret"][:16], row["mode"], row["algo"], row["sign"]))

    # full decode for anything that lifts the prefix at all
    bar = rows[0]["prefix_score"] - 0.25 if rows else -99
    promoted = [r for r in rows[:40] if r["prefix_score"] > bar]
    print("\npromoting %d candidate(s) to a full decode" % len(promoted))
    best = []
    for row in promoted:
        sym = np.array(stream(row["secret"], row["mode"], row["algo"], len(data)), dtype=np.int64)
        idx = (data + row["sign"] * sym) % N
        text = "".join(gp.IDX_TO_TRANS[i] for i in idx)
        sc = NGRAM.score_norm(text)
        best.append({"secret": row["secret"], "mode": row["mode"], "algo": row["algo"],
                     "sign": row["sign"], "full_score": sc, "text": text[:100]})
    best.sort(key=lambda r: -r["full_score"])
    print("best full decodes:")
    for row in best[:6]:
        print("  %7.3f  %-16s %-9s %-7s %+d  %s"
              % (row["full_score"], row["secret"][:16], row["mode"], row["algo"], row["sign"],
                 row["text"][:50]))

    out = os.path.join(HERE, "lane_218_hash_streams.json")
    json.dump({"prefix": rows[:60], "full": best[:20]}, open(out, "w", encoding="utf-8"), indent=1)
    print("wrote %s" % out)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
