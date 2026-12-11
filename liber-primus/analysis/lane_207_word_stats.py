#!/usr/bin/env python3
"""Lane 207 -- do the word-level instruments move once the tokenisation is repaired?

Lane 205 found that the transcriptions split words at line breaks without a marker, and that
7.96 % of tokens are single runes while the solved page has none. Three of our bars were measured
with the broken tokeniser: word validity (K-STAT-10, 1.1 % against a 0.9-1.3 % null), the first-rune
IoC ratio (K-STAT-06, 1.003) and the word-internal doublet ratio (K-STAT-05, 1.44, p < 0.005).
If any of them was an artefact of the split, this lane shows it; if none moves, the repair is
confirmed as a measurement fix that does not open a door, which is also worth knowing.

Three tokenisations of the same 12 508-rune stream:

  naive  -- split at every line break (what the old lanes did);
  rule A -- a line joins the previous line unless it ends with a separator (lane 205);
  A-     -- rule A with the single-rune tokens removed.

Nulls are the honest one: the same token lengths, the same separator positions, the runes
permuted across the whole stream. 200 draws, so every number below has a null beside it.
"""
from __future__ import annotations

import collections
import glob
import json
import os
import random
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(os.path.dirname(HERE), "src"))

import lane_193_word_validity as WV  # noqa: E402
import lane_205_corpus_segmentation as L205  # noqa: E402

N_RUNE = 29
RUNESET = L205.RUNESET


def naive_words(text):
    return [t for t in re.split("[^" + RUNESET + "]+", text) if t]


def measure(tokens, lex):
    """All three statistics on one tokenisation, plus the null they need."""
    words = [list(w) for w in tokens]
    wvr_all, hit, tot = WV.wvr([list(w) for w in words], lex)
    wvr_long, _, _ = WV.wvr([list(w) for w in words], lex, skip_short=True)

    first = collections.Counter(w[0] for w in words if w)
    interior = collections.Counter(x for w in words for x in w[1:-1])
    n_first, n_mid = sum(first.values()), sum(interior.values())
    ioc = lambda c, n: (sum(v * (v - 1) for v in c.values()) / (n * (n - 1))) if n > 1 else 0.0
    ratio = ioc(first, n_first) / ioc(interior, n_mid) if ioc(interior, n_mid) else float("nan")

    inside_d = inside_n = seam_d = seam_n = 0
    for w in words:
        inside_n += max(0, len(w) - 1)
        inside_d += sum(1 for a, b in zip(w, w[1:]) if a == b)
    for a, b in zip(words, words[1:]):
        seam_n += 1
        seam_d += 1 if a and b and a[-1] == b[0] else 0

    return {
        "tokens": len(words),
        "runes": sum(len(w) for w in words),
        "wvr": wvr_all,
        "wvr_long": wvr_long,
        "ioc_ratio": ratio,
        "doublet_inside": inside_d / inside_n if inside_n else 0.0,
        "doublet_seam": seam_d / seam_n if seam_n else 0.0,
    }


def nulls(tokens, lex, draws=200, seed=207):
    """Same token lengths and same order, runes permuted: the arrangement-only null."""
    lengths = [len(t) for t in tokens]
    stream = [ch for t in tokens for ch in t]
    rng = random.Random(seed)
    out = []
    for _ in range(draws):
        rng.shuffle(stream)
        pos, shuffled = 0, []
        for n in lengths:
            shuffled.append(stream[pos:pos + n])
            pos += n
        shuffled = ["".join(w) for w in shuffled]
        out.append(measure(shuffled, lex))
    return out


def report(label, got, null_rows):
    def band(key):
        values = sorted(row[key] for row in null_rows)
        return values[int(0.025 * len(values))], values[int(0.975 * len(values))], max(values)

    lo, hi, mx = band("wvr")
    print("\n%s: %d tokens, %d runes" % (label, got["tokens"], got["runes"]))
    print("  word validity      %6.3f   null 2.5-97.5%% %6.3f-%6.3f  max %6.3f -> %s"
          % (got["wvr"], lo, hi, mx, "ABOVE" if got["wvr"] > mx else "inside the null"))
    lo, hi, mx = band("wvr_long")
    print("  validity len>2     %6.3f   null band %6.3f-%6.3f  max %6.3f -> %s"
          % (got["wvr_long"], lo, hi, mx, "ABOVE" if got["wvr_long"] > mx else "inside the null"))
    lo, hi, mx = band("ioc_ratio")
    print("  first/interior IoC %6.3f   null band %6.3f-%6.3f -> %s"
          % (got["ioc_ratio"], lo, hi, "ABOVE" if got["ioc_ratio"] > hi else
             ("BELOW" if got["ioc_ratio"] < lo else "inside the null")))
    seam = sorted(row["doublet_seam"] for row in null_rows)
    inside = sorted(row["doublet_inside"] for row in null_rows)
    got_ratio = got["doublet_inside"] / got["doublet_seam"] if got["doublet_seam"] else float("nan")
    null_ratio = sorted(r["doublet_inside"] / r["doublet_seam"] for r in null_rows
                        if r["doublet_seam"])
    print("  doublets inside %.3f%% / seam %.3f%% = %.2f   null ratio band %.2f-%.2f (max %.2f) -> %s"
          % (100 * got["doublet_inside"], 100 * got["doublet_seam"], got_ratio,
             null_ratio[int(0.025 * len(null_ratio))], null_ratio[int(0.975 * len(null_ratio))],
             max(null_ratio), "ABOVE" if got_ratio > max(null_ratio) else "inside the null"))
    return got_ratio, max(null_ratio)


def main():
    lex = WV.build_lexicon()
    print("lexicon: %d rune words" % len(lex))
    text = L205.relikd_text()
    variants = {
        "naive (old)": naive_words(text),
        "rule A": L205.segment(text),
        "rule A minus single-rune tokens": [w for w in L205.segment(text) if len(w) > 1],
    }
    results = {}
    for label, tokens in variants.items():
        got = measure(tokens, lex)
        null_rows = nulls(tokens, lex)
        ratio, ratio_max = report(label, got, null_rows)
        got["doublet_ratio"] = ratio
        got["null_doublet_ratio_max"] = ratio_max
        got["null_wvr_max"] = max(r["wvr"] for r in null_rows)
        got["null_wvr_long_max"] = max(r["wvr_long"] for r in null_rows)
        results[label] = got

    # the positive control: the one page whose plaintext is known
    par = L205.segment(open(os.path.join(L205.LP, "data", "sources", "relikd_p57_parable.txt"),
                            encoding="utf-8").read())
    par_wvr, hit, tot = WV.wvr([list(w) for w in par], lex)
    print("\ncontrol, solved PARABLE page: %d tokens, word validity %.3f (%d/%d)" % (len(par), par_wvr, hit, tot))

    out = os.path.join(HERE, "lane_207_word_stats.json")
    json.dump({"variants": results, "parable_wvr": par_wvr}, open(out, "w", encoding="utf-8"), indent=1)
    print("wrote %s" % out)
    return 0


if __name__ == "__main__":
    sys.exit(main())
