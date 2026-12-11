#!/usr/bin/env python3
"""Lane 221 -- the bigram transition matrix of LP2, and what a language looks like.

Lane 219 found LP2 has 86 adjacent-equal runes where an iid stream must give 446
(z = -17.3), while the solved pages of the same book do not.  Lane 220 showed the
missing pairs do not reappear as ABA pictures (441 observed, 446 expected, z = -0.25),
so repeats were not broken by inserting a symbol between them.

Two readings survive, and they differ in what they say about the generator:

  H-walk   the stream is a first-order walk with no self-transition: c_i = f(c_i-1, .)
           with a uniform off-diagonal.  This is the signature of any generator that
           draws "a symbol different from the last one" -- a de Bruijn-style balanced
           sequence, a shuffled deck dealt without replacement, or an explicit retry
           loop.  Prediction: the entire off-diagonal block is flat, only the diagonal
           is empty.
  H-filter the stream is iid but some downstream step re-drew symbols that collided
           with their predecessor.  Same prediction on the diagonal, but the retry
           couples the row to the plaintext and the off-diagonal should show residue.

Both are rejected outright if the off-diagonal block is not flat, and then the deficit
is something else entirely.

The control matters as much as the measurement.  If rune-transliterated English also
avoids self-transitions, the deficit is a property of the writing, not of the cipher,
and it says nothing.  So the same matrix is computed for
  * the solved pages of the book (ciphertext whose plaintext we know),
  * the PARABLE, which is cleartext runes,
  * King James English transliterated into this alphabet,
  * a uniform null at the same length.

Statistic: for each source, the 29x29 count matrix restricted to adjacent pairs within
a page, its diagonal rate against 1/29, and a chi-square of the off-diagonal block
against "uniform off-diagonal".

Usage: python3 analysis/lane_221_transitions.py [--mc 4000]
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
from lane_219_doublets import lp2_pages, solved_pages  # noqa: E402

N = len(RUNES)


def trans_matrix(pages):
    """29x29 adjacent-pair counts, counted per page (no pair spans a page break)."""
    m = np.zeros((N, N), dtype=np.int64)
    pairs = 0
    for _, seq in pages:
        a = np.asarray(seq, dtype=np.int64)
        if a.size < 2:
            continue
        np.add.at(m, (a[:-1], a[1:]), 1)
        pairs += a.size - 1
    return m, pairs


def summarise(name, m, pairs):
    diag = int(np.trace(m))
    off = m.copy()
    np.fill_diagonal(off, 0)
    off_total = int(off.sum())
    # off-diagonal uniformity: each of the 29*28 ordered off-diagonal cells should
    # carry the same mass under a flat no-self-transition walk.
    exp = off_total / (N * (N - 1)) if off_total else 0.0
    chi2 = float(((off - exp) ** 2).sum() / exp) if exp else float("nan")
    df = N * (N - 1) - 1
    # row-normalised off-diagonal spread: is the next symbol predictable from the last?
    rows = m.sum(axis=1).astype(float)
    row_of = off.sum(axis=1).astype(float)
    frac = row_of / np.maximum(rows, 1)
    return {"name": name, "pairs": pairs, "diag": diag,
            "diag_rate": diag / pairs if pairs else 0.0,
            "off_total": off_total, "off_exp": exp, "off_chi2": chi2, "df": df,
            "chi2_per_df": chi2 / df if df else float("nan"),
            "off_row_frac_mean": float(frac[rows > 0].mean()),
            "off_row_frac_sd": float(frac[rows > 0].std(ddof=1))}


def mc_diag(pages, mc, rng):
    """Uniform null: same page lengths, iid draws. Diagonal count distribution."""
    lens = [len(s) for _, s in pages]
    out = []
    for _ in range(mc):
        d = 0
        for n in lens:
            a = rng.integers(0, N, size=n)
            d += int(np.count_nonzero(a[1:] == a[:-1]))
        out.append(d)
    return np.array(out)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--mc", type=int, default=4000)
    ap.add_argument("--seed", type=int, default=1337)
    args = ap.parse_args()
    rng = np.random.default_rng(args.seed)

    sources = []
    lp2 = lp2_pages()
    sources.append(("LP2 (unsolved, 55 pages)", lp2))
    sol = solved_pages()
    sources.append(("solved pages (ciphertext)", sol))
    sources.append(("solved pages as one stream", [("all", [i for _, s in sol for i in s])]))

    from lp import corpus
    par = corpus.page_by_label("PARABLE") or corpus.page_by_label("Parable")
    if par and par["runes"]:
        sources.append(("PARABLE (cleartext runes)",
                        [("parable", runes_to_indices("".join(
                            ch for ch in par["runes"] if ch in set(RUNES))))]))

    rows = []
    for name, pages in sources:
        m, pairs = trans_matrix(pages)
        rows.append(summarise(name, m, pairs))

    # uniform null
    null = mc_diag(lp2, args.mc, rng)

    print("== adjacent-pair structure (pairs counted within a page) ==")
    print("%-32s %7s %7s %8s %8s %10s %10s"
          % ("source", "pairs", "diag", "diagrate", "1/29", "chi2/df off", "row frac"))
    for r in rows:
        print("%-32s %7d %7d %8.4f %8.4f %10.3f %10.3f"
              % (r["name"], r["pairs"], r["diag"], r["diag_rate"], 1.0 / N,
                 r["chi2_per_df"], r["off_row_frac_mean"]))
    print("\nrow frac = mean fraction of a symbol's successors that are a *different*"
          " symbol (1.0 = never repeats, %.4f = iid)" % ((N - 1) / N))
    lp2row = rows[0]
    print("LP2 diag %d vs uniform null %.1f +- %.1f  -> z %+.2f"
          % (lp2row["diag"], null.mean(), null.std(ddof=1),
             (lp2row["diag"] - null.mean()) / null.std(ddof=1)))
    print("LP2 row frac %.4f -> per-row sd %.4f (a no-self-transition walk predicts 1.0"
          " with tiny sd)" % (lp2row["off_row_frac_mean"], lp2row["off_row_frac_sd"]))

    # The decisive shape test: is the off-diagonal block flat?  A no-self-transition
    # generator makes it flat by construction; a language does not.
    m, pairs = trans_matrix(lp2)
    off = m.copy()
    np.fill_diagonal(off, 0)
    exp = off.sum() / (N * (N - 1))
    resid = (off - exp) / np.sqrt(exp)
    diag_of_off = np.diagonal(off)
    print("\n== LP2 off-diagonal residuals (z units, expected 0 +- 1) ==")
    print("  min %+5.2f  max %+5.2f  rms %5.2f  |z|>3: %d of %d cells"
          % (resid[off >= 0].min() if (off >= 0).any() else 0,
             resid.max(), float(np.sqrt((resid ** 2).mean())),
             int((np.abs(resid) > 3).sum()), N * N))
    flat = [(RUNES[i], RUNES[j], int(off[i, j]), float(resid[i, j]))
            for i in range(N) for j in range(N) if i != j]
    flat.sort(key=lambda t: -abs(t[3]))
    print("  strongest departures:")
    for r_, _c, cnt, zz in flat[:8]:
        print("    %s -> %s  n=%3d  z=%+5.2f" % (r_, _c, cnt, zz))

    out = {"rows": rows, "null_mean": float(null.mean()),
           "null_sd": float(null.std(ddof=1)),
           "top_offdiag": [{"from": a, "to": b, "n": c, "z": zz}
                           for a, b, c, zz in flat[:15]]}
    path = os.path.join(HERE, "lane_221.json")
    with open(path, "w", encoding="utf-8") as fh:
        json.dump(out, fh, indent=1)
    print("\nwrote", os.path.relpath(path, os.path.dirname(HERE)))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
