#!/usr/bin/env python3
"""Lane 222 -- the doublet rate as a mechanism discriminator, applied to the chain class.

Lane 219: LP2 has 86 adjacent-equal pairs where an iid additive stream gives 446.
Lane 220: no insertion (ABA 441 vs 446 expected, z = -0.25).
Lane 221: off-diagonal block 1.60 chi2/df and flat residuals; the strongest single
          transition is 29 against 15.3 expected, so "on collision add one" is out too.
The mechanism therefore re-draws, and every class predicts a different doublet rate:

  class                          P(c_i = c_i-1)                 prediction
  ---------------------------    ---------------------------    --------------
  additive, iid keystream        1/29                           446     REFUTED
  additive, keystream no repeat  1/28 ~ 1/29                    446     REFUTED
  output filter, increment       one transition cell carries    cell n+=360 REFUTED
                                 the collisions                 (max cell is 29)
  output filter, re-draw         0 by construction              0 with tolerance
  chain / differential            P(p_i = 0) = freq of rune 0    English 2.2 % -> 284
    (c_i = c_i-1 + p_i)          in the plaintext
  transposition / permutation    chance                         446     REFUTED
  second layer of a flat stream  chance                         446     REFUTED

Two classes survive the census: a re-draw filter (which the census cannot see through)
and the chain cipher (whose doublet rate is a language frequency).  They are easy to
separate, because the chain class is decidable in one step: if c_i = c_i-1 + p_i then
the first difference of the ciphertext *is* the plaintext, so its monogram must look
like a language (IoC x 29 near 1.7 for English, 1.0 for a flat stream).  That is a
five-second test and it either hands us the book or kills the class.

This lane runs the difference class properly -- both signs, first and second difference,
and with the rune-0 (ᚠ) frequency read off against English -- and prints the census
prediction table so the map records which mechanisms are still standing.

Usage: python3 analysis/lane_222_chain.py
"""
from __future__ import annotations

import json
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(os.path.dirname(HERE), "src"))

from lp.gematria import RUNES, indices_to_translit  # noqa: E402
from lp import score as _score  # noqa: E402
from lane_219_doublets import lp2_pages, solved_pages  # noqa: E402

N = len(RUNES)


def ioc_x_n(a):
    if a.size < 2:
        return 0.0
    counts = np.bincount(a, minlength=N).astype(float)
    return float((counts * counts).sum() / (a.size * a.size) * N)


def diff(a, sign=+1, order=1):
    b = np.asarray(a, dtype=np.int64)
    for _ in range(order):
        b = (sign * (b[1:] - b[:-1])) % N
    return b


def hist_report(name, a, scorer):
    counts = np.bincount(a, minlength=N)
    top = np.argsort(-counts)[:6]
    txt = indices_to_translit(list(a))
    return {"name": name, "n": int(a.size), "ioc_x_n": ioc_x_n(a),
            "freq_rune0": float(counts[0] / max(a.size, 1)),
            "top": [RUNES[i] + ":%d" % counts[i] for i in top],
            "score_norm": scorer.score_norm(txt) if a.size else float("nan"),
            "head": txt[:100]}


def main():
    scorer = _score.default()
    lp2 = lp2_pages()
    whole = np.array([i for _, s in lp2 for i in s], dtype=np.int64)
    sol = [i for _, s in solved_pages() for i in s]
    solved = np.array(sol, dtype=np.int64)

    print("== the census prediction table (adjacent-equal pairs per 12 901) ==")
    print("%-34s %-30s %10s" % ("mechanism", "prediction", "observed 86"))
    for mech, pred, verdict in (
            ("additive, iid keystream", "446 +- 21", "REFUTED 17.3 sigma"),
            ("additive, no-repeat keystream", "446 +- 21", "REFUTED"),
            ("output filter, increment", "one cell += 360", "REFUTED (max cell 29)"),
            ("output filter, re-draw", "0..small", "STANDING"),
            ("chain / differential", "P(p=0) * 12 901", "decided below"),
            ("transposition / permutation", "446 +- 21", "REFUTED"),
            ("two-layer of a flat stream", "446 +- 21", "REFUTED")):
        print("%-34s %-30s %10s" % (mech, pred, verdict))

    print("\n== the chain class: is the first difference a language? ==")
    print("%-26s %7s %9s %9s %9s  %s"
          % ("stream", "n", "IoC x 29", "freq rune0", "score", "head"))
    rows = []
    for name, a in (("LP2 as is", whole),
                    ("LP2 first difference +", diff(whole, +1)),
                    ("LP2 first difference -", diff(whole, -1)),
                    ("LP2 second difference", diff(whole, +1, 2)),
                    ("solved as is", solved),
                    ("solved first difference +", diff(solved, +1))):
        r = hist_report(name, a, scorer)
        rows.append(r)
        print("%-26s %7d %9.4f %9.4f %9.3f  %s"
              % (name, r["n"], r["ioc_x_n"], r["freq_rune0"], r["score_norm"],
                 r["head"][:40]))

    # What the chain model demands of the plaintext, stated as a number:
    obs = 86
    n_pairs = 12901
    print("\n== what the chain hypothesis demands ==")
    print("if c_i = c_i-1 + p_i, then the plaintext must satisfy freq(p = %s) = %.4f"
          % (RUNES[0], obs / n_pairs))
    print("English frequency of that rune (F) is about 0.022 -> %d doublets expected"
          % int(0.022 * n_pairs))
    print("so the chain model is refuted at %s sigma unless the plaintext is not English"
          % ("~%.0f" % ((0.022 * n_pairs - obs) / np.sqrt(0.022 * n_pairs))))

    out = {"rows": rows, "observed_doublets": obs, "pairs": n_pairs,
           "chain_required_freq_rune0": obs / n_pairs}
    path = os.path.join(HERE, "lane_222.json")
    with open(path, "w", encoding="utf-8") as fh:
        json.dump(out, fh, indent=1)
    print("\nwrote", os.path.relpath(path, os.path.dirname(HERE)))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
