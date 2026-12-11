#!/usr/bin/env python3
"""Lane 215 -- does the keystream restart on every page?

AN END is decrypted from a stream that starts at index 0, i.e. the key is fresh for that page. If
that were true of the unsolved pages too, and the stream were one of the arithmetic sequences that
passed lane 214's flatness filter, then every page would be enciphered under the *same* key. That
is checkable without knowing the key at all:

    c_A[i] - c_B[i] = p_A[i] - p_B[i],

and a difference of two English plaintexts is not uniform. Its IoC x 29 for any English register
runs far above 1, while under a per-page fresh uniform key the difference of two ciphertexts is
uniform and the statistic sits at 1.000 +- 0.0006.

So this lane decides between "one stream reused on every page" (testable now) and "a stream that
continues across the book" (which the same argument leaves alone, because then no two pages share
an offset in key space).

Usage: python3 lane_215_shared_key.py
"""
from __future__ import annotations

import collections
import json
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(os.path.dirname(HERE), "src"))

from lp import gematria as gp  # noqa: E402
import lane_205_corpus_segmentation as L205  # noqa: E402

N = gp.N


def pages():
    out = []
    slots = L205.krisyotam_slots()
    for index, chunk in enumerate(slots):
        if index >= len(slots) - 2:
            break
        idx = [gp.RUNE_TO_IDX[ch] for ch in chunk if ch in gp.RUNE_TO_IDX]
        if len(idx) >= 60:
            out.append((index, idx))
    return out


def ioc_x_n(values):
    counts = collections.Counter(values)
    n = len(values)
    return sum(c * c for c in counts.values()) / (n * n) * N


def main():
    pages_ = pages()
    print("%d pages with at least 60 runes" % len(pages_))

    observed = []
    for a in range(len(pages_)):
        for b in range(a + 1, len(pages_)):
            la, lb = pages_[a][1], pages_[b][1]
            m = min(len(la), len(lb))
            if m < 60:
                continue
            differences = [(la[i] - lb[i]) % N for i in range(m)]
            observed.append((pages_[a][0], pages_[b][0], m, ioc_x_n(differences)))

    if not observed:
        print("no page pair long enough")
        return 1

    values = np.array([o[3] for o in observed])
    lengths = np.array([o[2] for o in observed], dtype=float)
    print("page pairs: %d, difference-statistic mean %.5f, min %.5f, max %.5f"
          % (len(observed), values.mean(), values.min(), values.max()))

    rng = np.random.default_rng(3301)
    null_means, null_max = [], []
    for _ in range(200):
        draws = []
        for m in lengths.astype(int):
            flat = rng.integers(0, N, size=int(m))
            draws.append(ioc_x_n(flat))
        draws = np.array(draws)
        null_means.append(draws.mean())
        null_max.append(draws.max())
    print("uniform null: mean-of-means %.5f +- %.5f, max-of-max %.5f +- %.5f"
          % (np.mean(null_means), np.std(null_means), np.mean(null_max), np.std(null_max)))

    # prediction if every page shared one keystream: the difference is a difference of English, and
    # its IoC x 29 is well above 1. Compute it from real English to have the number, not a claim.
    sys.path.insert(0, HERE)
    import lane_210_register as L210
    import skipdecode

    kjv = L210.prose_of(os.path.join(os.path.dirname(HERE), "data", "kjv.txt"))[:20000]
    stream = [i for w in kjv for i in skipdecode.eng_to_idx(w)]
    # The prediction has to be made at the *same* lengths as the observation: this estimator is
    # biased upward at short lengths, so a prediction computed on one 10 000-rune difference would
    # be compared against a 235-rune observation and would flatter the shared-key story.
    preds = []
    for m in lengths.astype(int):
        start = int(rng.integers(0, len(stream) - 2 * m))
        left = stream[start:start + m]
        right = stream[start + m:start + 2 * m]
        preds.append(ioc_x_n([(x - y) % N for x, y in zip(left, right)]))
    pred = float(np.mean(preds))
    print("prediction if the key restarts on every page: a difference of two English texts reads"
          " IoC x 29 = %.4f at these lengths (+- %.4f)" % (pred, float(np.std(preds))))
    print("verdict: observed %.5f is %s the shared-key prediction and %s the uniform null"
          % (values.mean(),
             "FAR from" if abs(values.mean() - pred) > 10 * np.std(null_means) else "close to",
             "consistent with" if abs(values.mean() - np.mean(null_means)) < 5 * np.std(null_means)
             else "inconsistent with"))

    out = os.path.join(HERE, "lane_215_shared_key.json")
    json.dump({"pairs": len(observed), "mean": float(values.mean()),
               "min": float(values.min()), "max": float(values.max()),
               "null_mean": float(np.mean(null_means)), "null_sd": float(np.std(null_means)),
               "shared_key_prediction": pred}
              if False else
              {"pairs": len(observed), "mean": float(values.mean()), "min": float(values.min()),
               "max": float(values.max()), "null_mean": float(np.mean(null_means)),
               "null_sd": float(np.std(null_means)), "shared_key_prediction": pred},
              open(out, "w", encoding="utf-8"), indent=1)
    print("wrote %s" % out)
    return 0


if __name__ == "__main__":
    sys.exit(main())
