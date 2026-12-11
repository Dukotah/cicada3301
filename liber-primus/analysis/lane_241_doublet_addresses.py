#!/usr/bin/env python3
"""Lane 241 -- locating the 86 doublets on the page masters.

The whole mechanism story rests on them: LP2 carries 86 adjacent-equal runes where an independent
stream must carry 446, and the surviving explanation is an encoder-side filter that suppresses
repeats (K-STR-09, retention 0.193). The rival explanation has never been excluded by looking:
a transcriber who saw two identical runes drawn side by side may have written one, which would
remove ~360 doublets from the record without any cipher doing anything.

K-EXT-08 says the only image-based test on record does not support the merge, but it is an
automated classifier on someone else's pipeline and its threshold was contaminated. The masters
are in the repository now and can be read by eye, so the question becomes checkable: for a
transcribed doublet, does the page draw the glyph once or twice?

This lane does the addressing. It maps every doublet position in the concatenated enciphered
stream back to (page label, line within the page, column within the line) using the corpus
markdown, which preserves the printed line breaks, and prints the context needed to find each one
on a rendered page.

Usage: python3 analysis/lane_241_doublet_addresses.py [--limit 12]
"""
from __future__ import annotations

import argparse
import json
import os
import re
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(os.path.dirname(HERE), "src"))

import lp.gematria as gp  # noqa: E402

RUNE_SET = set(gp.RUNES)
LP = os.path.dirname(HERE)
MD = os.path.join(LP, "data", "scream314_lp.md")


def pages_with_lines():
    """[(label, [line_rune_strings])] for the enciphered slots, in book order."""
    lines = open(MD, encoding="utf-8").read().splitlines()
    out, cur, in_runes = [], None, False
    for ln in lines:
        m = re.match(r"^## (.+)$", ln)
        if m:
            if cur:
                out.append(cur)
            cur = [m.group(1).strip(), []]
            in_runes = False
            continue
        if cur is None:
            continue
        if ln.strip().startswith("Runes:"):
            in_runes = True
            continue
        if ln.strip().startswith("**Key:**") or ln.strip().startswith("Outguess"):
            in_runes = False
            continue
        if in_runes:
            s = "".join(ch for ch in ln if ch in RUNE_SET)
            if s:
                cur[1].append(s)
    if cur:
        out.append(cur)
    # the two plaintext slots at the end are not ciphertext
    return [(lab, ls) for lab, ls in out if ls][:-2]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--limit", type=int, default=12)
    args = ap.parse_args()

    pages = pages_with_lines()
    print("pages with rune lines: %d" % len(pages))
    total = sum(len(l) for _, ls in pages for l in ls)
    print("runes over all lines: %d" % total)

    # walk in order, tracking (page, line, column) and the flat position
    hits = []
    pos = 0
    for pi, (lab, lines) in enumerate(pages):
        for li, line in enumerate(lines):
            idx = gp.runes_to_indices(line)
            for ci in range(len(idx)):
                if pos > 0 and idx[ci] == prev and ci > 0 and idx[ci - 1] == idx[ci]:
                    hits.append({"pos": pos, "page": lab, "page_i": pi, "line": li,
                                 "col": ci, "rune": line[ci],
                                 "line_text": line, "n_in_line": len(idx)})
                prev = idx[ci]
                pos += 1
    print("doublets found this way: %d (the flat stream census gives 86)" % len(hits))

    by_page = {}
    for h in hits:
        by_page.setdefault(h["page"], []).append(h)
    print("\npages carrying at least one doublet: %d" % len(by_page))
    for lab in sorted(by_page, key=lambda x: -len(by_page[x]))[:8]:
        print("  %-22s %d doublet(s), %d lines"
              % (lab, len(by_page[lab]), len(dict(pages)[lab])))

    print("\n== the first %d, with context to find them on the page ==" % args.limit)
    for h in hits[:args.limit]:
        print("\n%s  line %d of the page, column %d, rune %s (U+%04X)"
              % (h["page"], h["line"] + 1, h["col"], h["rune"], ord(h["rune"])))
        print("   line has %d runes; transcribed as:" % h["n_in_line"])
        print("   %s" % h["line_text"])

    with open(os.path.join(HERE, "lane_241.json"), "w") as f:
        json.dump({"count": len(hits), "by_page": {k: len(v) for k, v in by_page.items()},
                   "first": hits[:args.limit]}, f, indent=1, ensure_ascii=False)
    print("\nwrote analysis/lane_241.json")


if __name__ == "__main__":
    main()
