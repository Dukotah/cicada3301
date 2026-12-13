"""Lane 517: a null that keeps the doublet structure - was the corpus's negative median an artefact of the shuffle?

Every null in this map shuffles the runes of a block, which turns a stream with 0.68 per cent doubles into one with 3.45,
so on a shuffle the repair fires at 1/29 of positions while on the corpus it fires at a fifth of that.  A decoder that
charges for repairs therefore prefers the shuffle, slightly, at every block - and the median excesses of -0.03 to -0.05
could be that charge rather than a property of the book.

The fix is the standard one: a null that preserves the mechanism's own statistic.  Shuffle *within* the segments between
surviving doubles, so the positions of every doublet are kept and the multiset is kept, and only the sequence inside each
run changes.  Then the two streams differ in arrangement and agree in every doublet statistic.
"""
import json
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(os.path.dirname(HERE), "src"))
import lane_384_phrase_keys as l384  # noqa: E402
import pscreen  # noqa: E402
from lane_365_decoder_on_real import NAMES  # noqa: E402
from lane_514_repair_hmm import decode_repair  # noqa: E402

N = 29
PATH = os.path.join(HERE, "lane_517_matched_null.json")
IDX = l384.IDX
NAME_TO_IDX = {name: i for i, name in enumerate(NAMES)}


def segment_shuffle(ct, rng):
    """permute inside the runs between surviving doubles: every doublet stays exactly where it was"""
    ct = np.asarray(ct).copy()
    out = ct.copy()
    start = 0
    for i in range(1, len(ct) + 1):
        if i == len(ct) or ct[i] == ct[i - 1]:
            seg = ct[start:i].copy()
            rng.shuffle(seg)
            out[start:i] = seg
            start = i - 1 if i < len(ct) else i
        if i == len(ct):
            break
    return out


def parse_key(s):
    names, i = [], 0
    order = sorted(range(N), key=lambda j: -len(NAMES[j]))
    while i < len(s):
        for j in order:
            if s.startswith(NAMES[j], i):
                names.append(NAMES[j])
                i += len(NAMES[j])
                break
        else:
            return None
    return names


def main():
    out = json.load(open(PATH)) if os.path.exists(PATH) else {}
    rows = out.setdefault("rows", {})
    QLOG = pscreen.mixture()
    pages = l384.m277.parse_master()
    corpus = json.load(open(os.path.join(HERE, "lane_503_corpus.json")))
    keys = {v["page"]: v["key"] for v in corpus["rows"].values() if v["length"] == 12}
    top = sorted(((v["per_window"], v["page"]) for v in corpus["rows"].values() if v["length"] == 12), reverse=True)[:5]
    rng = np.random.default_rng(517)
    for _, page in top:
        names = parse_key(keys[page])
        if names is None:
            continue
        key = np.asarray([NAME_TO_IDX[n] for n in names], dtype=np.int64)
        ct = np.asarray([IDX[c] for c in pages[page - 1] if c in IDX], dtype=np.int64)
        real = decode_repair(ct, key, QLOG)[1] / max(1, len(ct) - 3)
        plain, matched = [], []
        for _ in range(5):
            a = ct.copy()
            rng.shuffle(a)
            plain.append(decode_repair(a, key, QLOG)[1] / max(1, len(ct) - 3))
            b = segment_shuffle(ct, rng)
            matched.append(decode_repair(b, key, QLOG)[1] / max(1, len(ct) - 3))
        rows[str(page)] = dict(page=int(page), len=int(len(ct)), real=round(real, 4),
                               plain_max=round(max(plain), 4), matched_max=round(max(matched), 4),
                               excess_plain=round(real - max(plain), 4), excess_matched=round(real - max(matched), 4),
                               doublets=int((ct[1:] == ct[:-1]).sum()))
        r = rows[str(page)]
        print("page %2d doubles %2d | real %8.4f  shuffle %8.4f (%+.4f)  matched %8.4f (%+.4f)"
              % (page, r["doublets"], r["real"], r["plain_max"], r["excess_plain"], r["matched_max"],
                 r["excess_matched"]), flush=True)
        with open(PATH, "w") as fh:
            json.dump(out, fh, indent=2, sort_keys=True)
            fh.write("\n")
    if rows:
        e1 = [r["excess_plain"] for r in rows.values()]
        e2 = [r["excess_matched"] for r in rows.values()]
        print("\nmedian excess: shuffle null %+.4f   matched null %+.4f" % (float(np.median(e1)), float(np.median(e2))))
    return 0


if __name__ == "__main__":
    sys.exit(main())
