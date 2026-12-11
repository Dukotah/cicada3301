#!/usr/bin/env python3
"""Lane 161 -- the 12 026-rune paste: is it a second witness to LP2, or something else?

`t1ea3dEd` was recovered from the Wayback Machine in lane 158 and holds 12 026 runes, while the corpus used by every
sweep in this project is 12 956 runes over 55 segments.  A rune sequence of almost exactly the right length, held in a
community pastebin since the 2014 period, has three possible identities and they are cheap to separate:

  * a **second transcription** of LP2 by a different reader -- the first independent witness this project would have,
    and the disagreements would point at pages worth re-reading from the images;
  * a **plaintext** or decryption, which in runes would carry English letter statistics rather than 1/29;
  * a **different text** entirely (a poem, another puzzle's output, a generated test).

The discriminators are standard and were already used on the corpus, so the comparison is like for like: index of
coincidence (scaled by 29), adjacent-doublet rate against the corpus's own 0.66 %, rune histogram, and 24-rune k-mer
overlap with the corpus.

Usage: python3 lane_pb_t1ea3dEd.py [paste_id]
"""
from __future__ import annotations

import json
import os
import sys
from collections import Counter

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

import lane_continuous2 as lc   # noqa: E402
import lane_glyph_identity as L  # noqa: E402

N = 29
RUNES = L.RUNES
IDX = {ch: i for i, ch in enumerate(RUNES)}
PB = os.path.join(HERE, "..", "..", "corpus", "C-community", "forums", "pastebin")


def stats(seq, label):
    arr = np.asarray(seq, dtype=np.int64)
    cnt = np.bincount(arr, minlength=N).astype(float)
    p = cnt / cnt.sum()
    ioc = float((p ** 2).sum() * N)
    doublets = int((arr[1:] == arr[:-1]).sum())
    chi = float((((cnt - cnt.sum() / N) ** 2) / (cnt.sum() / N)).sum())
    print("  %-22s n=%5d  IoC x29 = %.4f  doublets %4d (%.4f%%)  chi2 %6.1f  distinct %d"
          % (label, len(arr), ioc, doublets, 100.0 * doublets / max(1, len(arr) - 1), chi, len(cnt[cnt > 0])))
    return dict(n=len(arr), ioc=ioc, doublets=doublets, chi=chi)


def kmers(seq, k=24):
    return {tuple(seq[i:i + k]) for i in range(0, len(seq) - k + 1)}


def main():
    pid = sys.argv[1] if len(sys.argv) > 1 else "t1ea3dEd"
    path = os.path.join(PB, pid + ".body")
    txt = open(path, "rb").read().decode("utf-8", "replace")
    seq = [IDX[ch] for ch in txt if ch in IDX]
    print("paste %s: %d runes in %d bytes" % (pid, len(seq), len(txt)))

    corpus = [r for pg in lc.pages_unsolved() for r in pg]
    print("\nstatistics (corpus is the reference the whole project scores against):")
    st_p = stats(seq, "paste %s" % pid)
    st_c = stats(corpus, "LP2 corpus")
    # a plaintext in runes would look like English: IoC x29 well above 1, doublets several percent
    print("\n  English-as-runes would sit near IoC x29 = 1.6..2.0 and 3-6 %% doublets;")
    print("  an additive key stream sits at 1.00 and 1/29 = 3.4 %% before the filter, 0.66 %% after it.")

    a, b = kmers(seq), kmers(corpus)
    inter = a & b
    print("\n24-rune k-mer overlap: paste %d distinct, corpus %d distinct, shared %d (%.2f %% of the paste)"
          % (len(a), len(b), len(inter), 100.0 * len(inter) / max(1, len(a))))

    # shifted comparison: if it is the same text with an offset, the overlap explodes at one shift
    best = (0, None)
    for shift in range(0, 60):
        head = seq[shift:shift + 2000]
        s = set(tuple(head[i:i + 24]) for i in range(0, max(1, len(head) - 24)))
        ov = len(s & b)
        if ov > best[0]:
            best = (ov, shift)
    print("best 24-mer overlap of the paste's first 2000 runes against the corpus at any shift 0..59: %d at shift %s"
          % best)

    # is the paste the same text as the corpus, page by page?  compare per-page histograms where lengths match
    print("\nper-segment comparison (paste cut at the corpus's segment lengths):")
    pos, rows = 0, []
    for i, seg in enumerate(lc.pages_unsolved()):
        if pos + len(seg) > len(seq):
            break
        piece = seq[pos:pos + len(seg)]
        same = sum(1 for x, y in zip(piece, seg) if x == y)
        rows.append((i + 1, len(seg), same))
        pos += len(seg)
    exact = [r for r in rows if r[2] == r[1]]
    same_all = len(seq) == len(corpus) and seq == corpus
    print("  elementwise identical to the corpus: %s" % same_all)
    print("  segments compared %d, positions agreeing exactly %d of %d (%.4f), fully identical segments %d"
          % (len(rows), sum(r[2] for r in rows), sum(r[1] for r in rows),
             sum(r[2] for r in rows) / max(1, sum(r[1] for r in rows)), len(exact)))

    out = {"id": pid, "paste": st_p, "corpus": st_c, "kmer_shared": len(inter), "kmer_paste": len(a),
           "best_shift": best, "segments": rows}
    json.dump(out, open(os.path.join(HERE, "pb_%s_stats.json" % pid), "w", encoding="utf-8"), indent=1)
    print("\nwrote pb_%s_stats.json" % pid)
    return 0


if __name__ == "__main__":
    sys.exit(main())
