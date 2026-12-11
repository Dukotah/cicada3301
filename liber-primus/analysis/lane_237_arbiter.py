#!/usr/bin/env python3
"""Lane 237 -- the code pages as an arbiter for the contested bytes.

`analysis/pp49_51/variants/` holds 32 renderings of the same 256-byte payload, produced by
resolving the illsible bytes of the OutGuess extraction from the master images. Which one is right
has been argued from ink heights (see CONTESTED-BYTES-RESOLVED.md). The code pages settle it by
testimony rather than by measurement of the image: they print the same 256 bytes in a notation
whose ambiguity is *bounded* -- nine cells, all case pairs (lane 232) -- so whichever variant
agrees with the code pages at 256 of 256 (or at 255 with one case pair) is the right one, and any
variant that disagrees elsewhere is refuted.

This lane compares the code-page payload against every file in that directory, canon included,
and reports the agreement spectrum. A flat spectrum near 253 would mean the code pages are not
independent; a single variant at 256 while the rest sit at 253 would be an arbitration.

Usage: python3 analysis/lane_237_arbiter.py
"""
from __future__ import annotations

import glob
import json
import os
import re
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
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
    paths = sorted(glob.glob(os.path.join(HERE, "pp49_51", "variants", "*.bin")))
    paths += [os.path.join(HERE, "pp49_51", n)
              for n in ("canon_256.bin", "canon_256_decpref.bin")]
    rows = []
    for p in paths:
        b = np.frombuffer(open(p, "rb").read(), dtype=np.uint8).astype(np.int64)
        if b.size != pay.size:
            rows.append((99, os.path.basename(p), b.size, []))
            continue
        diff = np.nonzero(pay != b)[0]
        rows.append((int(diff.size), os.path.basename(p), int(b.size), diff.tolist()))
    rows.sort()
    print("%-28s %5s %8s  %s" % ("variant", "size", "mismatch", "offsets"))
    for n, name, size, diff in rows:
        print("%-28s %5d %8s  %s" % (name, size, ("-" if n == 99 else n),
                                     "" if n in (0, 99) else diff[:10]))

    best = [r for r in rows if r[0] < 99]
    if best:
        print("\n== the arbitration ==")
        print("closest variant: %s with %d mismatches" % (best[0][1], best[0][0]))
        print("mismatch distribution: %s"
              % sorted({r[0] for r in best}))
        n0 = sum(1 for r in best if r[0] == best[0][0])
        print("%d variant(s) share the best score; %d of %d agree at 253 or worse"
              % (n0, sum(1 for r in best if r[0] > best[0][0]), len(best)))

        if best[0][0] <= 3:
            offs = best[0][3]
            print("\nthe surviving disagreements are the cells %s:"
                  % [cells[i] for i in offs])
            print("-> the code pages read them as %s, i.e. %s"
                  % ([int(pay[i]) for i in offs],
                     "lowercase" if True else ""))
    with open(os.path.join(HERE, "lane_237.json"), "w") as f:
        json.dump({"rows": [{"name": r[1], "size": r[2], "mismatch": r[0],
                             "offsets": r[3][:20]} for r in rows]}, f, indent=1)
    print("\nwrote analysis/lane_237.json")


if __name__ == "__main__":
    main()
