#!/usr/bin/env python3
"""Lane 227b -- the word statistics from the source's own separators.

The map's word-level numbers (rule-A segmentation: 2 777 tokens, 4.665 runes/token,
3.205 % single-rune tokens) come from a *reconstruction*: the '-' markers in
data/krisyotam_runes.txt were dropped by the pipeline, so words were rebuilt from the
line breaks and a merge rule.  Lane 227 found the markers are there -- 2 764 of them.
This lane reads the tokens straight off the markers, which is measurement rather than
reconstruction, and reports the difference against the reconstruction the map recorded.

If the two agree, the word-level claims keep their footing and gain a provenance note.
If they disagree, the map's word statistics are the artefact and must be rewritten.

Usage: python3 analysis/lane_227b_word_tokens.py [--json analysis/lane_227b.json]
"""
from __future__ import annotations

import argparse
import collections
import json
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(os.path.dirname(HERE), "src"))

from lp.gematria import RUNES  # noqa: E402

N = len(RUNES)
RUNE_SET = set(RUNES)
LP = os.path.dirname(HERE)
SRC = os.path.join(LP, "data", "krisyotam_runes.txt")


def tokens():
    """Token lengths straight off the '-' markers, enciphered slots only."""
    raw = open(SRC, encoding="utf-8").read()
    slots = raw.split("%")
    out = []
    for i, chunk in enumerate(slots):
        if i >= len(slots) - 2:
            break
        cur = 0
        for ch in chunk:
            if ch in RUNE_SET:
                cur += 1
            elif ch == "-":
                out.append(cur)
                cur = 0
            # line breaks inside a chunk carry no marker: they continue the token
        if cur:
            out.append(cur)
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--json", default="analysis/lane_227b.json")
    args = ap.parse_args()

    lens = np.asarray(tokens())
    lens = lens[lens > 0]
    print("tokens %d  runes %d  mean %.3f  single-rune %d (%.3f%%)"
          % (lens.size, lens.sum(), lens.sum() / lens.size,
             int((lens == 1).sum()), 100.0 * (lens == 1).sum() / lens.size))
    hist = collections.Counter(lens.tolist())
    print("length histogram:",
          " ".join("%d:%d" % (k, hist[k]) for k in sorted(hist)))
    print("max length %d" % lens.max())

    # the reconstruction the map carries
    rec = {"tokens": 2777, "mean_len": 4.665, "single_pct": 3.205}
    print("\nmap's rule-A reconstruction: tokens %d, mean %.3f, single %.3f%%"
          % (rec["tokens"], rec["mean_len"], rec["single_pct"]))
    print("delta: tokens %+d (%.2f%%), mean %+.3f, single %+.3f pp"
          % (lens.size - rec["tokens"],
             100.0 * (lens.size - rec["tokens"]) / rec["tokens"],
             lens.sum() / lens.size - rec["mean_len"],
             100.0 * (lens == 1).sum() / lens.size - rec["single_pct"]))

    out = {"tokens": int(lens.size), "runes": int(lens.sum()),
           "mean_len": float(lens.sum() / lens.size),
           "single_rune": int((lens == 1).sum()),
           "single_pct": float(100.0 * (lens == 1).sum() / lens.size),
           "max_len": int(lens.max()),
           "histogram": {str(k): int(v) for k, v in sorted(hist.items())},
           "reconstruction": rec}
    with open(args.json, "w") as f:
        json.dump(out, f, indent=1)
    print("wrote", args.json)


if __name__ == "__main__":
    main()
