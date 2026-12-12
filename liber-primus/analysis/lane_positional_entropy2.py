"""Positional entropy, second formulation: first / middle / last within the printed word.

The first version (lane_positional_entropy.py) failed its plant: LP2 scored dBPC 0.0101 and
English 0.0101 --- the pooled-position entropy is swamped by alphabet breadth at n = 13 136,
so the instrument could not separate a plaintext from a shuffle.  By PROTOCOL 2.1 that is a
broken instrument, not a null, and it is reported as such.

This formulation asks the sharper question the Voynich work actually reports: the entropy of
the symbol distribution in each positional class, and a chi-square test of independence
between class and symbol against a permutation null.  Three streams, same word lengths:
  LP2      -- the printed corpus
  SHUFFLE  -- runes permuted inside each word (class sizes and monogram law preserved)
  ENGLISH  -- English rune stream cut into the corpus's own word lengths
"""
import collections
import math
import os
import random
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import lane_continuous2 as lc  # noqa: E402
from lane_positional_entropy import load_words, index, entropy  # noqa: E402


def classes(words):
    out = []
    for w in words:
        n = len(w)
        if n == 1:
            out.append(("solo", w))
            continue
        out.append(("first", [w[0]]))
        if n > 2:
            out.append(("middle", w[1:-1]))
        out.append(("last", [w[-1]]))
    return out


def stats(words, alph):
    cl = classes(words)
    tab = collections.defaultdict(lambda: [0] * alph)
    for name, seq in cl:
        for x in seq:
            tab[name][x] += 1
    rows = {k: v for k, v in tab.items()}
    tot = sum(sum(v) for v in rows.values())
    per = {}
    for k, v in rows.items():
        per[k] = (sum(v), entropy(dict(enumerate(v)), sum(v)))
    # chi-square of class x symbol independence
    rowsum = {k: sum(v) for k, v in rows.items()}
    colsum = [sum(rows[k][j] for k in rows) for j in range(alph)]
    chi = 0.0
    for k in rows:
        for j in range(alph):
            e = rowsum[k] * colsum[j] / tot
            if e > 0:
                chi += (rows[k][j] - e) ** 2 / e
    return per, chi, tot


def main():
    path = os.path.join(HERE, "..", "data", "krisyotam_runes.txt")
    words = load_words(path)
    idx, alph = index(words)
    lens = [len(w) for w in words]
    eng = lc.english_stream(sum(lens) + 100)
    e, k = [], 0
    for L in lens:
        e.append(eng[k:k + L])
        k += L
    sh = []
    rng = random.Random(3301)
    for w in idx:
        s = w[:]
        rng.shuffle(s)
        sh.append(s)
    print(f"grammar chars {sum(lens)}  alphabet {alph}")
    print(f"{'stream':9s} {'H(first)':>9} {'H(mid)':>8} {'H(last)':>8} {'chi2':>10}")
    res = {}
    for name, w in (("LP2", idx), ("SHUFFLE", sh), ("ENGLISH", e)):
        per, chi, tot = stats(w, alph)
        res[name] = chi
        print(f"{name:9s} {per['first'][1]:9.3f} {per['middle'][1]:8.3f} "
              f"{per['last'][1]:8.3f} {chi:10.1f}", flush=True)
    # permutation null for chi2
    null = []
    for _ in range(200):
        r = random.Random(rng.randrange(10**9))
        s2 = []
        for w in idx:
            t = w[:]
            r.shuffle(t)
            s2.append(t)
        null.append(stats(s2, alph)[1])
    null.sort()
    mu = sum(null) / len(null)
    sd = (sum((v - mu) ** 2 for v in null) / (len(null) - 1)) ** 0.5
    p95 = null[int(0.95 * (len(null) - 1))]
    print(f"\npermutation null chi2: mean {mu:.1f} sd {sd:.1f} p95 {p95:.1f} max {null[-1]:.1f}")
    for name in ("LP2", "SHUFFLE", "ENGLISH"):
        v = res[name]
        z = (v - mu) / sd
        print(f"  {name:9s} chi2 {v:10.1f}  z {z:+6.2f}  "
              f"{'above null' if v > p95 else 'inside null'}")


if __name__ == "__main__":
    main()
