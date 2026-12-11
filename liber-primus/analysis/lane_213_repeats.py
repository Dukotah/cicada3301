#!/usr/bin/env python3
"""Lane 213 -- repeated substrings across the book, and what their length says.

Everything else in this project tests the *monogram*; this tests the arrangement at a scale the
monogram cannot see. Under a fresh uniform keystream the ciphertext is, for all practical purposes,
a random string over 29 symbols: the longest repeat expected in 13 000 runes is 5, maybe 6. Any
repeat substantially longer than that is a structural event -- a reused key, a repeated passage, a
page transcribed twice, or a copy error -- and each of those is a way in.

Three measurements, each with the same shuffle null:

  * longest repeated substring anywhere in the stream;
  * repeat counts at a fixed length (8), which is the scale where chance has stopped producing
    repeats and structure would still show;
  * repeats that start at the *same offset inside a page*, because a keystream that restarts at
    every page makes those the only repeats that matter.

Usage: python3 lane_213_repeats.py [--draws 20]
"""
from __future__ import annotations

import collections
import json
import os
import random
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(os.path.dirname(HERE), "src"))

from lp.gematria import RUNES  # noqa: E402
import lane_205_corpus_segmentation as L205  # noqa: E402


def pages():
    out = []
    slots = L205.krisyotam_slots()
    for index, chunk in enumerate(slots):
        if index >= len(slots) - 2:
            break
        stream = "".join(ch for ch in chunk if ch in RUNES)
        if stream:
            out.append((index, stream))
    return out


def longest_repeat(stream, minimum=4, cap=400):
    """Longest substring that occurs at least twice, by binary search on length."""
    def has_repeat(length):
        if length > cap:
            return True
        seen = {}
        for i in range(len(stream) - length + 1):
            key = stream[i:i + length]
            if key in seen:
                return (seen[key], i)
            seen[key] = i
        return None

    best, where = 0, None
    lo, hi = minimum, min(cap, len(stream) // 2)
    while lo <= hi:
        mid = (lo + hi) // 2
        hit = has_repeat(mid)
        if hit:
            best, where = mid, hit
            lo = mid + 1
        else:
            hi = mid - 1
    return best, where


def count_grams(stream, length):
    grams = collections.Counter(stream[i:i + length] for i in range(len(stream) - length + 1))
    return sum(1 for g, c in grams.items() if c > 1), max(grams.values()) if grams else 0


def same_offset_repeats(pages_, length=8):
    """Repeats that begin at the same index within their page: what a per-page keystream allows."""
    bucket = collections.defaultdict(set)
    for _, stream in pages_:
        for offset in range(0, len(stream) - length + 1):
            bucket[offset].add(stream[offset:offset + length])
    return sum(1 for offset, grams in bucket.items() if len(grams) < sum(
        1 for _, stream in pages_ if len(stream) - length + 1 > offset))


def main(argv):
    draws = 20
    for i, arg in enumerate(argv):
        if arg == "--draws":
            draws = int(argv[i + 1])

    pages_ = pages()
    stream = "".join(chunk for _, chunk in pages_)
    print("%d pages, %d runes" % (len(pages_), len(stream)))

    best, where = longest_repeat(stream)
    print("\nlongest repeat anywhere: %d runes at positions %s" % (best, where))
    if where:
        print("  first occurrence: %s" % stream[where[0]:where[0] + best])
        print("  second occurrence: %s" % stream[where[1]:where[1] + best])

    doubles8, maxcount8 = count_grams(stream, 8)
    print("8-grams occurring more than once: %d (max multiplicity %d)" % (doubles8, maxcount8))

    order = list(range(len(stream)))
    rng = random.Random(3301)
    null_best, null_8 = [], []
    for _ in range(draws):
        rng.shuffle(order)
        shuffled = "".join(stream[i] for i in order)
        nb, _ = longest_repeat(shuffled)
        null_best.append(nb)
        null_8.append(count_grams(shuffled, 8)[0])
    print("\nnull (rune permutation, %d draws): longest repeat %s; 8-grams doubled %s"
          % (draws, sorted(set(null_best)), sorted(set(null_8))))
    print("observed longest %d -> %s" % (
        best, "above the null" if best > max(null_best) else "inside the null"))
    print("observed doubled 8-grams %d -> %s" % (
        doubles8, "above the null" if doubles8 > max(null_8) else "inside the null"))

    out = os.path.join(HERE, "lane_213_repeats.json")
    json.dump({"runes": len(stream), "longest": best, "where": where,
               "doubled8": doubles8, "null_best": null_best, "null_doubled8": null_8},
              open(out, "w", encoding="utf-8"), indent=1)
    print("wrote %s" % out)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
