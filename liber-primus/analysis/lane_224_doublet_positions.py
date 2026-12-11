#!/usr/bin/env python3
"""Lane 224 -- where exactly are the 86 doublets?  A period test on their positions.

Lanes 219-223 leave a re-draw as the only surviving mechanism, but a *strict* re-draw is
contradicted by the 86 doublets themselves: a strict rule can never emit a repeat.  The
measured leakage is 86/446.3 = 0.193, i.e. about one collision in five survives, and that
number has a suspiciously clean reading:

    if every fifth position is drawn without the no-repeat rule and the rest avoid the
    predecessor, the collision rate is (1/5)(1/29) = 0.00690

against the observed 0.00667.  That is not a mechanism, it is a *schedule*, and a schedule
is testable in one pass: under it every doublet sits at i = r (mod 5) for one r.

So this lane asks a purely positional question -- the symbol values do not matter, only
where the repeats are -- and tests it against the natural families of schedule:

  * residues mod m for m = 2..12 (a periodic "free" position; m = 5 is the prediction);
  * the first rune of a word, and the last;
  * the first rune of a line, and distance from the start of a word;
  * a resampled null for every one of them, because 86 points can look structured by luck.

A concentration at one residue class would be a Kasiski-strength fact about the block, and
it would also say that the "no-repeat" property is a by-product of a *periodic* process
rather than a filter -- a completely different search target.

Usage: python3 analysis/lane_224_doublet_positions.py [--mc 20000]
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

import lane_205_corpus_segmentation as L205  # noqa: E402
from lp.gematria import RUNES, runes_to_indices  # noqa: E402

N = len(RUNES)
RUNE_SET = set(RUNES)


def corpus():
    """(page index, flat indices with in-page positions, word-start flags)."""
    pages = []
    slots = L205.krisyotam_slots()
    for index, chunk in enumerate(slots):
        if index >= len(slots) - 2:
            break
        words = [runes_to_indices(w) for w in L205.segment(chunk)]
        words = [w for w in words if w]
        if not words:
            continue
        flat, wstart = [], []
        for w in words:
            for j, v in enumerate(w):
                flat.append(v)
                wstart.append(j == 0)
        pages.append({"slot": index, "idx": np.array(flat, dtype=np.int64),
                      "wstart": np.array(wstart, dtype=bool)})
    return pages


def doublet_positions(pages):
    """Global (page, position) of every adjacent-equal pair, position = index of the second."""
    out = []
    for pi, p in enumerate(pages):
        a = p["idx"]
        for i in np.nonzero(a[1:] == a[:-1])[0] + 1:
            out.append((pi, int(i)))
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--mc", type=int, default=20000)
    ap.add_argument("--seed", type=int, default=1337)
    args = ap.parse_args()
    rng = np.random.default_rng(args.seed)

    pages = corpus()
    hits = doublet_positions(pages)
    total = sum(len(p["idx"]) - 1 for p in pages)
    print("doublets %d over %d in-page pairs (rate %.5f; 1/29 = %.5f; 1/(5*29) = %.5f)"
          % (len(hits), total, len(hits) / total, 1 / 29, 1 / (5 * 29)))

    # ---------------------------------------------------------------- residues
    print("\n== residue class of the doublet position, mod m ==")
    print("%3s %-34s %8s %8s %6s"
          % ("m", "counts per residue", "chi2", "p(MC)", "max"))
    rows = []
    for m in range(2, 13):
        obs = np.zeros(m, dtype=int)
        for _, i in hits:
            obs[i % m] += 1
        # null: every position equally likely to be a doublet, resampled from the
        # actual position pool so the uneven page lengths are respected
        null_chi = []
        pos_by_page = [np.arange(1, len(p["idx"])) for p in pages]
        for _ in range(args.mc // 4):
            sim = np.zeros(m, dtype=int)
            for pi, pos in enumerate(pos_by_page):
                k = int((pages[pi]["idx"][1:] == pages[pi]["idx"][:-1]).sum())
                if k and pos.size:
                    pick = rng.choice(pos, size=k, replace=False)
                    np.add.at(sim, pick % m, 1)
            exp = sim.sum() / m
            null_chi.append(((sim - exp) ** 2).sum() / exp)
        exp = obs.sum() / m
        chi = ((obs - exp) ** 2).sum() / exp
        p = float((np.array(null_chi) >= chi).mean())
        rows.append({"m": m, "counts": obs.tolist(), "chi2": float(chi), "p": p})
        print("%3d %-34s %8.2f %8.3f %6d"
              % (m, " ".join("%2d" % v for v in obs), chi, p, obs.max()))

    # ------------------------------------------------------- word/line position
    print("\n== structural position of the doublet ==")
    n_wstart = sum(1 for pi, i in hits if pages[pi]["wstart"][i])
    wstarts = sum(1 for p in pages for j, v in enumerate(p["wstart"])
                  if v and j > 0)
    print("  a doublet that is the first rune of its word: %d of %d  (a word starts at "
          "%d of %d positions, so %.2f expected)"
          % (n_wstart, len(hits), wstarts, sum(len(p["idx"]) for p in pages),
             len(hits) * wstarts / max(sum(len(p["idx"]) for p in pages), 1)))

    # distance from the start of the word
    dist = collections.Counter()
    dist_all = collections.Counter()
    for p in pages:
        run = 0
        for j in range(len(p["idx"])):
            if p["wstart"][j]:
                run = 0
            else:
                run += 1
            if j:
                dist_all[min(run, 8)] += 1
    for pi, i in hits:
        run = 0
        p = pages[pi]
        for j in range(i + 1):
            if p["wstart"][j]:
                run = 0
            else:
                run += 1
        dist[min(run, 8)] += 1
    print("  distance from the start of the word (0 = the doublet starts a word):")
    for k in range(9):
        e = len(hits) * dist_all[k] / max(sum(dist_all.values()), 1)
        print("    %d: observed %3d  expected %5.1f" % (k, dist[k], e))

    # ------------------------------------------------- one clean number: m = 5
    obs5 = np.zeros(5, dtype=int)
    for _, i in hits:
        obs5[i % 5] += 1
    exp5 = obs5.sum() / 5
    print("\n== the schedule prediction (m = 5) ==")
    print("  observed %s  expected %.1f per class"
          % (" ".join("%d" % v for v in obs5), exp5))
    print("  a one-class concentration would need %d in one class and 0 in four"
          % len(hits))

    out = {"doublets": len(hits), "pairs": total, "residues": rows,
           "m5": obs5.tolist(), "word_start_doublets": n_wstart}
    path = os.path.join(HERE, "lane_224.json")
    with open(path, "w", encoding="utf-8") as fh:
        json.dump(out, fh, indent=1)
    print("\nwrote", os.path.relpath(path, os.path.dirname(HERE)))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
