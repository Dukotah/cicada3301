#!/usr/bin/env python3
"""Lane 209 -- what fraction of bare line breaks are true word boundaries?

Lane 208 killed the easy answer: the two transcriptions place separators almost identically
(union adds four boundaries over 2 941), so a consensus cannot recover the boundaries that the
margin hides. Both use the same convention -- at line end the separator is simply not written --
which makes every bare line end ambiguous.

The ambiguity is one number, and the ciphertext itself can measure it. Under a boundary-preserving
substitution the token lengths *are* the plaintext word lengths, so the mixing fraction alpha that
makes the token-length distribution look like English is the fraction of bare breaks that are real
word boundaries. Everything else in this lane is bookkeeping: same rune stream, same separators,
only alpha varies, with the null being twenty draws of the break subset per alpha.

The solved PARABLE page is the sanity check: there alpha must be far from 1, because three of its
five breaks fall inside a word.

Usage: python3 lane_209_break_mixture.py [--draws 20]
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

import lane_208_consensus_tokenisation as L208  # noqa: E402


def bare_breaks(text):
    """Positions (rune index) where a line ends without a separator, i.e. the ambiguous breaks."""
    stream_len, positions, closed = 0, [], True
    for ch in text:
        if ch in L208.RUNESET:
            stream_len += 1
            closed = False
        elif ch in L208.NEUTRAL:
            if ch in "\n\r" and stream_len and not closed:
                positions.append(stream_len)
            elif ch in "%":
                closed = True
        else:
            closed = True
    return positions


def length_distribution(lengths, max_len=12):
    counts = collections.Counter(min(n, max_len) for n in lengths)
    total = sum(counts.values())
    return [counts.get(n, 0) / total for n in range(1, max_len + 1)]


def tvd(p, q):
    return 0.5 * sum(abs(a - b) for a, b in zip(p, q))


def main(argv):
    draws = 20
    for i, arg in enumerate(argv):
        if arg == "--draws":
            draws = int(argv[i + 1])

    text = "".join(open(p, encoding="utf-8").read() for p in L208.relikd_pages())
    stream, fixed = L208.boundaries(text)
    breaks = bare_breaks(text)
    print("stream %d runes; separator boundaries %d; bare line ends %d"
          % (len(stream), len(fixed), len(breaks)))

    english = length_distribution(L208.english_runes())
    mean_english = sum(n * p for n, p in zip(range(1, 13), english))
    print("English encoded into runes: mean %.3f, one-rune %.2f%%"
          % (mean_english, 100 * english[0]))

    rows = {}
    print("\n%6s %7s %7s %9s %8s" % ("alpha", "tokens", "mean", "one-rune%", "TVD"))
    for alpha in [0.0, 0.1, 0.2, 0.3, 0.4, 0.5, 0.6, 0.7, 0.8, 0.9, 1.0]:
        got = []
        for seed in range(draws):
            rng = random.Random(90210 + seed)
            chosen = {b for b in breaks if rng.random() < alpha}
            tokens = L208.tokens_from(stream, fixed | chosen)
            lengths = [len(t) for t in tokens]
            got.append((len(tokens), sum(lengths) / len(lengths),
                        100 * sum(1 for n in lengths if n == 1) / len(lengths),
                        tvd(length_distribution(lengths), english)))
        avg = [sum(col) / len(col) for col in zip(*got)]
        rows[alpha] = dict(zip(("tokens", "mean", "single_rune", "tvd"), avg))
        print("%6.2f %7.0f %7.3f %8.2f%% %8.4f" % (alpha, avg[0], avg[1], avg[2], avg[3]))

    best = min(rows, key=lambda a: rows[a]["tvd"])
    print("\nbest alpha %.2f (TVD %.4f, mean %.3f, one-rune %.2f%%)"
          % (best, rows[best]["tvd"], rows[best]["mean"], rows[best]["single_rune"]))

    par_text = open(os.path.join(os.path.dirname(HERE), "data", "sources", "relikd_p57_parable.txt"),
                    encoding="utf-8").read()
    par_stream, par_fixed = L208.boundaries(par_text)
    par_breaks = bare_breaks(par_text)
    print("\ncontrol PARABLE: %d runes, %d separator boundaries, %d bare breaks"
          % (len(par_stream), len(par_fixed), len(par_breaks)))
    for alpha in (0.0, 0.5, 1.0):
        rng = random.Random(1)
        chosen = {b for b in par_breaks if rng.random() < alpha}
        toks = L208.tokens_from(par_stream, par_fixed | chosen)
        print("  alpha %.1f -> %d tokens, lengths %s" % (alpha, len(toks), [len(t) for t in toks]))

    out = os.path.join(HERE, "lane_209_break_mixture.json")
    json.dump({"rows": {str(k): v for k, v in rows.items()}, "best_alpha": best,
               "bare_breaks": len(breaks), "english_mean": mean_english},
              open(out, "w", encoding="utf-8"), indent=1)
    print("wrote %s" % out)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
