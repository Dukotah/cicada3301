"""Lane 342: does every repair-model negative depend on the repair rate being 0.775, or does it hold over a range?

The block's repeat retention is 0.225 when it is measured in the transcription (K-STAT-21), and about 0.29-0.35
when it is measured on the printed pages (K-COR-31/32/33), because a fair part of the doubles the pages carry do
not reach the transcription at all.  So the number the repair decoder is built on - Q = 0.775, the probability
that a repeat opportunity is re-drawn - is known only to about +-0.1, and every negative this project has
recorded under that model (K-COR-56, K-COR-60/62, K-COR-64/65/66/67, K-COR-70, lanes 318-322, 340) inherits that
uncertainty unless the instrument is shown to be insensitive to it.

This lane measures that insensitivity directly, on ground truth, by crossing the two rates: ciphertexts
generated at Q_true in {0.50, 0.65, 0.775, 0.85} and searched with the full four-rune enumeration decoded at
Q_model in {0.50, 0.65, 0.775, 0.85}.  Sixteen cells.  For each: rank of the true key, score of the best
candidate, and overlap with the known plaintext.

A diagonal-only result would say our negatives are point measurements; a result that stays solid off the
diagonal says a negative from this search means the page is not that key whatever the true rate is, which is
what the map needs to be able to claim.
"""
import json
import math
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import lane_264_lp2_prime_scan as m264  # noqa: E402
import lane_277_master_gpos as m277  # noqa: E402
from lane_289_key_search import render  # noqa: E402
from lane_318_four_keys import KEEP, all_keys, dp_key, encode_periodic, ref_seq, screen, tile  # noqa: E402

N = 29
L = 4
QS = (0.50, 0.65, 0.775, 0.85)
KEY_TRUE = [3, 11, 20, 7]
PAGES = 60


def search(c, LOG, q_model, keep=KEEP):
    lp_rep = math.log(q_model / 29.0)
    lp_hon = math.log(1 - q_model / 29.0)
    keys = all_keys(L, None)
    sc = screen(c, tile(keys, len(c) + 5), LOG)
    rows = []
    for i in np.argsort(-sc)[:keep]:
        key = [int(v) for v in keys[i]]
        s2, path = dp_key(c, key, LOG, lp_rep=lp_rep, lp_hon=lp_hon)
        rows.append({"key": key, "score": round(float(s2), 4), "path": path})
    rows.sort(key=lambda r: -r["score"])
    return rows


def main():
    TAB = m264.bigram_table()
    LOG = TAB.reshape(N, N).astype(np.float64)
    plain = ref_seq()[:252]
    out = {"L": L, "keys": N ** L, "cells": {}, "plain_len": len(plain)}
    for q_true in QS:
        rng = np.random.RandomState(3301)
        c = encode_periodic(plain, KEY_TRUE, q_true, rng)
        for q_model in QS:
            rows = search(c, LOG, q_model)
            rank = next((i + 1 for i, r in enumerate(rows) if r["key"] == KEY_TRUE), None)
            best_ov = max(sum(1 for a, b in zip(r["path"], plain) if a == b) / len(plain) for r in rows[:10])
            tree_ov = sum(1 for a, b in zip(dp_key(c, KEY_TRUE, LOG,
                                                   lp_rep=math.log(q_model / 29.0),
                                                   lp_hon=math.log(1 - q_model / 29.0))[1], plain)
                          if a == b) / len(plain)
            cell = {"rank_of_true_key": rank, "best_score": rows[0]["score"],
                    "best_overlap": round(best_ov, 3), "true_key_overlap": round(tree_ov, 3),
                    "true_key_score": round(dp_key(c, KEY_TRUE, LOG,
                                                   lp_rep=math.log(q_model / 29.0),
                                                   lp_hon=math.log(1 - q_model / 29.0))[0], 4),
                    "cipher_len": int(len(c))}
            out["cells"]["qtrue_%.3f_qmodel_%.3f" % (q_true, q_model)] = cell
            print("q_true %.3f  q_model %.3f  rank %s  best %.4f  best_ov %.3f  truth_ov %.3f"
                  % (q_true, q_model, rank, rows[0]["score"], best_ov, tree_ov), flush=True)
    out["solid"] = all(v["rank_of_true_key"] == 1 for v in out["cells"].values())
    out["min_true_overlap"] = min(v["true_key_overlap"] for v in out["cells"].values())
    print("solid across the grid:", out["solid"], " worst true-key overlap:", out["min_true_overlap"], flush=True)
    with open(os.path.join(m264.LP, "analysis", "lane_342_qrobust.json"), "w", encoding="utf-8") as fh:
        json.dump(out, fh, ensure_ascii=False, indent=1)


if __name__ == "__main__":
    main()
