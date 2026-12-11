#!/usr/bin/env python3
"""Lane 219 -- the doublet census, measured against the right null.

Why this is worth a lane.  For c_i = p_i + k_i (mod 29) with any plaintext and an iid
keystream, P(c_i = c_i+1) is exactly 1/29 no matter what the plaintext is: the two
keystream symbols must differ by p_i - p_i+1, a fixed non-zero value with probability
1/28 whenever the plaintext itself does not repeat.  So an additive stream cannot
produce a doublet deficit -- the expected count over 12 956 runes is ~447, and the
observed count is an order of magnitude smaller.  If the deficit survives a proper
null then the encipherment has memory at the bigram level, which is a hard constraint
on the mechanism and the first one this project has that is not a flatness statement.

Two things get measured, because they answer different questions:

  A. LP2's censuses: monogram repeats (the classic doublet), and the general bigram
     equality rate, against
       - the uniform null at the corpus length (what an iid stream predicts), and
       - a within-page permutation null (preserves every page's own frequencies, so it
         answers "is this page avoiding repeats given the symbols it actually uses?").
     A deficit that shows in the permutation null is a repeat filter; a deficit that
     shows only against the uniform null but not against the permutation is a
     frequency artefact.

  B. The same censuses on the *solved* pages, where plaintext and key are both known.
     This is the control the whole interpretation hangs on: if the solved pages also
     avoid repeats, the filter is part of the book's encipherment and applies to LP2
     too; if they do not, the deficit is a property of the unsolved block alone and is
     then a usable constraint rather than a mechanism.

No hypothesis is tested here and no key is guessed: this is a census.

Usage: python3 analysis/lane_219_doublets.py [--mc 20000] [--out analysis/lane_219.json]
"""
from __future__ import annotations

import argparse
import json
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(os.path.dirname(HERE), "src"))

from lp.gematria import RUNES, runes_to_indices  # noqa: E402
import lane_205_corpus_segmentation as L205  # noqa: E402

N = len(RUNES)
RUNE_SET = set(RUNES)

# Pages of the book that are NOT ciphertext: the last two krisyotam slots are the
# AN END line (which is ciphertext on its own, measured separately) and the PARABLE.
SOLVED_SIMPLE = ["Runes - 01.jpg", "05.jpg", "06.jpg"]
SOLVED_VIG = [("03.jpg", "DIVINITY"), ("14.jpg", "FIRFUMFERENFE")]


def lp2_pages():
    """(label, indices) for each enciphered page of LP2, in book order."""
    out = []
    slots = L205.krisyotam_slots()
    for index, chunk in enumerate(slots):
        if index >= len(slots) - 2:
            break
        stream = "".join(ch for ch in chunk if ch in RUNE_SET)
        if stream:
            out.append(("slot %02d" % index, runes_to_indices(stream)))
    return out


def census(idxs):
    """Adjacent-equality census for one index sequence."""
    a = np.asarray(idxs, dtype=np.int64)
    n = a.size
    eq = int(np.count_nonzero(a[1:] == a[:-1])) if n > 1 else 0
    pairs = max(n - 1, 0)
    # bigram equality is the generalisation: how often does the symbol at i+2 equal
    # the symbol at i?  (period-2 repetition, the other way memory would show)
    eq2 = int(np.count_nonzero(a[2:] == a[:-2])) if n > 2 else 0
    pairs2 = max(n - 2, 0)
    return {"n": n, "eq": eq, "pairs": pairs,
            "rate": eq / pairs if pairs else 0.0,
            "eq2": eq2, "pairs2": pairs2,
            "rate2": eq2 / pairs2 if pairs2 else 0.0}


def uniform_null(rng, n, mc):
    """Max-likelihood reference: iid uniform draws at the same length."""
    e, e2 = [], []
    for _ in range(mc):
        a = rng.integers(0, N, size=n)
        e.append(int(np.count_nonzero(a[1:] == a[:-1])))
        e2.append(int(np.count_nonzero(a[2:] == a[:-2])))
    return np.array(e), np.array(e2)


def perm_null(rng, seq, mc):
    """Within-sequence permutation: same frequencies, order destroyed."""
    a = np.asarray(seq, dtype=np.int64)
    e, e2 = [], []
    for _ in range(mc):
        b = rng.permutation(a)
        e.append(int(np.count_nonzero(b[1:] == b[:-1])))
        e2.append(int(np.count_nonzero(b[2:] == b[:-2])))
    return np.array(e), np.array(e2)


def z(obs, null):
    sd = float(null.std(ddof=1))
    return (obs - float(null.mean())) / sd if sd > 0 else float("nan")


