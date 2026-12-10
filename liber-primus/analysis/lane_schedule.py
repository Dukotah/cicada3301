"""q8, the schedule axis: the seed may change per page while the generator does not.

Every sweep in this project so far used one seed for the whole stream, or one seed per epoch.  The third
arrangement in the audit's own list -- "расписание: непрерывное, постраничное, блочное" -- was never
tested as a *seeding* question: a book built page by page by a script that seeds once per page is a
different hypothesis from a book built in one pass, and it is cheaper to test than either.

The statistic is per page, because a drift window cannot span a whole book: for each page, the key stream
is `PRNG(seed)` with seed = the page's own index, and the page's first 240 runes are scored by the
keyskip DP against 64 random keys of the same length.  A true per-page seed must put the page's z well
outside the band; the aggregate over 55 pages is z/sqrt(55) if there is no signal, so the mean z is a
statistic with sd 0.135 and 55 pages give it power.

Read after the control: the same machinery with the seed set to a value that *did* encode a page must
produce a large z for that page, or the instrument is not connected.

Usage: py -3 lane_schedule.py [nnull] [families]
"""
import math
import os
import random
import statistics
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import lane_keyspace_batch as KB        # noqa: E402
import lane_continuous2 as lc           # noqa: E402
import lane_keyskip_markov as KS        # noqa: E402
import lane_vdelete_markov as VD       # noqa: E402

N = KB.N
S = KB.S
LEN = 240


def page_z(family, seed, page, L2, rng, nnull):
    """z of a per-page seed against random keys of the same length, on this page's own runes."""
    n = min(len(page), LEN)
    C = page[:n]
    width = n + S + 2
    Kb = np.zeros((nnull + 1, width), dtype=np.int64)
    Kb[0] = KB.gen_streams(family, [seed], width)[0][:width]
    for b in range(1, nnull + 1):
        Kb[b] = [rng.randrange(N) for _ in range(width)]
    sc = KB.score_batch(C, Kb, L2, S=S)
    mu, sd = statistics.fmean(sc[1:]), statistics.pstdev(sc[1:])
    return (sc[0] - mu) / sd


def main():
    nnull = int(sys.argv[1]) if len(sys.argv) > 1 else 64
    fams = (sys.argv[2].split(",") if len(sys.argv) > 2
            else ["drand48", "mt_init_genrand", "glibc_rand", "sha256", "cpython_random"])
    L2 = KB.model()
    pages = lc.pages_unsolved()
    rng = random.Random(3301)
    print(f"{len(pages)} pages, first {LEN} runes each, {nnull} random keys per page")

    # control first: a page whose key stream really is PRNG(seed) must light up
    P = VD.english_plain(LEN, rng)   # the control must be English, or the language model sees noise
    K = KB.gen_streams("mt_init_genrand", [424242], LEN + S + 40)[0]
    C, _ = KS.encipher_keyskip(P, K, seed=7)
    width = len(C) + S + 2
    Kb = np.zeros((nnull + 1, width), dtype=np.int64)
    Kb[0] = K[:width]
    for b in range(1, nnull + 1):
        Kb[b] = [rng.randrange(N) for _ in range(width)]
    sc = KB.score_batch(C, Kb, L2, S=S)
    mu, sd = statistics.fmean(sc[1:]), statistics.pstdev(sc[1:])
    print(f"control (plant with seed 424242): z = {(sc[0]-mu)/sd:+.2f}")
    if (sc[0] - mu) / sd < 10:
        print("control below 10 sigma -> instrument not connected, stopping")
        return 1

    print(f"\n{'family':16s} {'seed = page index':>18s} {'seed = page index + 1':>22s}"
          f"  {'pages with z>3':>14s}")
    for fam in fams:
        try:
            Kb_probe = KB.gen_streams(fam, [0], LEN + S + 2)
        except Exception as e:                       # a family that cannot be built is said so
            print(f"{fam:16s} unavailable: {e}")
            continue
        row = []
        for off in (0, 1):
            zs = [page_z(fam, off + i, pg, L2, rng, nnull) for i, pg in enumerate(pages)]
            mz = statistics.fmean(zs)
            sem = 1.0 / math.sqrt(len(zs))
            hi = sum(1 for z in zs if z > 3)
            row.append((mz, sem, hi, max(zs)))
        print(f"{fam:16s} {row[0][0]:+9.2f} +- {row[0][1]:.2f} "
              f"{row[1][0]:+9.2f} +- {row[1][1]:.2f}"
              f"        {row[0][2]:2d} / {row[1][2]:2d}   max z {row[0][3]:+.2f} / {row[1][3]:+.2f}")
    print("\n  a per-page seed would push the mean z far outside +-0.14, and would light up most pages,")
    print("  not one or two: a single page above 3 is the multiplicity of 55, not a signal.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
