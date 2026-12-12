"""Would a four-register quadgram screen find keys the ladder's KJV-bigram screen misses?

The five- and six-rune ladders screen on a KJV bigram table (mean log probability over adjacent pairs of a hundred-rune
prefix).  The repo also carries a 79 495-entry quadgram model built from four registers (KJV, Moby Dick, Pride and
Prejudice, War and Peace) and the rig scores with that, so the two instruments are already both present and only the
ladder uses the weaker one.  Since the ladder's limit is its screen (K-INST-22), the question is quantitative and cheap
to answer on the pages whose key is known: sample random keys of the true key's length, score each with both
instruments, and measure how far the true key stands above the random null under each.  That distance, not the rank in
a small sample, is what decides whether a screen of 29^8 keys would see the key at all.
"""
import json
import os
import sys
import time

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import lane_264_lp2_prime_scan as m264  # noqa: E402
import lane_277_master_gpos as m277  # noqa: E402

sys.path.insert(0, os.path.join(m264.LP, "src"))
from lp import corpus, gematria as gp  # noqa: E402
from lp.score import Quadgram  # noqa: E402

NAMES = ["F", "U", "TH", "O", "R", "C", "G", "W", "H", "N", "I", "J", "EO", "P", "X", "S", "T", "B", "E", "M",
         "L", "NG", "OE", "D", "A", "AE", "Y", "IA", "EA"]
SAMPLES = 20000
PREFIX = 100


def translit(seq):
    return "".join(NAMES[x] for x in seq)


def run(label, keyword, LOG, QG, rng):
    page = corpus.page_by_label(label)
    runes = [gp.RUNE_TO_IDX[ch] for ch in page["runes"] if ch in gp.RUNE_TO_IDX]
    ct = np.array(runes[:PREFIX], dtype=np.int64)
    key_true = gp.keyword_to_indices(keyword)
    k = len(key_true)
    keys = rng.integers(0, 29, size=(SAMPLES, k))

    def scores_for(key_matrix):
        pos = np.arange(len(ct)) % k
        dec = (ct[None, :] - key_matrix[:, pos]) % 29
        big = LOG[dec[:, :-1], dec[:, 1:]].mean(axis=1)
        return dec, big

    dec_rand, big_rand = scores_for(keys)
    dec_true, big_true = scores_for(np.array([key_true]))
    t0 = time.time()
    quad_rand = np.array([QG.score_norm(translit(row)) for row in dec_rand])
    quad_true = QG.score_norm(translit(dec_true[0]))
    out = {"page": label, "key": keyword, "key_len": k, "prefix": len(ct), "samples": SAMPLES,
           "bigram": {"true": round(float(big_true[0]), 4), "null_mean": round(float(big_rand.mean()), 4),
                      "null_sd": round(float(big_rand.std(ddof=1)), 4),
                      "z": round(float((big_true[0] - big_rand.mean()) / big_rand.std(ddof=1)), 2),
                      "null_max": round(float(big_rand.max()), 4),
                      "true_beats_all_null": bool(big_true[0] > big_rand.max())},
           "quadgram": {"true": round(float(quad_true), 4), "null_mean": round(float(quad_rand.mean()), 4),
                        "null_sd": round(float(quad_rand.std(ddof=1)), 4),
                        "z": round(float((quad_true - quad_rand.mean()) / quad_rand.std(ddof=1)), 2),
                        "null_max": round(float(quad_rand.max()), 4),
                        "true_beats_all_null": bool(quad_true > quad_rand.max())},
           "seconds_quadgram": round(time.time() - t0, 1)}
    # correlation between the two instruments on the same decodes
    out["corr"] = round(float(np.corrcoef(big_rand, quad_rand)[0, 1]), 3)
    print(json.dumps(out, ensure_ascii=False), flush=True)
    return out


def main():
    LOG = m264.bigram_table().reshape(29, 29).astype(np.float64)
    QG = Quadgram()
    rng = np.random.default_rng(20261213)
    out = [run("03.jpg", "DIVINITY", LOG, QG, rng), run("14.jpg", "FIRFUMFERENFE", LOG, QG, rng)]
    with open(os.path.join(m264.LP, "analysis", "lane_371_quadgram_screen.json"), "w", encoding="utf-8") as fh:
        json.dump(out, fh, ensure_ascii=False, indent=1)


if __name__ == "__main__":
    main()
