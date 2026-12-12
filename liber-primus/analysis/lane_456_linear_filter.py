"""Lane 456: the linear-filter family - ciphers that chain from their own ciphertext.

Every additive screen in this map assumes the keystream is independent of the text it encrypts.  A whole
classical family breaks that assumption in a way that costs almost nothing to search: the key rune of a
position is a short linear function of the *preceding ciphertext* runes,

    c_i = p_i + a1 c_{i-1} + a2 c_{i-2} + a3 c_{i-3} + b      (mod 29)
    p_i = c_i - a1 c_{i-1} - a2 c_{i-2} - a3 c_{i-3} - b

With a1 = 1, b = 0 that is cipher-block chaining, each ciphertext rune carried into the next; with
a1 = -1 it is the classical running sum; with all a_j = 0 it degenerates to a plain shift.

The family is 29 + 29^2 + 29^3 filters, times 29 for the constant, which is 7.6e5 decodes of a 240-rune
block - too many to score with quadgrams directly, so the filter is ranked by its best shift under a
unigram score (a histogram and a 29 x 29 matrix product per filter) and the best two hundred are then
re-scored with the rune quadgram table the sweeps use.

Two measurements make a negative mean something.  The plant is a chain built by the same recurrence from
English plaintext, and the search has to put the true filter on top of it.  The control is the same
search on shuffled blocks, which is the height a filter reaches when nothing is there.
"""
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
import pscreen  # noqa: E402
import qscreen  # noqa: E402

N = 29
IDX = l384.IDX
PATH = os.path.join(HERE, "lane_456_linear_filter.json")
QLOG = pscreen.mixture()
QM, QS = qscreen.QUAD_NULL
UNI = l451.model()
TOPK = 200
CHUNK = 30000
_SHIFT = np.stack([UNI[(np.arange(N) - b) % N] for b in range(N)])   # (b, v) -> log q[v - b]


def quad_score(p):
    idx = p[:-3] * N ** 3 + p[1:-2] * N ** 2 + p[2:-1] * N + p[3:]
    return float((QLOG[idx].mean() - QM) / QS)


def decode(c, coeffs):
    k = len(coeffs)
    p = c.astype(np.int64).copy()
    for j in range(1, k + 1):
        p[j:] = (p[j:] - coeffs[j - 1] * c[:-j]) % N
    return p


def rank(c, order, keep=TOPK):
    """Rank filters of this order by their best shift under the unigram score."""
    a = np.asarray(list(itertools.product(range(N), repeat=order)), dtype=np.int64)
    scored = np.empty(len(a))
    for lo in range(0, len(a), CHUNK):
        aa = a[lo:lo + CHUNK]
        p = np.tile(c, (len(aa), 1))
        for j in range(1, order + 1):
            p[:, j:] = (p[:, j:] - aa[:, j - 1][:, None] * c[None, :-j]) % N
        hist = np.zeros((len(aa), N))
        rows = np.repeat(np.arange(len(aa)), p.shape[1])
        np.add.at(hist, (rows, p.reshape(-1)), 1.0)
        scored[lo:lo + len(aa)] = (hist @ _SHIFT.T).max(axis=1)
    top = np.argsort(-scored)[:keep]
    return a[top]


def search(c):
    cands = []
    for order in (1, 2, 3):
        for coeffs in rank(c, order):
            p = decode(c, [int(x) for x in coeffs])
            for b in range(N):
                cands.append((quad_score((p - b) % N), b, tuple(int(x) for x in coeffs)))
    cands.sort(reverse=True)
    return cands[:10]


def coverage_of(c, rec):
    _, b, coeffs = rec
    p = (decode(c, list(coeffs)) - b) % N
    return float(l451.phrase_score(l384.translit(p[len(coeffs):]), l452.lex)["covered"])


def main():
    out = json.load(open(PATH)) if os.path.exists(PATH) else {}
    out.setdefault("blocks", {})
    out.setdefault("null", {})

    if "plant" not in out:
        pt = l452.markov(240, 11)
        chain = np.zeros_like(pt)
        chain[0] = pt[0]
        for i in range(1, len(pt)):
            chain[i] = (pt[i] + chain[i - 1]) % N
        rows = search(chain)
        top = rows[0]
        rec = dict(true_filter=[1], true_b=0, top=top, coverage=round(coverage_of(chain, top), 4),
                   true_coverage=round(float(l451.phrase_score(l384.translit(pt), l452.lex)["covered"]), 4),
                   top_is_truth=bool(list(top[2]) == [1] and top[1] == 0))
        out["plant"] = rec
        print("plant chain (a1=1,b=0): top filter %s b=%d z=%.2f truth-on-top=%s coverage %.4f (true %.4f)"
              % (top[2], top[1], top[0], rec["top_is_truth"], rec["coverage"], rec["true_coverage"]), flush=True)
        with open(PATH, "w") as fh:
            json.dump(out, fh, indent=2, sort_keys=True)
            fh.write("\n")

    for page in l451.unsolved():
        tag = str(page)
        if tag in out["blocks"]:
            continue
        c = l451.block(page)
        rows = search(c)
        top = rows[0]
        out["blocks"][tag] = dict(len=int(len(c)), top=top, coverage=round(coverage_of(c, top), 4))
        print("page %-3s len=%3d top filter %s b=%2d z=%.2f coverage=%.4f"
              % (page, len(c), top[2], top[1], top[0], out["blocks"][tag]["coverage"]), flush=True)
        with open(PATH, "w") as fh:
            json.dump(out, fh, indent=2, sort_keys=True)
            fh.write("\n")

    if "null" not in out or len(out["null"]) < 8:
        for page in l451.unsolved()[:8]:
            tag = str(page)
            if tag in out["null"]:
                continue
            c = l451.block(page)
            rng = np.random.default_rng(4560 + page)
            c = c[rng.permutation(len(c))]
            rows = search(c)
            out["null"][tag] = dict(top=rows[0], coverage=round(coverage_of(c, rows[0]), 4))
            print("null  %-3s top filter %s b=%2d z=%.2f" % (page, rows[0][2], rows[0][1], rows[0][0]), flush=True)
            with open(PATH, "w") as fh:
                json.dump(out, fh, indent=2, sort_keys=True)
                fh.write("\n")
    return 0


if __name__ == "__main__":
    sys.exit(main())
