"""Does the two-channel screen put the true key of a real page further above chance than bigrams alone?

Before re-basing the six-rune campaign on a new screen, measure the screen where the answer is known: image 03.jpg
(key DIVINITY, eight runes) and 14.jpg (FIRFUMFERENFE, thirteen), each against 20 000 random keys of the same length,
scored by bigrams, by rune quadgrams, and by the standardised sum of the two.  The decision rule is the one the L = 6
pool faces: with a keep of 300 out of 29^6, the pool holds the key only if the key's score beats about the 5.4 sigma
order statistic; a screen that lifts the measured z from 4.4 to 5.6 is the difference between a campaign that cannot
succeed and one that can.
"""
import json
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import lane_264_lp2_prime_scan as m264  # noqa: E402
import qscreen  # noqa: E402

sys.path.insert(0, os.path.join(m264.LP, "src"))
from lp import corpus, gematria as gp  # noqa: E402

N = 29
PREFIX = 100
W = 25
SAMPLES = 20000


def tile(key, n):
    k = len(key)
    reps = int(np.ceil(n / k)) + 1
    return np.tile(np.asarray(key, dtype=np.int16), (1, reps))[:, :n]


def score_all(c, ext, LOG, QLOG):
    """per-key bigram mean, quadgram mean and the standardised sum, each summed over the prefix's windows"""
    n = min(len(c), PREFIX)
    out = np.zeros((ext.shape[0], 3))
    for start in range(0, n - W, W):
        seg = c[start:start + W]
        best = np.full((ext.shape[0], 3), -1e18)
        for sh in (0, 1):
            a = start + sh
            p = (seg[None, :] - ext[:, a:a + W]).astype(np.int32) % N
            bg = LOG[p[:, :-1] * N + p[:, 1:]].mean(axis=1)
            qg = QLOG[p[:, :-3] * N ** 3 + p[:, 1:-2] * N ** 2 + p[:, 2:-1] * N + p[:, 3:]].mean(axis=1)
            comb = (bg - qscreen.BIGRAM_NULL[0]) / qscreen.BIGRAM_NULL[1] + (qg - qscreen.QUAD_NULL[0]) / qscreen.QUAD_NULL[1]
            best = np.maximum(best, np.stack([bg, qg, comb], axis=1))
        out += best
    return out


def main():
    LOG = m264.bigram_table().reshape(N, N).astype(np.float64).ravel()
    QLOG = qscreen.quad_table()
    rng = np.random.default_rng(20261214)
    out = []
    for label, keyword in (("03.jpg", "DIVINITY"), ("14.jpg", "FIRFUMFERENFE")):
        page = corpus.page_by_label(label)
        ct = np.array([gp.RUNE_TO_IDX[ch] for ch in page["runes"] if ch in gp.RUNE_TO_IDX][:PREFIX], dtype=np.int64)
        kt = gp.keyword_to_indices(keyword)
        keys = rng.integers(0, N, size=(SAMPLES, len(kt)))
        null = score_all(ct, tile(keys.T, PREFIX + 2), LOG, QLOG)
        true = score_all(ct, tile(np.array(kt), PREFIX + 2), LOG, QLOG)[0]
        names = ("bigram", "quadgram", "combined")
        row = {"page": label, "key": keyword, "key_len": len(kt), "samples": SAMPLES}
        for j, name in enumerate(names):
            mu, sd = float(null[:, j].mean()), float(null[:, j].std(ddof=1))
            row[name] = {"true": round(float(true[j]), 4), "null_mean": round(mu, 3), "null_sd": round(sd, 3),
                         "z": round(float((true[j] - mu) / sd), 2),
                         "null_max": round(float(null[:, j].max()), 3),
                         "bar_300_of_29e6": round(4.89 * sd + mu, 3),
                         "clears_bar": bool(true[j] > 4.89 * sd + mu)}
        row["corr_bigram_quadgram"] = round(float(np.corrcoef(null[:, 0], null[:, 1])[0, 1]), 3)
        out.append(row)
        print(json.dumps(row, ensure_ascii=False), flush=True)
    with open(os.path.join(m264.LP, "analysis", "lane_373_screen_power.json"), "w", encoding="utf-8") as fh:
        json.dump(out, fh, ensure_ascii=False, indent=1)


if __name__ == "__main__":
    main()
