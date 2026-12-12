"""Lane 194b -- the lane-194 statistics against a null distribution, not against one draw.

Lane 194 produced two numbers that look like signal: chi2(first-position vs interior) = 58.0 where a
single simulated corpus gave 27.9, and doublets across a word boundary 1.00 % against 0.69 % inside
words. Neither can be judged against one simulation, so this lane draws 200 corpora built exactly the
way the book is built (KJV words -> F-skipped Gematria -> uniform additive keystream, LP2's word
lengths) and places LP2 in that distribution.
"""
import collections
import os
import random
import re
import statistics
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', 'src'))
DATA = os.path.join(HERE, '..', 'data')
from lp.gematria import keyword_to_indices, runes_to_indices   # noqa: E402
from lane_194_word_position import lp_words, sim_words          # noqa: E402

NRUNE = 29
F_IDX = 0


def chi_first_vs_interior(words):
    pos0 = collections.Counter(w[0] for w in words)
    mid = collections.Counter(x for w in words for x in w[1:-1])
    n0, nm = sum(pos0.values()), sum(mid.values())
    ref = {k: mid.get(k, 0) / nm for k in range(NRUNE)}
    return sum((pos0.get(k, 0) - n0 * ref[k]) ** 2 / (n0 * ref[k]) for k in range(NRUNE) if ref[k] > 0)


def doublet_split(words):
    in_d = in_n = br_d = br_n = 0
    for w in words:
        in_n += max(0, len(w) - 1)
        in_d += sum(1 for a, b in zip(w, w[1:]) if a == b)
    for a, b in zip(words, words[1:]):
        br_n += 1
        br_d += 1 if a[-1] == b[0] else 0
    return in_d / in_n, br_d / br_n


def main():
    lp = lp_words()
    c_lp = chi_first_vs_interior(lp)
    di_lp, db_lp = doublet_split(lp)
    print(f"LP2: chi2 {c_lp:.1f}   doublets inside {100*di_lp:.3f}%  across {100*db_lp:.3f}%"
          f"  ratio across/inside {db_lp/di_lp:.2f}")

    n_sim = 200
    chis, ratios = [], []
    for s in range(n_sim):
        w = sim_words(len(lp), seed=1000 + s)
        chis.append(chi_first_vs_interior(w))
        di, db = doublet_split(w)
        ratios.append(db / di if di else float('nan'))
    chis.sort()
    ratios.sort()
    print(f"\nnull ({n_sim} simulated corpora):")
    print(f"  chi2        min {chis[0]:.1f}  median {statistics.median(chis):.1f}  "
          f"p95 {chis[int(0.95*n_sim)]:.1f}  max {chis[-1]:.1f}")
    print(f"  across/inside doublet ratio  min {ratios[0]:.2f} median {statistics.median(ratios):.2f} "
          f"p95 {ratios[int(0.95*n_sim)]:.2f} max {ratios[-1]:.2f}")

    p_chi = sum(1 for x in chis if x >= c_lp) / n_sim
    p_ratio = sum(1 for x in ratios if x >= db_lp / di_lp) / n_sim
    print(f"\n  LP2 chi2 percentile p = {p_chi:.3f}   "
          f"({'BELOW the null 95th' if p_chi > 0.05 else 'above the null 95th'})")
    print(f"  LP2 doublet-ratio percentile p = {p_ratio:.3f}   "
          f"({'BELOW the null 95th' if p_ratio > 0.05 else 'above the null 95th'})")
    print("\n  (with 200 draws the smallest resolvable p is 0.005; a p near 0.05 with two")
    print("   statistics tested is not a finding -- it is what two shots at 5 % look like.)")


if __name__ == '__main__':
    sys.exit(main())
