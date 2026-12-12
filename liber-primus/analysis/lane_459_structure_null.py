"""Lane 459: are the short pages structurally odd, measured against real windows of the same length?

Two small effects were noticed while chasing page 65 and neither was ever put on the map: page 67's raw
ciphertext scores 0.4 units above its own shuffles on the quadgram scale, and page 65 stands out under
the linear-filter search until a length-matched null is used.  Both were measured against shuffles, and
K-INST-75 has just shown that shuffles are the wrong null for this kind of question.

So the short pages are measured here against two hundred real windows of their own length, cut from the
other unsolved blocks, on two statistics: the raw quadgram score of the ciphertext, and the repeat
structure of the ciphertext (how many of its 3-grams occur more than once).  A hint page, a code table
or a page that is partly plaintext should show up on at least one of them; a page that is ordinary
ciphertext should not.
"""
import json
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import lane_451_em_shared_key as l451  # noqa: E402
import lane_456_linear_filter as l456  # noqa: E402

N = 29
PATH = os.path.join(HERE, "lane_459_structure_null.json")
TARGETS = [16, 65, 66, 67, 71, 72]
WINDOWS = 200


def repeat3(c):
    """How many trigrams occur more than once."""
    grams = [tuple(c[i:i + 3]) for i in range(len(c) - 2)]
    seen = {}
    for g in grams:
        seen[g] = seen.get(g, 0) + 1
    return int(sum(v - 1 for v in seen.values() if v > 1))


def windows(n, length, seed, exclude):
    blocks = []
    for p in l451.unsolved():
        if p in exclude:
            continue
        b = l451.block(p)
        if len(b) >= length:
            blocks.append(b)
    rng = np.random.default_rng(seed)
    out = []
    while len(out) < n:
        b = blocks[int(rng.integers(0, len(blocks)))]
        off = int(rng.integers(0, len(b) - length + 1))
        out.append(b[off:off + length].copy())
    return out


def main():
    out = json.load(open(PATH)) if os.path.exists(PATH) else {}
    pages = l384_pages = None
    for page in TARGETS:
        tag = str(page)
        if tag in out:
            continue
        try:
            c = l451.block(page)
        except Exception:
            print("page %d not available" % page, flush=True)
            continue
        length = len(c)
        ws = windows(WINDOWS, length, 4590 + page, set(TARGETS))
        z = l456.quad_score(c)
        zs = np.asarray([l456.quad_score(w) for w in ws])
        r = repeat3(c)
        rs = np.asarray([repeat3(w) for w in ws])
        rec = dict(len=length, z=round(z, 2), z_null_mean=round(float(zs.mean()), 2),
                   z_null_sd=round(float(zs.std()), 2), z_percentile=round(float((zs < z).mean() * 100), 1),
                   repeat3=int(r), repeat3_null_mean=round(float(rs.mean()), 2),
                   repeat3_null_sd=round(float(rs.std()), 2),
                   repeat3_percentile=round(float((rs < r).mean() * 100), 1))
        out[tag] = rec
        print("page %-3s len=%3d z=%6.2f (null %6.2f+-%.2f, %.0f%%) | repeated trigrams %3d (null %.1f+-%.1f, %.0f%%)"
              % (page, length, rec["z"], rec["z_null_mean"], rec["z_null_sd"], rec["z_percentile"],
                 rec["repeat3"], rec["repeat3_null_mean"], rec["repeat3_null_sd"], rec["repeat3_percentile"]),
              flush=True)
        with open(PATH, "w") as fh:
            json.dump(out, fh, indent=2, sort_keys=True)
            fh.write("\n")
    return 0


if __name__ == "__main__":
    sys.exit(main())
