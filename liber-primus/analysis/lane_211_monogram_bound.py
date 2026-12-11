#!/usr/bin/env python3
"""Lane 211 -- can the monogram distribution tell an English running key from a uniform one?

The map closes the running-key class "by exhaustion of ~200 texts" (K-EX-03), which is a statement
about what we happened to try. But an additive cipher with an *English* key leaves a signature that
no sweep needs: the ciphertext monogram is the convolution of the plaintext monogram with the key
monogram, and convolving two skewed distributions gives a distribution that is flatter than either
but still not flat. A uniform keystream, by contrast, leaves the ciphertext exactly flat whatever
the plaintext is.

So the IoC of the convolution is a falsifiable prediction:

    uniform key        -> IoC x 29 = 1.000 whatever the plaintext
    English key        -> IoC x 29 = some number above 1, fixed by the two registers
    book key (same)    -> likewise, since the book's own register is skewed too

With 12 956 runes the sampling error of IoC x 29 is about 0.012, so a predicted excess of 0.1 is a
ten-sigma statement. This lane computes the prediction for several registers and compares it with
the corrected corpus. Nothing here needs a GPU, a key search or an assumption about the cipher
beyond "c = p + k mod 29 with independent p and k", which is exactly what the sweeps assume.

Usage: python3 lane_211_monogram_bound.py
"""
from __future__ import annotations

import collections
import json
import math
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(os.path.dirname(HERE), "src"))

from lp.gematria import RUNES, RUNE_TO_IDX  # noqa: E402
import lane_208_consensus_tokenisation as L208  # noqa: E402
import lane_210_register as L210  # noqa: E402
import skipdecode  # noqa: E402

N = len(RUNES)


def monogram(words):
    counts = [0] * N
    for word in words:
        for idx in skipdecode.eng_to_idx(word):
            counts[idx] += 1
    total = sum(counts)
    return [c / total for c in counts] if total else [1.0 / N] * N


def convolve(p, q):
    out = [0.0] * N
    for i, a in enumerate(p):
        if not a:
            continue
        for j, b in enumerate(q):
            if b:
                out[(i + j) % N] += a * b
    return out


def ioc_of(dist):
    return sum(x * x for x in dist) * N


def corpus_monogram():
    text = "".join(open(p, encoding="utf-8").read() for p in L208.relikd_pages())
    stream, _ = L208.boundaries(text)
    counts = collections.Counter(stream)
    total = len(stream)
    dist = [counts.get(r, 0) / total for r in RUNES]
    return dist, total


def main():
    dist_c, n = corpus_monogram()
    ioc_c = ioc_of(dist_c)
    # The analytic variance of the IoC statistic is degenerate at an exactly flat distribution
    # (sum p^3 = (sum p^2)^2 = 1/N^2), so guessing it is how a bound ends up 30x too loose. Take the
    # null from Monte Carlo: 4 000 multinomial corpora of the same length drawn from flat.
    import numpy as np
    rng = np.random.default_rng(3301)
    draws = rng.multinomial(n, np.full(N, 1.0 / N), size=4000).astype(float) / n
    null_ioc = (draws ** 2).sum(axis=1) * N
    ioc_sd = float(null_ioc.std())
    # the estimator is biased upward by (N-1)/n, which is exactly why the null is measured rather
    # than assumed: subtract the bias once, then compare against the exact predictions.
    bias = float(null_ioc.mean()) - 1.0
    ioc_hat = ioc_c - bias
    print("ciphertext: %d runes, IoC x 29 = %.5f (bias-corrected %.5f); Monte-Carlo null %.5f +- %.5f"
          % (n, ioc_c, ioc_hat, null_ioc.mean(), ioc_sd))
    print("  uniform keystream predicts 1.00000 -> z = %+.2f" % ((ioc_hat - 1.0) / ioc_sd))

    registers = collections.OrderedDict()
    registers["KJV"] = monogram(L210.prose_of(os.path.join(
        os.path.dirname(HERE), "data", "kjv.txt"))[:200000])
    registers["Mabinogion"] = monogram(L210.prose_of(os.path.join(
        os.path.dirname(HERE), "data", "keys", "mabinogion.txt"))[:40000])
    registers["book solved pages"] = monogram(L210.prose_of(os.path.join(
        os.path.dirname(HERE), "data", "keys", "solved_plaintext.txt"), join_lines=True))

    print("\n%22s %11s %11s %11s %10s" % ("keytext register", "own IoCx29", "same p*k", "book p*k", "z (book)"))
    rows = {}
    book = registers["book solved pages"]
    for name, p in registers.items():
        own = ioc_of(p)
        pair = ioc_of(convolve(p, p))
        with_book = ioc_of(convolve(book, p))
        z = (with_book - ioc_hat) / ioc_sd
        rows[name] = {"own": own, "pair": pair, "with_book": with_book, "z": z}
        print("%22s %11.4f %11.4f %11.4f %+10.1f" % (name, own, pair, with_book, z))

    floor = min(rows[name]["z"] for name in rows)
    print("\nverdict: any keystream with English-text monogram statistics is excluded at >= %.0f sigma"
          % floor)
    print("         (the weakest case is the book's own register used as the keytext); a uniform"
          " keystream fits at %+.2f sigma" % ((ioc_hat - 1.0) / ioc_sd))

    out = os.path.join(HERE, "lane_211_monogram_bound.json")
    json.dump({"corpus_ioc": ioc_c, "n": n, "sd": ioc_sd, "registers": rows},
              open(out, "w", encoding="utf-8"), indent=1)
    print("wrote %s" % out)
    return 0


if __name__ == "__main__":
    sys.exit(main())
