#!/usr/bin/env python3
"""Lane 214 -- number-theoretic keystreams, the family the coverage ledger is missing.

The one solved page *inside* LP2 is enciphered with an arithmetic stream, not with a PRNG and not
with a text: `tests/validate.py` recovers `AN END` (73.jpg, LP2 p56) as k_i = (p_i - 1) mod 29 over
consecutive primes -- the totient of a prime -- applied shift-down, with every `F` a candidate
null. The book says so itself on another solved page: "the primes are sacred, the totient function
is sacred, all things should be encrypted".

So the book's own vocabulary for a keystream is number theory, and yet every GPU lane sweeps PRNG
families and texts. This lane walks the arithmetic family instead, and it uses lane 211's bound as
a *prefilter*: an additive keystream whose mod-29 distribution is skewed cannot produce a flat
ciphertext, and the ciphertext is flat to 0.06 %. Any generator that fails that test is discarded
before a single rune is decoded -- which is most of them, since only sequences with period 29 or a
genuinely equidistributed residue sequence pass.

For each survivor the corpus is decoded both signs and scored with the project quadgram model
(readable about -4.24 per the map, noise about -7.25), against the same stream shuffled as a null.

Usage: python3 lane_214_arithmetic_streams.py [--max-keep 200]
"""
from __future__ import annotations

import collections
import json
import math
import os
import random
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(os.path.dirname(HERE), "src"))

from lp import gematria as gp  # noqa: E402
from lp import score as SC  # noqa: E402
import lane_205_corpus_segmentation as L205  # noqa: E402

N = gp.N
NGRAM = SC.default()
LEN = 12956


# ------------------------------------------------------------------ corpus
def corpus_runes():
    slots = L205.krisyotam_slots()
    out = []
    for index, chunk in enumerate(slots):
        if index >= len(slots) - 2:
            break
        out.extend(gp.RUNE_TO_IDX[ch] for ch in chunk if ch in gp.RUNE_TO_IDX)
    return out[:LEN]


# -------------------------------------------------------------- generators
def primes(count):
    out, sieve = [], bytearray([1]) * 400001
    sieve[0:2] = b"\x00\x00"
    for i in range(2, 400001):
        if sieve[i]:
            out.append(i)
            if len(out) >= count:
                break
            for j in range(i * i, 400001, i):
                sieve[j] = 0
    return out


def phi_table(limit):
    phi = list(range(limit + 1))
    for i in range(2, limit + 1):
        if phi[i] == i:
            for j in range(i, limit + 1, i):
                phi[j] -= phi[j] // i
    return phi


def sigma_tau(limit):
    sigma = [0] * (limit + 1)
    tau = [0] * (limit + 1)
    for i in range(1, limit + 1):
        for j in range(i, limit + 1, i):
            sigma[j] += i
            tau[j] += 1
    return sigma, tau


def pi_table(limit):
    out, count = [0] * (limit + 1), 0
    sieve = bytearray([1]) * (limit + 1)
    sieve[0:2] = b"\x00\x00"
    for i in range(2, limit + 1):
        if sieve[i]:
            count += 1
            for j in range(i * i, limit + 1, i):
                sieve[j] = 0
        out[i] = count
    return out