def solved_pages():
    """(label, indices) for the solved pages, ciphertext only."""
    from lp import corpus
    out = []
    for label in SOLVED_SIMPLE + [lbl for lbl, _ in SOLVED_VIG]:
        p = corpus.page_by_label(label)
        if p and p["runes"]:
            out.append((label, runes_to_indices("".join(ch for ch in p["runes"]
                                                        if ch in RUNE_SET))))
    return out


def report_row(name, seq, rng, mc, perm=True):
    c = census(seq)
    ue, ue2 = uniform_null(rng, c["n"], mc)
    row = {"name": name, "n": c["n"],
           "eq": c["eq"], "rate": c["rate"], "pairs": c["pairs"],
           "uniform_mean": float(ue.mean()), "uniform_sd": float(ue.std(ddof=1)),
           "z_uniform": z(c["eq"], ue),
           "eq2": c["eq2"], "rate2": c["rate2"],
           "uniform_mean2": float(ue2.mean()), "z_uniform2": z(c["eq2"], ue2)}
    if perm and c["n"] > 2:
        pe, pe2 = perm_null(rng, seq, max(mc // 4, 500))
        row.update({"perm_mean": float(pe.mean()), "perm_sd": float(pe.std(ddof=1)),
                    "z_perm": z(c["eq"], pe),
                    "perm_mean2": float(pe2.mean()), "z_perm2": z(c["eq2"], pe2)})
    return row


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--mc", type=int, default=20000)
    ap.add_argument("--seed", type=int, default=1337)
    ap.add_argument("--out", default=os.path.join(HERE, "lane_219.json"))
    args = ap.parse_args()
    rng = np.random.default_rng(args.seed)

    lp2 = lp2_pages()
    whole = [i for _, s in lp2 for i in s]

    rows = []

    # ---- A. LP2 whole corpus -------------------------------------------------
    rows.append(report_row("LP2 whole (55 pages)", whole, rng, args.mc))

    # ---- B. solved pages -----------------------------------------------------
    solved = solved_pages()
    for label, seq in solved:
        rows.append(report_row("solved " + label, seq, rng, args.mc))

    solved_all = [i for _, s in solved for i in s]
    rows.append(report_row("solved pages pooled", solved_all, rng, args.mc))

    # ---- C. per LP2 page (the deficit could be one page, or all of them) -----
    per_page = [report_row(name, seq, rng, max(args.mc // 10, 2000), perm=False)
                for name, seq in lp2]

    # ---- print ---------------------------------------------------------------
    def line(r):
        s = ("%-26s n=%6d  eq=%4d rate=%.4f  1/29=%.4f  uniform=%7.1f+-%.1f z=%+7.2f"
             % (r["name"], r["n"], r["eq"], r["rate"], 1.0 / N,
                r["uniform_mean"], r["uniform_sd"], r["z_uniform"]))
        if "perm_mean" in r:
            s += "  perm=%7.1f+-%.1f z=%+7.2f" % (r["perm_mean"], r["perm_sd"],
                                                 r["z_perm"])
        return s

    print("== adjacent equal runes (doublets) ==")
    for r in rows:
        print(line(r))
    print()
    print("== period-2 repetition (rune equals the one two places back) ==")
    for r in rows:
        print("%-26s n=%6d  eq2=%4d rate=%.4f  uniform=%7.1f z=%+7.2f"
              % (r["name"], r["n"], r["eq2"], r["rate2"], r["uniform_mean2"],
                 r["z_uniform2"]))
    print()
    print("== LP2 per page (against uniform at the page's own length) ==")
    worst = sorted(per_page, key=lambda r: r["z_uniform"])
    for r in worst[:6]:
        print(line(r))
    print("  ...")
    n_below = sum(1 for r in per_page if r["z_uniform"] < -2)
    n_above = sum(1 for r in per_page if r["z_uniform"] > 2)
    print("  pages below -2 sigma: %d/%d   above +2: %d/%d"
          % (n_below, len(per_page), n_above, len(per_page)))
    print("  pooled over pages: eq=%d pairs=%d rate=%.4f"
          % (sum(r["eq"] for r in per_page), sum(r["pairs"] for r in per_page),
             sum(r["eq"] for r in per_page) / max(sum(r["pairs"] for r in per_page), 1)))

    out = {"seed": args.seed, "mc": args.mc, "rows": rows, "per_page": per_page}
    with open(args.out, "w", encoding="utf-8") as fh:
        json.dump(out, fh, indent=1)
    print("\nwrote", os.path.relpath(args.out, os.path.dirname(HERE)))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
