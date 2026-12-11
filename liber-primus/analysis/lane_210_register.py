#!/usr/bin/env python3
"""Lane 210 -- which English register are the tokens measured against?

Every word-length statement in this project compares LP2 against the KJV, because that is the text
sitting in `data/kjv.txt`. But the one page of the book whose plaintext is known reads at 4.75 runes
per word against the KJV's 3.72, so the bar itself may be wrong. The book carries its own solved
pages (`data/keys/solved_plaintext.txt`), which is the register to compare against.

Rune lengths, not letter lengths: `ᚦ` is one rune for TH and `ᛝ` one for NG, so English has to be
transliterated before it is counted. LP2 is measured in two tokenisations, because the ambiguous
line breaks are still unsettled (lane 209): all breaks joined, and all breaks split.

Usage: python3 lane_210_register.py
"""
from __future__ import annotations

import collections
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(os.path.dirname(HERE), "src"))

import lane_208_consensus_tokenisation as L208  # noqa: E402
import lane_209_break_mixture as L209  # noqa: E402
import skipdecode  # noqa: E402

NON_PROSE = re.compile(r"[^A-Za-z' ]")


HEX = re.compile(r"^[0-9a-fA-F]{20,}$")


def prose_of(path, limit_words=None, join_lines=False):
    """Spoken English out of a text file.

    `join_lines` is only for sources whose lines break mid-word -- the book's own cleartext
    (`THE MAS` / `TER EXPLAINED`) does, an ordinary prose file does not, and applying the join
    everywhere inflates every reference by merging one line's last word with the next line's
    first, which is exactly the mistake this lane exists to avoid.
    """
    kept = []
    for line in open(path, encoding="utf-8", errors="ignore"):
        line = line.strip()
        if len(line) < 3 or HEX.match(line):
            continue
        if line.startswith(("-----", "Hash:", "<", "http", "Key:")):
            continue
        words = re.findall(r"[A-Za-z]{2,}", line)
        continues = join_lines and kept and kept[-1][-1:].isalpha() and line[:1].isalpha()
        if len(words) < 3 and not continues:
            continue
        letters = sum(1 for ch in line if ch.isalpha())
        if letters < 0.6 * len(line):
            continue
        kept.append(line)

    text = ""
    for line in kept:
        if join_lines and text and text[-1:].isalpha() and line[:1].isalpha():
            text += line
        else:
            text += " " + line
    words = re.findall(r"[A-Za-z]+", text)
    return words[:limit_words] if limit_words else words


def rune_lengths(words):
    out = []
    for word in words:
        n = len(skipdecode.eng_to_idx(word))
        if n:
            out.append(n)
    return out


def distribution(lengths, max_len=12):
    counts = collections.Counter(min(n, max_len) for n in lengths)
    total = sum(counts.values())
    return [counts.get(n, 0) / total for n in range(1, max_len + 1)]


def tvd(p, q):
    return 0.5 * sum(abs(a - b) for a, b in zip(p, q))


def describe(label, lengths):
    dist = distribution(lengths)
    mean = sum(lengths) / len(lengths)
    single = 100 * dist[0]
    print("%-26s tokens %6d  mean %.3f  one-rune %5.2f%%" % (label, len(lengths), mean, single))
    return dist, mean, single


def main():
    text = "".join(open(p, encoding="utf-8").read() for p in L208.relikd_pages())
    stream, fixed = L208.boundaries(text)
    joined = L208.tokens_from(stream, fixed)
    # the other extreme: every bare line end treated as a word boundary (lane 209, alpha = 1)
    bare = L209.bare_breaks(text)
    split = L208.tokens_from(stream, fixed | set(bare))
    joined_lengths = [len(t) for t in joined]
    split_lengths = [len(t) for t in split]

    corpora = collections.OrderedDict()
    corpora["LP2 all breaks joined"] = joined_lengths
    corpora["LP2 all breaks split"] = split_lengths
    corpora["book solved pages"] = rune_lengths(prose_of(os.path.join(
        os.path.dirname(HERE), "data", "keys", "solved_plaintext.txt"), join_lines=True))
    par_stream, par_starts = L208.boundaries(open(
        os.path.join(os.path.dirname(HERE), "data", "sources", "relikd_p57_parable.txt"),
        encoding="utf-8").read())
    corpora["parable (known plaintext)"] = [len(t) for t in L208.tokens_from(par_stream, par_starts)]
    corpora["KJV"] = rune_lengths(prose_of(os.path.join(os.path.dirname(HERE), "data", "kjv.txt")))
    corpora["Emerson, Self-Reliance"] = rune_lengths(prose_of(os.path.join(
        os.path.dirname(HERE), "data", "keys", "self_reliance.txt")))
    corpora["Mabinogion"] = rune_lengths(prose_of(os.path.join(
        os.path.dirname(HERE), "data", "keys", "mabinogion.txt")))

    dists = {}
    for label, lengths in corpora.items():
        dists[label] = describe(label, lengths)

    print("\nTVD of each reference against the two LP2 tokenisations")
    print("%-26s %10s %10s" % ("reference", "vs joined", "vs split"))
    rows = {}
    for label in list(corpora)[2:]:
        dist = dists[label][0]
        a = tvd(dists["LP2 all breaks joined"][0], dist)
        b = tvd(dists["LP2 all breaks split"][0], dist)
        rows[label] = {"vs_joined": a, "vs_split": b}
        print("%-26s %10.4f %10.4f" % (label, a, b))

    best = min(rows, key=lambda k: rows[k]["vs_joined"])
    print("\nclosest register to LP2 (joined): %s at TVD %.4f" % (best, rows[best]["vs_joined"]))
    out = os.path.join(HERE, "lane_210_register.json")
    json.dump({"means": {k: v[1] for k, v in dists.items()},
               "single_rune": {k: v[2] for k, v in dists.items()},
               "dist": {k: v[0] for k, v in dists.items()},
               "tvd": rows, "closest": best}, open(out, "w", encoding="utf-8"), indent=1)
    print("wrote %s" % out)
    return 0


if __name__ == "__main__":
    sys.exit(main())