def gamma_digits_b29(count):
    """pi, e and sqrt2 expressed in base 29 from integer arithmetic only (no dependencies)."""
    streams = {}
    scale = 20000
    sys.set_int_max_str_digits(max(scale + 1000, 10000))
    # e = sum 1/k!
    from math import factorial
    e_num = 0
    for k in range(200):
        e_num += 10 ** scale // factorial(k)
    # pi by Machin: pi = 16 atan(1/5) - 4 atan(1/239)
    def arctan_inv(x):
        total, term, n, sign = 0, 10 ** scale // x, 1, 1
        while term:
            total += sign * (term // n)
            term //= x * x
            n += 2
            sign = -sign
        return total
    pi_num = 16 * arctan_inv(5) - 4 * arctan_inv(239)
    # sqrt2 by Newton
    r = 10 ** scale
    for _ in range(60):
        r = (r + 2 * 10 ** (2 * scale) // r) // 2
    for name, value in (("e", e_num), ("pi", pi_num), ("sqrt2", r)):
        digits, out = str(value), []
        pos = 0
        acc = 0
        bits = 0
        for ch in digits:
            acc = acc * 10 + int(ch)
            bits += 1
            if bits >= 12:
                out.append(acc % N)
                acc //= N
                bits = 0
                if len(out) >= count:
                    break
        streams[name] = out
    return streams


def generators(count):
    """name -> list of integers (not yet reduced mod 29)."""
    pr = primes(count + 10)
    gens = collections.OrderedDict()
    gens["prime"] = pr[:count]
    gens["prime-1"] = [p - 1 for p in pr[:count]]
    gens["prime+1"] = [p + 1 for p in pr[:count]]
    gens["prime^2"] = [p * p for p in pr[:count]]
    gens["prime gap"] = [pr[i + 1] - pr[i] for i in range(count)]
    gens["index*prime"] = [i * p for i, p in enumerate(pr[:count])]
    limit = count + 10
    phi = phi_table(limit)
    sigma, tau = sigma_tau(limit)
    pi = pi_table(limit)
    gens["phi(n)"] = phi[1:count + 1]
    gens["sigma(n)"] = sigma[1:count + 1]
    gens["tau(n)"] = tau[1:count + 1]
    gens["pi(n)"] = pi[1:count + 1]
    gens["n"] = list(range(1, count + 1))
    gens["n^2"] = [n * n for n in range(1, count + 1)]
    gens["n^3"] = [n ** 3 for n in range(1, count + 1)]
    gens["triangular"] = [n * (n + 1) // 2 for n in range(1, count + 1)]
    fact, facs = 1, []
    for n in range(1, count + 1):
        fact *= n
        facs.append(fact)
    gens["n!"] = facs
    gens["p(n) partitions"] = None  # placeholder, filled below if cheap
    fib, a, b = [], 0, 1
    for _ in range(count):
        fib.append(a)
        a, b = b, a + b
    gens["fibonacci"] = fib
    for name, digits in gamma_digits_b29(count).items():
        gens["digits of " + name] = digits
    gens.pop("p(n) partitions", None)
    return {k: v for k, v in gens.items() if v and len(v) >= count}


def ioc_x_n(seq):
    counts = collections.Counter(seq)
    n = len(seq)
    return sum(1 for _ in ()) or sum(c * c for c in counts.values()) / (n * n) * N


def decode(corpus, stream, sign):
    idx = [(c + sign * k) % N for c, k in zip(corpus, stream)]
    text = "".join(gp.IDX_TO_TRANS[i] for i in idx)
    return NGRAM.score_norm(text), text


def main(argv):
    max_keep = 400
    for i, arg in enumerate(argv):
        if arg == "--max-keep":
            max_keep = int(argv[i + 1])

    corpus = corpus_runes()
    print("corpus: %d runes" % len(corpus))

    gens = generators(LEN)
    print("generators: %d" % len(gens))

    # flatness prefilter: the corpus is flat to 0.06 %, so any stream whose own mod-29 distribution
    # is skewed cannot be the key. sd of IoC x 29 at this length is 0.00057, so admit |z| <= 5.
    rows, kept = [], []
    for name, values in gens.items():
        seq = [int(v) % N for v in values[:LEN]]
        if len(seq) < LEN:
            continue
        ioc = ioc_x_n(seq)
        z = (ioc - 1.0) / 0.00057
        rows.append({"generator": name, "ioc": ioc, "z": z})
        if abs(z) <= 5.0:
            kept.append((name, seq))
    rows.sort(key=lambda r: abs(r["z"]))
    print("\n%2s %-22s %9s %8s" % ("", "generator", "IoCx29", "z"))
    for row in rows:
        print("%2s %-22s %9.4f %+8.1f"
              % ("ok" if abs(row["z"]) <= 5 else "--", row["generator"], row["ioc"], row["z"]))
    print("\n%d of %d generators pass the flatness prefilter; the rest cannot produce a flat"
          " ciphertext and are discarded without decoding" % (len(kept), len(rows)))

    best = []
    for name, seq in kept[:max_keep]:
        for sign in (-1, 1):
            sc, text = decode(corpus, seq, sign)
            best.append({"generator": name, "sign": sign, "score": sc, "text": text[:120]})
    best.sort(key=lambda r: -r["score"])
    print("\nbest decodes (readable ~-4.24, noise ~-7.25 on this instrument):")
    for row in best[:10]:
        print("  %+d %-22s %7.3f  %s" % (row["sign"], row["generator"], row["score"], row["text"][:60]))

    if best:
        name, seq = kept[0]
        shuffled = seq[:]
        random.Random(3301).shuffle(shuffled)
        null_sc, _ = decode(corpus, shuffled, -1)
        print("\nnull (same stream, shuffled): %.3f" % null_sc)

    out = os.path.join(HERE, "lane_214_arithmetic_streams.json")
    json.dump({"generators": rows, "kept": [k for k, _ in kept], "best": best[:20]},
              open(out, "w", encoding="utf-8"), indent=1)
    print("wrote %s" % out)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
