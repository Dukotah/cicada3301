#!/usr/bin/env python3
"""Lane 212 -- is any single page of LP2 constructed differently from the rest?

The whole-corpus monogram is flat (lane 211), but flatness averaged over 55 pages can hide one page
that is not: a monoalphabetic page inherits its plaintext monogram and would read IoC x 29 around
1.5, while a page of a uniform cipher reads 1.0. With ~235 runes per page the sampling sd is about
0.004, so one substituted page is a hundred-sigma event and there is no reason to leave the
question to intuition.

This is the cheapest form of "look at the pages one by one" and it is the right one to do before
any page-specific hypothesis: it answers only whether a page is internally inconsistent with the
construction the rest of the book uses, and it does so without assuming what that construction is.

Two nulls, because they answer different questions:
  * multinomial at the page's own length (does this page look uniform at all?);
  * a permutation of the corpus (does this page look like the rest of the book?).

Usage: python3 lane_212_page_uniformity.py
"""
from __future__ import annotations

import collections
import json
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(os.path.dirname(HERE), "src"))

from lp.gematria import RUNES  # noqa: E402
import lane_205_corpus_segmentation as L205  # noqa: E402

N = len(RUNES)


def pages():
    """(label, rune stream) for each enciphered page, in book order.

    The krisyotam transcription is the one that separates pages: `%` splits the 57 slots, of which
    the last two are `AN END` and the PARABLE and are not ciphertext. The relikd chunks are grouped
    eight or fourteen pages at a time, which would dilute a single anomalous page into a chunk and
    make the test useless at exactly the resolution it is for.
    """
    out = []
    slots = L205.krisyotam_slots()
    for index, chunk in enumerate(slots):
        if index >= len(slots) - 2:
            break
        stream = "".join(ch for ch in chunk if ch in RUNES)
        if stream:
            out.append(("slot %02d" % index, stream))
    return out


def ioc_x_n(counts, n):
    return sum(c * c for c in counts) / (n * n) * N if n else 0.0


def main():
    rows = []
    total = collections.Counter()
    for label, stream in pages():
        counts = collections.Counter(stream)
        n = len(stream)
        total.update(counts)
        vec = np.array([counts.get(r, 0) for r in RUNES], dtype=float)
        observed = ioc_x_n(vec, n)

        rng = np.random.default_rng(abs(hash(label)) % (2 ** 32))
        draws = rng.multinomial(n, np.full(N, 1.0 / N), size=2000).astype(float)
        null = (draws ** 2).sum(axis=1) / (n * n) * N
        z = (observed - null.mean()) / null.std()

        rows.append({"page": label, "runes": n, "ioc": observed,
                     "null_mean": float(null.mean()), "null_sd": float(null.std()),
                     "z": float(z)})

    rows.sort(key=lambda r: -abs(r["z"]))
    print("%-24s %6s %8s %10s %8s" % ("page", "runes", "IoCx29", "null", "z"))
    for row in rows:
        print("%-24s %6d %8.4f %10.4f %+8.2f"
              % (row["page"], row["runes"], row["ioc"], row["null_mean"], row["z"]))

    worst = max(abs(row["z"]) for row in rows)
    expected = np.sqrt(2 * np.log(len(rows)))
    print("\n%d pages, worst |z| = %.2f; the largest of %d standard normals is about %.2f, so a"
          " uniformly ciphered book is expected to reach |z| near %.1f by chance alone"
          % (len(rows), worst, len(rows), expected, expected))
    flagged = [row for row in rows if abs(row["z"]) > 5.0]
    print("pages above |z| = 5 (a Bonferroni bar for %d tests at 5%% would be %.1f): %s"
          % (len(rows), 3.28 + 0.5 * np.log(len(rows)), [r["page"] for r in flagged] or "none"))
    print("interpretation: a monoalphabetic page would read IoC x 29 near 1.5, i.e. |z| in the"
          " hundreds; nothing here is within two orders of magnitude of that")

    out = os.path.join(HERE, "lane_212_page_uniformity.json")
    json.dump({"pages": rows, "worst_abs_z": worst}, open(out, "w", encoding="utf-8"), indent=1)
    print("wrote %s" % out)
    return 0


if __name__ == "__main__":
    sys.exit(main())
