#!/usr/bin/env python3
"""Lane 216 -- continuous arithmetic stream plus the book's own interrupter mechanism.

Lane 214 decoded the surviving arithmetic streams additively and got noise. Lane 215 then killed
the "same stream restarts on every page" reading, so the only version left is a stream that runs
continuously through the book. What lane 214 could not model is the other half of the book's own
mechanism: on AN END every `F` is a *candidate null*, and the rig recovers that page only by
deciding those nulls.

So this lane decodes each page with the stream offset equal to the page's cumulative rune index and
a decision at every `F`: keep it (the key advances) or skip it (a null, key does not advance).
Decisions are taken greedily by local quadgram gain, because a full beam over the whole book is
intractable and because a greedy pass is enough to answer the only question worth asking first:
does any page move from noise (-7.25) toward readable (-4.24)? If one does, the beam is worth it
on that page alone.

Usage: python3 lane_216_interrupters.py
"""
from __future__ import annotations

import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(os.path.dirname(HERE), "src"))

from lp import gematria as gp  # noqa: E402
from lp import score as SC  # noqa: E402
import lane_205_corpus_segmentation as L205  # noqa: E402
import lane_214_arithmetic_streams as L214  # noqa: E402

N = gp.N
NGRAM = SC.default()
F_IDX = gp.RUNE_TO_IDX["ᚠ"]


def pages_with_offsets():
    out, offset = [], 0
    slots = L205.krisyotam_slots()
    for index, chunk in enumerate(slots):
        if index >= len(slots) - 2:
            break
        idx = [gp.RUNE_TO_IDX[ch] for ch in chunk if ch in gp.RUNE_TO_IDX]
        if idx:
            out.append((index, offset, idx))
            offset += len(idx)
    return out


def decode_page(page, stream, offset, sign, use_interrupters=True):
    out = []
    key = offset
    for c in page:
        take = True
        if use_interrupters and c == F_IDX and key < len(stream):
            # greedy: compare the local quadgram score with this F enciphered versus nulled
            kept = (c + sign * stream[key]) % N
            before = "".join(gp.IDX_TO_TRANS[i] for i in out[-3:])
            with_char = before + gp.IDX_TO_TRANS[kept % N]
            without = before + ""
            gain_keep = NGRAM.score(with_char) if len(with_char) >= 4 else 0.0
            gain_skip = NGRAM.score(without) if len(without) >= 4 else 0.0
            take = gain_keep >= gain_skip
        if take:
            out.append((c + sign * stream[key]) % N)
            key += 1
        if key >= len(stream):
            break
    return NGRAM.score_norm("".join(gp.IDX_TO_TRANS[i] for i in out))


def main():
    pages = pages_with_offsets()
    total = sum(len(p[2]) for p in pages)
    print("%d pages, %d runes" % (len(pages), total))

    gens = L214.generators(total)
    kept = []
    for name, values in gens.items():
        seq = [int(v) % N for v in values[:total]]
        if len(seq) < total:
            continue
        if abs(L214.ioc_x_n(seq) - 1.0) / 0.00057 <= 5.0:
            kept.append((name, seq))
    print("streams passing the flatness prefilter: %s" % [name for name, _ in kept])

    results = []
    for name, seq in kept:
        for sign in (-1, 1):
            for use in (True, False):
                scores = []
                for index, offset, page in pages:
                    scores.append((decode_page(page, seq, offset, sign, use), index))
                scores.sort(reverse=True)
                results.append({"generator": name, "sign": sign, "interrupters": use,
                                "best_page": scores[0][1], "best": scores[0][0],
                                "median": scores[len(scores) // 2][0]})
    results.sort(key=lambda r: -r["best"])
    print("\n%2s %-14s %4s %5s %9s %8s %8s" % ("", "generator", "sign", "nulls", "best page", "best", "median"))
    for row in results[:12]:
        print("%2s %-14s %+4d %5s %9s %8.3f %8.3f"
              % ("**" if row["best"] > -5.5 else "", row["generator"], row["sign"],
                 "on" if row["interrupters"] else "off", row["best_page"], row["best"], row["median"]))

    flagged = [r for r in results if r["best"] > -5.5]
    print("\npages above -5.5 (readable is about -4.24, noise about -7.25): %d" % len(flagged))
    for row in flagged[:10]:
        print("  %s %+d interrupters=%s page %s at %.3f"
              % (row["generator"], row["sign"], row["interrupters"], row["best_page"], row["best"]))

    out = os.path.join(HERE, "lane_216_interrupters.json")
    json.dump({"results": results}, open(out, "w", encoding="utf-8"), indent=1)
    print("wrote %s" % out)
    return 0


if __name__ == "__main__":
    sys.exit(main())
