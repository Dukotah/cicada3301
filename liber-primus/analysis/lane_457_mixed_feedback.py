"""Lane 457: mixed feedback - the key rune depends on both the ciphertext and the plaintext behind it.

Lane 456 excluded filters of the form c_i = p_i + sum a_j c_{i-j} + b, where the chaining looks only at
ciphertext.  K-COR-51 excluded autokeying from the plaintext alone at any fixed lag.  Between them sits
the mixed recurrence, which neither covers:

    c_i = p_i + a * c_{i-1} + d * p_{i-1} + b          (first order)
    c_i = p_i + a * c_{i-1} + a2 * c_{i-2} + d * p_{i-1}   (second order in the ciphertext, b = 0)

The decode is now sequential - p_i needs p_{i-1} - so it cannot be vectorised across positions, only
across filters; 49 000 candidates over 240 runes is 12 million operations and stays inside a second per
block.  Scoring is the rune quadgram table.

Power first: a passage is chained with a = 1, d = 1, b = 0 - each ciphertext rune carrying both its
predecessor and the predecessor's plaintext - and the search must return that filter on top.  Control:
shuffled blocks of the same length.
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
import lane_456_linear_filter as l456  # noqa: E402

N = 29
IDX = l384.IDX
PATH = os.path.join(HERE, "lane_457_mixed_feedback.json")
CHUNK = 8000


def family_first():
    rows = []
    for a, d, b in itertools.product(range(N), repeat=3):
        rows.append((a, 0, d, b))
    return np.asarray(rows, dtype=np.int64)


def family_second():
    rows = []
    for a, a2, d in itertools.product(range(N), repeat=3):
        rows.append((a, a2, d, 0))
    return np.asarray(rows, dtype=np.int64)


def decode_all(c, params):
    """p[:, i] for every candidate row of params = (a, a2, d, b)."""
    F = params.shape[0]
    n = len(c)
    a, a2, d, b = params[:, 0], params[:, 1], params[:, 2], params[:, 3]
    p = np.empty((F, n), dtype=np.int64)
    p[:, 0] = (c[0] - b) % N
    p[:, 1] = (c[1] - a * c[0] - d * p[:, 0] - b) % N
    for i in range(2, n):
        p[:, i] = (c[i] - a * c[i - 1] - a2 * c[i - 2] - d * p[:, i - 1] - b) % N
    return p


def score_rows(p):
    idx = p[:, :-3] * N ** 3 + p[:, 1:-2] * N ** 2 + p[:, 2:-1] * N + p[:, 3:]
    sc = l456.QLOG[idx].mean(axis=1)
    return (sc - l456.QM) / l456.QS


def search(c, keep=10):
    best = []
    for params in (family_first(), family_second()):
        for lo in range(0, len(params), CHUNK):
            pp = params[lo:lo + CHUNK]
            z = score_rows(decode_all(c, pp))
            top = np.argsort(-z)[:keep]
            for t in top:
                best.append((float(z[t]), tuple(int(x) for x in pp[t])))
    best.sort(reverse=True)
    return best[:keep]


def coverage_of(c, rec):
    _, params = rec
    row = np.asarray([params], dtype=np.int64)
    p = decode_all(c, row)[0]
    return float(l451.phrase_score(l384.translit(p[2:]), l452.lex)["covered"])


def main():
    out = json.load(open(PATH)) if os.path.exists(PATH) else {}
    out.setdefault("blocks", {})
    out.setdefault("null", {})

    if "plant" not in out:
        pt = l452.markov(240, 21)
        chain = np.zeros_like(pt)
        chain[0] = pt[0]
        for i in range(1, len(pt)):
            chain[i] = (pt[i] + chain[i - 1] + pt[i - 1]) % N      # a = 1, d = 1, b = 0
        rows = search(chain)
        top = rows[0]
        rec = dict(true_params=[1, 0, 1, 0], top=top, coverage=round(coverage_of(chain, top), 4),
                   true_coverage=round(float(l451.phrase_score(l384.translit(pt), l452.lex)["covered"]), 4),
                   top_is_truth=bool(list(top[1]) == [1, 0, 1, 0]))
        out["plant"] = rec
        print("plant (a=1,d=1): top %s z=%.2f truth=%s coverage %.4f (true %.4f)"
              % (top[1], top[0], rec["top_is_truth"], rec["coverage"], rec["true_coverage"]), flush=True)
        with open(PATH, "w") as fh:
            json.dump(out, fh, indent=2, sort_keys=True)
            fh.write("\n")

    for page in l451.unsolved():
        tag = str(page)
        if tag in out["blocks"]:
            continue
        c = l451.block(page)
        rows = search(c)
        out["blocks"][tag] = dict(len=int(len(c)), top=rows[0], coverage=round(coverage_of(c, rows[0]), 4))
        print("page %-3s len=%3d top %s z=%.2f coverage=%.4f"
              % (page, len(c), rows[0][1], rows[0][0], out["blocks"][tag]["coverage"]), flush=True)
        with open(PATH, "w") as fh:
            json.dump(out, fh, indent=2, sort_keys=True)
            fh.write("\n")

    for page in list(l451.unsolved())[:6] + [65, 67, 71, 72]:
        tag = str(page)
        if tag in out["null"]:
            continue
        c = l451.block(page)
        rng = np.random.default_rng(4570 + page)
        c = c[rng.permutation(len(c))]
        rows = search(c)
        out["null"][tag] = dict(len=int(len(c)), top=rows[0])
        print("null  %-3s len=%3d top %s z=%.2f" % (page, len(c), rows[0][1], rows[0][0]), flush=True)
        with open(PATH, "w") as fh:
            json.dump(out, fh, indent=2, sort_keys=True)
            fh.write("\n")
    return 0


if __name__ == "__main__":
    sys.exit(main())
