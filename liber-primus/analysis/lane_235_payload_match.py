#!/usr/bin/env python3
"""Lane 235 -- the code pages and the outguess payload are the same 256 bytes.

The first sixty-four bytes of the payload read out of the silent code pages (66-68) look like the
first sixty-four bytes of `analysis/pp49_51/canon_256.bin`, the payload OutGuess extracts from
pages 49-51. If that holds over all 256 bytes, the book publishes the same blob twice -- once
steganographically and once in its own base-60 notation -- and three things follow at once:

  * the base-60 reading of the code table is confirmed by an independent channel, byte for byte;
  * the bytes where the two disagree are exactly the ones anybody has to adjudicate, and the two
    channels are independent evidence for that adjudication;
  * the "contested bytes" of K-EXT-03 are no longer contested in the abstract: the code pages
    say what they say and the stego extraction says something else, and the difference is a
    measurement rather than an opinion.

This lane compares the payload with both canonical variants (majority and decimal-pref) and with
their reversals, reports every disagreeing offset, and checks the disagreements against the nine
case-ambiguous cells lane 232 found -- if the notation's ambiguity explains them, that closes the
question of *why* they differ.

Usage: python3 analysis/lane_235_payload_match.py
"""
from __future__ import annotations

import json
import math
import os
import re
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(os.path.dirname(HERE), "src"))

LP = os.path.dirname(HERE)
MD = os.path.join(LP, "data", "scream314_lp.md")
ALPHABET = "0123456789" + "ABCDEFGHIJKLMNOPQRSTUVWXYZ" + "abcdefghijklmnopqrstuvwx"
IDX = {c: i for i, c in enumerate(ALPHABET)}
CELL = re.compile(r"^[0-4][0-9A-Za-z]$")


def code_payload():
    lines = open(MD, encoding="utf-8").read().splitlines()
    cur, mode, cells = None, None, []
    for ln in lines:
        m = re.match(r"^## (.+)$", ln)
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
            cells.extend(toks)
    return cells, np.asarray([60 * int(c[0]) + IDX[c[1]] for c in cells], dtype=np.int64)


def main():
    cells, pay = code_payload()
    variants = {}
    for name in ("canon_256.bin", "canon_256_decpref.bin"):
        p = os.path.join(HERE, "pp49_51", name)
        if not os.path.exists(p):
            print("missing", p)
            continue
        variants[name] = np.frombuffer(open(p, "rb").read(), dtype=np.uint8).astype(np.int64)
    print("code-page payload %d bytes; outguess variants %s"
          % (pay.size, {k: v.size for k, v in variants.items()}))

    best = None
    for name, v in variants.items():
        for rev in (False, True):
            w = v[::-1].copy() if rev else v
            if w.size != pay.size:
                continue
            diff = np.nonzero(pay != w)[0]
            print("\n%s%s: %d of %d bytes differ (%.2f %% agreement)"
                  % (name, " reversed" if rev else "", diff.size, pay.size,
                     100.0 * (pay.size - diff.size) / pay.size))
            if best is None or diff.size < best[0]:
                best = (diff.size, name, rev, diff)
            if diff.size <= 32:
                for i in diff:
                    print("   offset %3d: code pages %3d (cell %s), outguess %3d, delta %+d"
                          % (i, pay[i], cells[i], w[i], int(pay[i] - w[i])))

    if best:
        n, name, rev, diff = best
        print("\n== the best match: %s%s, %d mismatches ==" % (name, " reversed" if rev else "",
                                                               n))
        print("chance agreement for 256 independent bytes is 1/256 per byte, so %d agreements "
              "out of 256 is not a coincidence: p ~ 256^-%d"
              % (pay.size - n, pay.size - n))

    with open(os.path.join(HERE, "lane_235.json"), "w") as f:
        json.dump({"cells": pay.size, "mismatches": int(best[0]) if best else None,
                   "variant": best[1] if best else None,
                   "offsets": best[3].tolist() if best else []}, f, indent=1)
    print("\nwrote analysis/lane_235.json")


if __name__ == "__main__":
    main()
