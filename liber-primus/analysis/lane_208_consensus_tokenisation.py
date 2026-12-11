#!/usr/bin/env python3
"""Lane 208 -- a consensus tokenisation from two independent transcriptions.

The problem lane 205 left open: a line that ends without a separator may or may not end a word,
and the solved PARABLE page shows both cases (three of its five breaks fall inside a word:
`T|UNNELING`, `OWN C|IRCUMFERENCES`, `TH|E`; two fall on a boundary). Joining every bare break
therefore over-merges, which is why the result reads 4.52 runes per word against 3.72 for English
encoded into runes -- the token lengths are the one statistic that a boundary-preserving
substitution must carry over from the plaintext.

The two transcriptions disagree exactly where the information is: they agree on the rune stream
(13 136 runes, byte-identical) and place separators independently. So a boundary position is
supported by

  relikd     -- whatever relikd marks,
  krisyotam  -- whatever krisyotam marks,
  union      -- a separator in either transcription counts as a boundary,
  intersection -- only a separator in both counts.

The known plaintext decides which is right: on the PARABLE the union must return the twenty tokens
of `PARABLE. LIKE THE INSTAR TUNNELING TO THE SURFACE. WE MUST SHED OUR OWN CIRCUMFERENCES. FIND
THE DIVINITY WITHIN AND EMERGE.` and the intersection must lose `TH|E` and `T|UNNELING`.

Usage: python3 lane_208_consensus_tokenisation.py
"""
from __future__ import annotations

import collections
import glob
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(os.path.dirname(HERE), "src"))
sys.path.insert(0, os.path.join(HERE, "campaign18_skip"))

from lp.gematria import RUNES  # noqa: E402
import skipdecode  # noqa: E402  (English -> runes, for the register control)

RUNESET = "".join(RUNES)
SEPARATORS = "\u2022\u205c\u2058\u205a.;,"


def relikd_pages():
    paths = glob.glob(os.path.join(os.path.dirname(HERE), "data", "sources", "relikd_p*.txt"))

    def first_page(path):
        return int(re.search(r"relikd_p(\d+)", os.path.basename(path)).group(1))

    return [p for p in sorted(paths, key=first_page)]


NEUTRAL = "\n\t\r/%"          # line, tab, page structure: does NOT end a word


def boundaries(text):
    """Rune-index positions at which a token starts, plus the rune stream itself.

    A line break is neutral: the transcriptions wrap at the margin and never mark the split, so a
    break inside a word and a break at a word boundary look identical. Only an actual separator
    (`-`, `.`, the relikd punctuation) opens a new token. That is the whole point of the lane:
    the two transcriptions disagree about which *separators* exist, and the union of their
    separators is a better estimate of the true word boundaries than either alone.
    """
    stream, starts, closed = [], [], True
    for ch in text:
        if ch in RUNESET:
            if closed:
                starts.append(len(stream))
                closed = False
            stream.append(ch)
        elif ch not in NEUTRAL:
            closed = True
    return "".join(stream), set(starts)


def tokens_from(stream, starts):
    ordered = sorted(starts | {0})
    out = []
    for i, start in enumerate(ordered):
        end = ordered[i + 1] if i + 1 < len(ordered) else len(stream)
        if end > start:
            out.append(stream[start:end])
    return out


def distribution(lengths, max_len=12):
    counts = collections.Counter(min(n, max_len) for n in lengths)
    total = sum(counts.values())
    return [counts.get(n, 0) / total for n in range(1, max_len + 1)]


def tvd(p, q):
    return 0.5 * sum(abs(a - b) for a, b in zip(p, q))


def english_runes(limit=4000):
    text = open(os.path.join(os.path.dirname(HERE), "data", "kjv.txt"), encoding="utf-8",
                errors="ignore").read()
    words = re.findall(r"[A-Za-z]+", text)[:limit]
    return [n for n in (len(skipdecode.eng_to_idx(w)) for w in words) if n > 0]


def main():
    rel_text = "".join(open(p, encoding="utf-8").read() for p in relikd_pages())
    slots = open(os.path.join(os.path.dirname(HERE), "data", "krisyotam_runes.txt"),
                 encoding="utf-8").read().split("%")
    kir_text = "\n".join(slot.replace("/", "\n") for slot in slots)

    rel_stream, rel_starts = boundaries(rel_text)
    kir_stream, kir_starts = boundaries(kir_text)
    print("rune streams: relikd %d, krisyotam %d, identical %s"
          % (len(rel_stream), len(kir_stream), rel_stream == kir_stream))
    if rel_stream != kir_stream:
        return 1

    # the solved page, as a control on the three rules
    par_rel = boundaries(open(os.path.join(os.path.dirname(HERE), "data", "sources",
                                           "relikd_p57_parable.txt"), encoding="utf-8").read())
    par_kir_text = slots[-1].replace("/", "\n")
    par_kir = boundaries(par_kir_text)
    print("\ncontrol PARABLE: relikd stream %d runes, krisyotam %d, identical %s"
          % (len(par_rel[0]), len(par_kir[0]), par_rel[0] == par_kir[0]))
    for name, rule in (("relikd", par_rel[1]), ("krisyotam", par_kir[1]),
                       ("union", par_rel[1] | par_kir[1]), ("intersection", par_rel[1] & par_kir[1])):
        toks = tokens_from(par_rel[0], rule)
        print("  %-13s %2d tokens, lengths %s" % (name, len(toks), [len(t) for t in toks]))

    ref = distribution(english_runes())
    print("\nEnglish encoded into runes: mean %.3f" % (sum(n * p for n, p in zip(range(1, 13), ref))))
    rows = {}
    for name, rule in (("relikd", rel_starts), ("krisyotam", kir_starts),
                       ("union", rel_starts | kir_starts),
                       ("intersection", rel_starts & kir_starts)):
        toks = tokens_from(rel_stream, rule)
        lengths = [len(t) for t in toks]
        dist = distribution(lengths)
        mean = sum(lengths) / len(lengths)
        single = 100 * sum(1 for n in lengths if n == 1) / len(lengths)
        print("  %-13s tokens %5d  mean %.3f  single-rune %5.2f%%  TVD %0.4f"
              % (name, len(toks), mean, single, tvd(dist, ref)))
        rows[name] = {"tokens": len(toks), "mean": mean, "single_rune": single,
                      "tvd": tvd(dist, ref), "dist": dist}
    print("  English      tokens  4000  mean %.3f  single-rune %5.2f%%"
          % (sum(n * p for n, p in zip(range(1, 13), ref)),
             100 * ref[0]))

    best = min(rows, key=lambda k: rows[k]["tvd"])
    print("\nbest register fit: %s (TVD %.4f, mean %.3f)" % (best, rows[best]["tvd"], rows[best]["mean"]))
    out = os.path.join(HERE, "lane_208_consensus.json")
    json.dump({"rows": rows, "best": best}, open(out, "w", encoding="utf-8"), indent=1)
    print("wrote %s" % out)
    return 0


if __name__ == "__main__":
    sys.exit(main())
