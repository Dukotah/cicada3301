"""Lane 460: the fourth-order corner of the linear-filter family.

K-INST-73 excluded ciphers of the form c_i = p_i + a1 c_{i-1} + ... + a3 c_{i-3} + b, and said in as many
words that order four was out of reach because 29^4 = 707 281 filters cannot be quadgram-scored
directly.  They do not need to be: the unigram score of a decode is a histogram dot product, so every
filter at order four is ranked by its best shift in a single pass - the decode vectorised across filters,
the histogram taken with one bincount per chunk - and only the best two hundred are re-scored with the
quadgram table.  That is about a second per twenty thousand filters, thirty-five seconds a block.

The pre-rank has to be shown to keep the truth before the negative counts: a random fourth-order filter
is applied to an English passage and the search must place it inside the two hundred it rescues.

Usage: python3 analysis/lane_460_order4_filter.py --blocks N   (default: all unsolved)
"""
import argparse
import itertools
import json
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(os.path.dirname(HERE), "src"))
import lane_384_phrase_keys as l384  # noqa: E402
import lane_451_em_shared_key as l451  # noqa: E402
import lane_452_soft_em as l452  # noqa: E402
import lane_456_linear_filter as l456  # noqa: E402

N = 29
IDX = l384.IDX
PATH = os.path.join(HERE, "lane_460_order4_filter.json")
CHUNK = 20000
KEEP = 200
_CACHE = os.path.join(HERE, "lane_460_filters.npy")


def filters4():
    if os.path.exists(_CACHE):
        return np.load(_CACHE)
    a = np.asarray(list(itertools.product(range(N), repeat=4)), dtype=np.int16)
    np.save(_CACHE, a)
    return a


def best_shift_scores(c, a):
    """For each filter row, the best unigram score over the 29 constants, and that constant."""
    m = a.shape[0]
    p = np.tile(c, (m, 1))
    for j in range(1, 5):
        p[:, j:] = (p[:, j:] - a[:, j - 1].astype(np.int64)[:, None] * c[None, :-j]) % N
    flat = (np.arange(m, dtype=np.int64)[:, None] * N + p).ravel()
    hist = np.bincount(flat, minlength=m * N).reshape(m, N).astype(np.float64)
    scored = hist @ l456._SHIFT.T
    return scored.max(axis=1), scored.argmax(axis=1)


def search4(c):
    a = filters4()
    scores = np.empty(len(a))
    bs = np.empty(len(a), dtype=np.int64)
    for lo in range(0, len(a), CHUNK):
        s, b = best_shift_scores(c, a[lo:lo + CHUNK])
        scores[lo:lo + len(s)] = s
        bs[lo:lo + len(s)] = b
    top = np.argsort(-scores)[:KEEP]
    best = []
    for t in top:
        coeffs = [int(x) for x in a[t]]
        p = (l456.decode(c, coeffs) - int(bs[t])) % N
        best.append((l456.quad_score(p), int(bs[t]), tuple(coeffs)))
    best.sort(reverse=True)
    return best[:10], float(scores[top].max())


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--blocks", type=int, default=0)
    ap.add_argument("--plant", action="store_true")
    args = ap.parse_args()

    out = json.load(open(PATH)) if os.path.exists(PATH) else {}
    out.setdefault("blocks", {})
    out.setdefault("null", {})

    if args.plant and "plant" not in out:
        pt = l452.markov(240, 31)
        true = [3, 11, 0, 27]
        # encipher: c_i = p_i + 3 c_{i-1} + 11 c_{i-2} + 0 c_{i-3} + 27 c_{i-4}
        c = np.zeros_like(pt)
        for i in range(len(pt)):
            acc = int(pt[i])
            for j, a in enumerate(true, start=1):
                if i - j >= 0:
                    acc += a * int(c[i - j])
            c[i] = acc % N
        rows, pre = search4(c)
        top = rows[0]
        rec = dict(true=true, top=top, pre_rank_max=round(pre, 2),
                   top_is_truth=bool(list(top[2]) == true and top[1] == 0),
                   z=round(top[0], 2),
                   coverage=round(float(l451.phrase_score(l384.translit(
                       l456.decode(c, list(top[2]))), l452.lex)["covered"]), 4))
        out["plant"] = rec
        print("plant order-4 %s: top %s b=%d z=%.2f truth=%s coverage=%.4f"
              % (true, top[2], top[1], top[0], rec["top_is_truth"], rec["coverage"]), flush=True)
        with open(PATH, "w") as fh:
            json.dump(out, fh, indent=2, sort_keys=True)
            fh.write("\n")

    pages = l451.unsolved()
    if args.blocks:
        pages = pages[:args.blocks]
    for page in pages:
        tag = str(page)
        if tag in out["blocks"]:
            continue
        c = l451.block(page)
        rows, pre = search4(c)
        out["blocks"][tag] = dict(len=int(len(c)), top=rows[0], pre_rank_max=round(pre, 2))
        print("page %-3s len=%3d top %s b=%2d z=%.2f" % (page, len(c), rows[0][2], rows[0][1], rows[0][0]),
              flush=True)
        with open(PATH, "w") as fh:
            json.dump(out, fh, indent=2, sort_keys=True)
            fh.write("\n")
    return 0


if __name__ == "__main__":
    sys.exit(main())
