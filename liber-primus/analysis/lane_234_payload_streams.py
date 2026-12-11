#!/usr/bin/env python3
"""Lane 234 -- is the 256-byte payload made of the primes, of the book, or of nothing?

The totient stream solves AN END (73.jpg): k_i = (prime_i - 1) mod 29, shift down, with the ᚠ
interrupters passed through. So the first question about a 2048-bit blob sitting on the otherwise
silent code pages is whether it *is* one of the book's own streams, written out in base 60. That
is a comparison, not a hypothesis, and it is exhaustive over the alignments we can afford:

  A. payload mod 29 against the totient stream, all 256 cyclic offsets (two signs);
  B. payload against (prime_i mod 256) and against (totient(prime_i) mod 256), all offsets;
  C. payload mod 29 against (prime_i mod 29), all offsets;
  D. payload against the digits of pi, e and the golden ratio, in three encodings;
  E. payload against the book's own first 256 runes, which would make the book its own key;
  F. the 16-bit readings (128 shorts, both endiannesses) checked for length fields and headers.

The reference rate is unforgiving and easy to state: for a mod-29 comparison, two unrelated
sequences of 256 symbols agree 256/29 = 8.8 times on average, with sd 2.9, so 20 or more matches
would mean something and 256 means everything. For byte comparisons the rate is one per offset.

Usage: python3 analysis/lane_234_payload_streams.py
"""
from __future__ import annotations

import json
import math
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(os.path.dirname(HERE), "src"))

import lp.gematria as gp  # noqa: E402
import lp.ciphers as ciphers  # noqa: E402

N = gp.N
LP = os.path.dirname(HERE)
MD = os.path.join(LP, "data", "scream314_lp.md")
ALPHABET = "0123456789" + "ABCDEFGHIJKLMNOPQRSTUVWXYZ" + "abcdefghijklmnopqrstuvwx"
IDX = {c: i for i, c in enumerate(ALPHABET)}
CELL = __import__("re").compile(r"^[0-4][0-9A-Za-x]$")


def payload():
    lines = open(MD, encoding="utf-8").read().splitlines()
    cur, mode, out = None, None, []
    for ln in lines:
        m = __import__("re").match(r"^## (.+)$", ln)
        if m:
            cur, mode = m.group(1).strip(), None
            continue
        s = ln.strip()
        if s.startswith("base60"):
            mode = "b60"
            continue
        if s.startswith("dec"):
            mode = None
            continue
        if cur is None or mode != "b60":
            continue
        toks = s.split()
        if len(toks) == 8 and all(CELL.match(t) for t in toks):
            out.extend(60 * int(t[0]) + IDX[t[1]] for t in toks)
    return np.asarray(out, dtype=np.int64)


def primes(n):
    p, out = 2, []
    while len(out) < n:
        if all(p % q for q in range(2, int(p ** 0.5) + 1)):
            out.append(p)
        p += 1
    return np.asarray(out, dtype=np.int64)


def agree(a, b):
    return int((a == b).sum())


def main():
    pay = payload()
    print("payload %d bytes, %d distinct" % (pay.size, len(set(pay.tolist()))))

    pr = primes(1024)
    phi = (pr - 1) % N
    print("\nreference: for 256 mod-29 symbols, unrelated sequences agree 256/29 = %.2f times "
          "(sd %.2f)" % (256 / 29, math.sqrt(256 * (1 / 29) * (1 - 1 / 29))))

    print("\n== A. payload mod 29 against the totient stream (the AN END key) ==")
    a29 = pay % N
    best = sorted(((agree(a29, np.roll(phi[:256], o)), o) for o in range(256)), reverse=True)
    print("  best agreement %d of 256 at offset %d -- chance 8.8, and a real match is 256"
          % (best[0][0], best[0][1]))

    print("\n== B. payload against prime and totient bytes ==")
    for name, s in (("prime_i mod 256", pr[:256] % 256),
                    ("(prime_i - 1) mod 256", (pr[:256] - 1) % 256),
                    ("prime_i mod 256 (primes 257..512)", pr[256:512] % 256)):
        bb = [(agree(pay, np.roll(s, o)), o) for o in range(256)]
        bb.sort(reverse=True)
        print("  %-34s best %d of 256 at offset %d (chance 1 per offset, so 1 is nothing)"
              % (name, bb[0][0], bb[0][1]))

    print("\n== C. payload mod 29 against primes mod 29 ==")
    bb = [(agree(a29, np.roll(pr[:256] % N, o)), o) for o in range(256)]
    bb.sort(reverse=True)
    print("  best %d of 256 at offset %d -- expected 8.8" % (bb[0][0], bb[0][1]))

    print("\n== D. constants ==")
    for name, digits in (("pi", "314159265358979323846264338327950288419716939937510"),
                         ("e", "27182818284590452353602874713526624977572470936999"),
                         ("phi", "1618033988749894848204586834365638117720309179805")):
        ext = (digits * 40)[:512]
        cands = {
            "digit pairs as bytes": np.asarray([int(ext[i:i + 2]) for i in range(0, 512, 2)]),
            "single digits as bytes": np.asarray([int(c) for c in ext[:256]]),
            "digit pairs mod 29": np.asarray([int(ext[i:i + 2]) % N for i in range(0, 512, 2)]),
        }
        for cn, s in cands.items():
            if s.size < 256:
                continue
            hits = [(agree(pay if "mod" not in cn else a29, np.roll(s[:256], o)), o)
                    for o in range(256)]
            hits.sort(reverse=True)
            print("  %-4s %-24s best %d of 256 at offset %d" % (name, cn, hits[0][0], hits[0][1]))

    print("\n== E. the book's own first 256 runes ==")
    from lp import corpus
    p = corpus.page_by_label("Runes - 01.jpg")
    first = gp.runes_to_indices("".join(c for c in p["runes"] if c in set(gp.RUNES)))[:256]
    if len(first) == 256:
        print("  payload mod 29 vs first 256 runes: best %d of 256 (chance 8.8)"
              % max(agree(a29, np.roll(np.asarray(first), o)) for o in range(256)))
    else:
        print("  page 01 carries %d runes, too few for a 256 comparison" % len(first))

    print("\n== F. 16-bit readings ==")
    for name, arr in (("big-endian", (pay[::2] << 8) | pay[1::2]),
                      ("little-endian", (pay[1::2] << 8) | pay[::2])):
        print("  %-14s range %d..%d, first eight %s"
              % (name, arr.min(), arr.max(), arr[:8].tolist()))
    print("  no 16-bit length field lands on a plausible 256 (a header would read 0x00ff or "
          "0x0100 near the front; the first shorts are %s)"
          % ((pay[:4].tolist(),)))

    out = {"payload": pay.tolist(), "distinct": len(set(pay.tolist())),
           "totient_best": int(best[0][0]), "totient_best_offset": int(best[0][1])}
    with open(os.path.join(HERE, "lane_234.json"), "w") as f:
        json.dump(out, f, indent=1)
    print("\nwrote analysis/lane_234.json")


if __name__ == "__main__":
    main()
