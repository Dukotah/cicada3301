"""Lane 194 -- does the cipher know about words?

Lane 192-193 established that LP2's dashes are the plaintext's word boundaries. That creates a
question a stream of runes could not ask: is any statistic different at the *first* or *last*
position of a word than in the interior?

For a position-wise additive key, the answer must be no: the key adds the same way whether a rune
sits at a word edge or in the middle, so first/middle/last positions must all look alike. If they do
not, the cipher is using word structure -- a per-word key, a per-word reset, a per-word substitution
-- and that is a leak, because word structure is known plaintext.

Every statistic is compared against a simulated ciphertext built the same way the book is built:
English (KJV words) transliterated into Gematria with the F-skip, then a uniform additive keystream
over the same word lengths.
"""
import collections
import os
import random
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', 'src'))
DATA = os.path.join(HERE, '..', 'data')
from lp.gematria import keyword_to_indices, runes_to_indices, GEMATRIA   # noqa: E402

NRUNE = 29
F_IDX = 0


def lp_words():
    txt = open(os.path.join(DATA, 'krisyotam_runes.txt'), encoding='utf-8').read()
    out = []
    for i, chunk in enumerate(txt.split('%')):
        if i == 56:                      # the PARABLE page is plaintext (lane 193b)
            continue
        for line in chunk.split('\n'):
            for w in line.split('/')[0].split('-'):
                r = [ch for ch in w if 0x16A0 <= ord(ch) <= 0x16FF]
                if r:
                    idx = [i2 for i2 in runes_to_indices(''.join(r)) if i2 != F_IDX]
                    if idx:
                        out.append(idx)
    return out


def sim_words(n_words, seed=194):
    """English words -> runes (F-skip) -> additive uniform keystream, same lengths as LP2."""
    rng = random.Random(seed)
    txt = open(os.path.join(DATA, 'kjv.txt'), encoding='utf-8', errors='ignore').read()
    eng = [w for w in re.findall(r"[A-Za-z]+", txt)]
    out = []
    while len(out) < n_words:
        w = rng.choice(eng)
        idx = [i for i in keyword_to_indices(w) if i != F_IDX]
        if not idx:
            continue
        out.append([(p + rng.randrange(NRUNE)) % NRUNE for p in idx])
    return out


def stats(words, label):
    pos0 = collections.Counter(w[0] for w in words)
    posl = collections.Counter(w[-1] for w in words)
    mid = collections.Counter(x for w in words for x in w[1:-1]) if any(len(w) > 2 for w in words) else collections.Counter()
    allc = collections.Counter(x for w in words for x in w)
    n0 = sum(pos0.values())
    nl = sum(posl.values())
    nm = sum(mid.values())
    na = sum(allc.values())

    def chi(c, n):
        exp = {k: na * v / na for k, v in [(k, 1) for k in range(NRUNE)]}
        # chi-square against the interior distribution of the same corpus
        ref = {k: (mid.get(k, 0) / nm if nm else 1.0 / NRUNE) for k in range(NRUNE)}
        return sum((c.get(k, 0) - n * ref[k]) ** 2 / (n * ref[k]) for k in range(NRUNE) if ref[k] > 0)

    # doublets: inside a word vs across a word boundary
    in_d = in_n = br_d = br_n = 0
    for w in words:
        in_n += max(0, len(w) - 1)
        in_d += sum(1 for a, b in zip(w, w[1:]) if a == b)
    for a, b in zip(words, words[1:]):
        br_n += 1
        br_d += 1 if a[-1] == b[0] else 0

    ioc0 = sum(v * (v - 1) for v in pos0.values()) / (n0 * (n0 - 1)) if n0 > 1 else 0
    iocm = sum(v * (v - 1) for v in mid.values()) / (nm * (nm - 1)) if nm > 1 else 0
    print(f"\n{label}: {len(words)} words")
    print(f"  IoC  first {ioc0*NRUNE:5.3f}   interior {iocm*NRUNE:5.3f}   "
          f"ratio {ioc0/iocm if iocm else float('nan'):5.3f}")
    print(f"  chi2 first-vs-interior {chi(pos0,n0):7.1f} (28 df)   last-vs-interior {chi(posl,nl):7.1f}")
    print(f"  doublets inside words {100*in_d/in_n:5.3f}% ({in_d}/{in_n})   "
          f"across word boundary {100*br_d/br_n:5.3f}% ({br_d}/{br_n})")
    print(f"  most common first rune {pos0.most_common(3)}   interior {mid.most_common(3)}")
    return dict(ioc0=ioc0, iocm=iocm, chi0=chi(pos0, n0), chil=chi(posl, nl),
                d_in=in_d / in_n, d_br=br_d / br_n)


def main():
    lp = lp_words()
    a = stats(lp, "LP2 (ciphertext, PARABLE excluded)")
    b = stats(sim_words(len(lp)), "simulated: English + uniform additive keystream")
    print("\n=== READ ===")
    print(f"  first/interior IoC ratio   LP2 {a['ioc0']/a['iocm']:.3f}   "
          f"simulated {b['ioc0']/b['iocm']:.3f}")
    print(f"  chi2 first-vs-interior     LP2 {a['chi0']:.1f}   simulated {b['chi0']:.1f}")
    print(f"  doublet inside / across    LP2 {100*a['d_in']:.2f}% / {100*a['d_br']:.2f}%   "
          f"simulated {100*b['d_in']:.2f}% / {100*b['d_br']:.2f}%")
    print("\n  A position-wise additive cipher must show the simulated pattern: no difference")
    print("  between first position and interior, and doublets in both places.")


if __name__ == '__main__':
    sys.exit(main())
