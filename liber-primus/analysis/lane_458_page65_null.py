"""Lane 458: page 65 measured against windows of its own length from the rest of the corpus.

K-OPEN-23 asks whether a 0.49-unit edge on page 65 means anything.  Shuffling that page, which is what
lane 457 did, preserves its rune multiset and so leaves most filters behaving identically: five shuffles
gave a spread of only 0.09, which made the edge look like five standard deviations.  But a shuffle is the
wrong null for a question about maximal values over 48 778 filters at a length of 66 runes.  The right
null is a set of real 66-rune windows cut from the rest of the corpus with the same search run on each:
same length, same alphabet, same maximisation, no shuffling.

So this cuts 150 windows of 66 runes at random offsets from the other unsolved blocks, runs the full
mixed-recurrence search on every one, and reports where page 65's -22.68 falls in that distribution.
It also asks the question a real structure would answer differently from an artefact: if page 65 carries
something, the filter chosen on its first half should still score above the null on its second half.

Usage: python3 analysis/lane_458_page65_null.py [n_windows] [seed]
"""
import json
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import lane_451_em_shared_key as l451  # noqa: E402
import lane_457_mixed_feedback as l457  # noqa: E402

PATH = os.path.join(HERE, "lane_458_page65_null.json")
LEN = 66


def windows(n, seed, exclude=65):
    blocks = [l451.block(p) for p in l451.unsolved() if p != exclude]
    blocks = [b for b in blocks if len(b) >= LEN]
    rng = np.random.default_rng(seed)
    out = []
    while len(out) < n:
        b = blocks[int(rng.integers(0, len(blocks)))]
        off = int(rng.integers(0, len(b) - LEN + 1))
        out.append(b[off:off + LEN].copy())
    return out


def split_half(c):
    """Does the filter chosen on one half still score above the null on the other half?"""
    half = len(c) // 2
    a, b = c[:half], c[half:]
    z_a = l457.search(a)[0]
    z_b = l457.search(b)[0]
    za_on_b = l457.score_rows(l457.decode_all(b, np.asarray([z_a[1]], dtype=np.int64)))[0]
    zb_on_a = l457.score_rows(l457.decode_all(a, np.asarray([z_b[1]], dtype=np.int64)))[0]
    return dict(z_a=round(z_a[0], 2), z_b=round(z_b[0], 2),
                a_filter_on_b=round(float(za_on_b), 2), b_filter_on_a=round(float(zb_on_a), 2))


def main():
    n = int(sys.argv[1]) if len(sys.argv) > 1 and sys.argv[1].isdigit() else 150
    seed = int(sys.argv[2]) if len(sys.argv) > 2 and sys.argv[2].isdigit() else 4580
    out = json.load(open(PATH)) if os.path.exists(PATH) else dict(len=LEN, seed=seed, windows=[])
    while len(out["windows"]) < n:
        w = windows(1, seed + len(out["windows"]))[0]
        z = l457.search(w)[0]
        out["windows"].append(dict(z=round(z[0], 3), params=list(z[1])))
        if len(out["windows"]) % 10 == 0:
            print("window %d: z=%.2f" % (len(out["windows"]), z[0]), flush=True)
            with open(PATH, "w") as fh:
                json.dump(out, fh, indent=2, sort_keys=True)
                fh.write("\n")
    zs = np.asarray([w["z"] for w in out["windows"]])
    page = -22.68
    pct = float((zs < page).mean() * 100)
    print("n=%d windows of %d runes: max %.2f, mean %.2f, sd %.2f, median %.2f"
          % (len(zs), LEN, zs.max(), zs.mean(), zs.std(), float(np.median(zs))))
    print("page 65 at %.2f sits above %.1f %% of them" % (page, pct))
    out["summary"] = dict(n=len(zs), max=float(zs.max()), mean=float(zs.mean()), sd=float(zs.std()),
                          median=float(np.median(zs)), page65=-22.68, percentile_above=round(pct, 1))
    if "split" not in out:
        out["split"] = dict(page65=split_half(l451.block(65)),
                            controls=[split_half(w) for w in windows(6, seed + 999)])
        print("split-half page65:", out["split"]["page65"])
        print("split-half controls:", out["split"]["controls"][:3])
    with open(PATH, "w") as fh:
        json.dump(out, fh, indent=2, sort_keys=True)
        fh.write("\n")
    return 0


if __name__ == "__main__":
    sys.exit(main())
