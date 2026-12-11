"""Lane 194c -- is the word-internal doublet suppression a length confound?

Lane 194b found LP2's doublet rate across a word boundary (1.00 %) higher than inside words (0.69 %),
ratio 1.44 against a 200-corpus null whose median is 1.00 and max 1.30. Before calling it a word-aware
mechanism, the obvious confound: inside-word pairs are concentrated in long words, so any length
dependence of the deficit would produce the same ratio. So compare inside-word rates per length bucket
against the null, and across-boundary rates conditioned on the two adjacent word lengths.
"""
import collections
import os
import statistics
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', 'src'))
from lane_194_word_position import lp_words, sim_words   # noqa: E402


def inside_by_len(words):
    c = collections.defaultdict(lambda: [0, 0])   # len -> [doublets, pairs]
    for w in words:
        L = len(w)
        for a, b in zip(w, w[1:]):
            c[L][1] += 1
            if a == b:
                c[L][0] += 1
    return c


def main():
    lp = lp_words()
    lp_c = inside_by_len(lp)
    sims = [inside_by_len(sim_words(len(lp), seed=2000 + s)) for s in range(60)]

    print("inside-word doublet rate by word length (LP2 vs 60 simulated corpora)\n")
    print(f"{'len':>4} {'LP2 %':>8} {'null median %':>14} {'null p95 %':>11} {'pairs LP2':>10}")
    for L in range(3, 10):
        d, n = lp_c[L]
        if n < 50:
            continue
        vals = sorted(100.0 * s[L][0] / s[L][1] for s in sims if s.get(L) and s[L][1] > 0)
        med = statistics.median(vals)
        p95 = vals[int(0.95 * len(vals))]
        print(f"{L:>4} {100.0*d/n:8.3f} {med:14.3f} {p95:11.3f} {n:>10}")

    # across-boundary, split by whether either neighbour is long
    def br(words):
        short = [0, 0]
        long_ = [0, 0]
        for a, b in zip(words, words[1:]):
            key = short if (len(a) <= 3 and len(b) <= 3) else long_
            key[1] += 1
            if a[-1] == b[0]:
                key[0] += 1
        return short, long_

    s_lp, l_lp = br(lp)
    print("\nacross word boundary:")
    print(f"  both words <=3 runes : {100.0*s_lp[0]/s_lp[1]:6.3f}% ({s_lp[0]}/{s_lp[1]})")
    print(f"  otherwise            : {100.0*l_lp[0]/l_lp[1]:6.3f}% ({l_lp[0]}/{l_lp[1]})")
    tot_in = sum(v[0] for v in lp_c.values())
    tot_pairs = sum(v[1] for v in lp_c.values())
    print(f"  inside words (all)   : {100.0*tot_in/tot_pairs:6.3f}% ({tot_in}/{tot_pairs})")
    print("\n  If LP2's inside-rate is LOW in every length bucket against the same-bucket null,")
    print("  the suppression is word-internal and not a length artefact.")


if __name__ == '__main__':
    sys.exit(main())
