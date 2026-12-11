#!/usr/bin/env python3
"""Lane 217 -- the same question as lane 216, answered with the rig's own beam instead of a greedy pass.

Lane 216 left K-EX-14 bounded rather than closed, for one reason: it decided the null/keep question
at each `F` greedily, and greedy is not a search. The rig already contains the search that recovers
AN END -- `solve.find_interrupters`, a beam over the subset of nulls pruned by the quadgram score --
so the honest test is to point that, unmodified, at the four streams that survive lane 214's
flatness prefilter and at every page in turn.

The stream offset is the page's cumulative rune index, because lane 215 showed pages do not share a
keystream. Both signs are tried, since the book itself uses shift-down on AN END and shift-up
elsewhere (`shift+0` on 05.jpg is a shift too).

If a page is right, this finds it: the beam is the instrument that already decrypts one page of this
book. If nothing rises, the arithmetic family is closed by search rather than by wishful scanning.

Usage: python3 lane_217_interrupter_beam.py [--beam 200]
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
from lp import solve as SOLVE  # noqa: E402
import lane_205_corpus_segmentation as L205  # noqa: E402
import lane_214_arithmetic_streams as L214  # noqa: E402

N = gp.N
NGRAM = SC.default()


def pages_with_offsets():
    out, offset = [], 0
    slots = L205.krisyotam_slots()
    for index, chunk in enumerate(slots):
        if index >= len(slots) - 2:
            break
        runes = "".join(ch for ch in chunk if ch in gp.RUNE_TO_IDX)
        if runes:
            out.append((index, offset, runes))
            offset += len(runes)
    return out


def main(argv):
    beam = 200
    for i, arg in enumerate(argv):
        if arg == "--beam":
            beam = int(argv[i + 1])

    pages = pages_with_offsets()
    total = sum(len(p[2]) for p in pages)
    print("%d pages, %d runes, beam %d" % (len(pages), total, beam))

    gens = L214.generators(total)
    kept = []
    for name, values in gens.items():
        seq = [int(v) % N for v in values[:total]]
        if len(seq) < total:
            continue
        if abs(L214.ioc_x_n(seq) - 1.0) / 0.00057 <= 5.0:
            kept.append((name, seq))
    print("streams: %s" % [name for name, _ in kept])

    results = []
    for name, seq in kept:
        for sign in (-1, 1):
            best = None
            for index, offset, runes in pages:
                stream = seq[offset:offset + len(runes) + 8]
                try:
                    res = SOLVE.find_interrupters(runes, stream, sign=sign,
                                                  beam_width=beam, scorer=NGRAM)
                except Exception as error:               # noqa: BLE001 - report, never hide
                    results.append({"generator": name, "sign": sign, "page": index,
                                    "score": -99.0, "error": str(error)[:80]})
                    continue
                score = float(res["score_norm"])
                row = {"generator": name, "sign": sign, "page": index, "score": score,
                       "nulls": int(res["n_interrupters"]), "text": res["plaintext"][:80]}
                results.append(row)
                if best is None or score > best["score"]:
                    best = row
            if best:
                print("  %-14s %+d best page %-3s %.3f (%d nulls) %s"
                      % (name, sign, best["page"], best["score"], best.get("nulls", 0),
                         best.get("text", "")[:40]))

    results.sort(key=lambda r: -r["score"])
    print("\ntop of 440 page/stream combinations (readable about -4.24, noise about -7.25):")
    for row in results[:8]:
        print("  %-14s %+d page %-3s %.3f  %s"
              % (row["generator"], row["sign"], row["page"], row["score"], row.get("text", "")[:50]))

    flagged = [r for r in results if r["score"] > -5.5]
    print("\nabove -5.5: %d of %d" % (len(flagged), len(results)))
    best = results[0]["score"] if results else None
    print("best overall %.3f -- %s" % (best, "LOOK" if best and best > -5.5 else "nothing"))

    out = os.path.join(HERE, "lane_217_interrupter_beam.json")
    json.dump({"beam": beam, "results": results[:80]}, open(out, "w", encoding="utf-8"), indent=1)
    print("wrote %s" % out)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
