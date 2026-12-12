"""Lane 454: the aligned shared key - the key restarts on every page.

K-INST-69 excludes a key shared by all blocks *at unknown offsets*, and it stops at eighty runes
because each block has to find its own offset from 240 runes.  There is a much more constrained version
of the same hypothesis that needs no phase at all: the encipherer restarts the key at the top of every
page, so every block begins at key position zero.  Nothing then has to be searched, all 12 086 runes
pool directly, and the pooling supports a period of 250 runes rather than 80.

It is also the design a person enciphering page by page would most plausibly use, and the map has never
tested it: the only reuse test it holds (K-INST-51) intersected six-rune key pools and said nothing
about longer keys, aligned or not.

The test is the M step alone at each length - class histograms over all blocks at once - scored by the
total likelihood at offset zero, with the best single global shift also reported in case the book's
pages start one or two runes in.  Power is a corpus-scale plant keyed at zero offset; the null is the
same machinery on blocks shuffled individually.
"""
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

N = 29
IDX = l384.IDX
PATH = os.path.join(HERE, "lane_454_aligned_key.json")
logq = l451.model()
lex = l452.lex
LENGTHS = list(range(7, 251))


def zero_key(blocks, L):
    """M step with every block at offset zero."""
    key = np.zeros(L, dtype=np.int64)
    totals = np.zeros(L)
    groups = [[] for _ in range(L)]
    for b in blocks:
        r = np.arange(len(b)) % L
        for cls in range(L):
            sel = b[r == cls]
            if len(sel):
                groups[cls].append(sel)
    idx = np.arange(N)
    for cls in range(L):
        vals = np.concatenate(groups[cls]) if groups[cls] else np.zeros(0, dtype=np.int64)
        cnts = np.bincount(vals, minlength=N).astype(float)
        ll = np.array([np.dot(cnts, logq[(idx - k) % N]) for k in range(N)])
        key[cls] = int(np.argmax(ll))
        totals[cls] = ll.max()
    return key, float(totals.sum())


def aligned_ll(blocks, key):
    """Sum of per-block likelihood at offset zero, and under one shared global shift."""
    L = len(key)
    per_block = []
    for b in blocks:
        pos = np.arange(len(b))
        out = np.empty(L)
        for d in range(L):
            out[d] = logq[(b - key[(pos + d) % L]) % N].sum()
        per_block.append(out)
    zero = float(sum(v[0] for v in per_block))
    glob = float(sum(v.max() for v in per_block))
    return zero, glob, per_block


def scan(blocks, lengths=LENGTHS):
    rows = []
    for L in lengths:
        _, zero = zero_key(blocks, L)
        rows.append(dict(L=L, zero=round(zero, 1)))
    return rows


def main():
    out = json.load(open(PATH)) if os.path.exists(PATH) else {}
    blocks = [l451.block(p) for p in l451.unsolved()]
    n = int(sum(len(b) for b in blocks))

    if "plant" not in out:
        out["plant"] = {}
        for L in (50, 200):
            pts, key, offs, pl = l452.plant_corpus(L, seed=455 + L)
            pl = [(p + key[np.arange(len(p)) % L]) % N for p in pts]  # restart the key on every block
            est, _ = zero_key(pl, L)
            rec = dict(L=L, hit=round(l452.hit_rate(est, key), 3),
                       zero=round(aligned_ll(pl, est)[0], 1),
                       coverage=round(l452.coverage(pl, est, np.zeros(len(pl), dtype=np.int64)), 4),
                       true_coverage=round(float(np.mean(
                           [float(l451.phrase_score(l384.translit(p), lex)["covered"]) for p in pts])), 4))
            out["plant"][str(L)] = rec
            print("plant L=%3d aligned: key recovered %.2f, coverage %.4f (true %.4f)"
                  % (L, rec["hit"], rec["coverage"], rec["true_coverage"]), flush=True)
            with open(PATH, "w") as fh:
                json.dump(out, fh, indent=2, sort_keys=True)
                fh.write("\n")

    if "corpus" not in out:
        rows = scan(blocks)
        best = max(rows, key=lambda r: r["zero"])
        key, _ = zero_key(blocks, best["L"])
        zero, glob, _ = aligned_ll(blocks, key)
        best["global_shift"] = round(glob, 1)
        best["coverage"] = round(l452.coverage(blocks, key, np.zeros(len(blocks), dtype=np.int64)), 4)
        out["corpus"] = dict(runes=n, rows=rows, best=best)
        print("corpus: best total likelihood %.1f at L=%d (one shared shift: %.1f, coverage %.4f)"
              % (best["zero"], best["L"], glob, best["coverage"]), flush=True)
        with open(PATH, "w") as fh:
            json.dump(out, fh, indent=2, sort_keys=True)
            fh.write("\n")

    if "null" not in out:
        rows = []
        for rep in range(2):
            rng = np.random.default_rng(9700 + rep)
            sh = []
            for b in blocks:
                c = b.copy()
                rng.shuffle(c)
                sh.append(c)
            r = scan(sh, [7, 10, 20, 40, 80, 120, 160, 200, 250])
            rows.append(r)
            print("null#%d: %s" % (rep, [(x["L"], x["zero"]) for x in r]), flush=True)
        out["null"] = rows
        with open(PATH, "w") as fh:
            json.dump(out, fh, indent=2, sort_keys=True)
            fh.write("\n")
    return 0


if __name__ == "__main__":
    sys.exit(main())
