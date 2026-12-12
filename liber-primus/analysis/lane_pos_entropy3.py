"""Third formulation, with a plant that can actually fire: real English words from KJV.

Why the earlier two runs do not count:
  * v1 pooled all positions; dBPC 0.0101 for LP2 and 0.0101 for English -> no separation.
  * v2 used first/middle/last classes but built "English words" by chopping a continuous
    rune stream into chunks, which destroys exactly the word-initial/final structure the
    statistic is about.  Plant did not fire -> instrument unvalidated.

Here the English control is real words from data/kjv.txt, each letter mapped injectively into
the 29 rune indices (26 letters < 29, so the map is faithful).  Cut to the corpus's own word
length distribution so that class sizes match LP2 exactly.

Read the result only if the English plant separates from the shuffle.
"""
import collections
import math
import os
import random
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from lane_positional_entropy import load_words, index, entropy  # noqa: E402
from lane_positional_entropy2 import stats  # noqa: E402

LET = {c: i for i, c in enumerate("abcdefghijklmnopqrstuvwxyz")}


def kjv_words(path, lens):
    """Real English words, letters -> rune indices, cut to the given length profile."""
    pool = []
    for tok in open(path, encoding="utf-8", errors="ignore").read().lower().split():
        w = [LET[c] for c in tok if c in LET]
        if w:
            pool.append(w)
    rng = random.Random(7)
    out, k = [], 0
    while len(out) < len(lens):
        w = pool[rng.randrange(len(pool))]
        L = lens[k % len(lens)]
        out.append((w * (L // len(w) + 1))[:L])
        k += 1
    return out[:len(lens)]


def main():
    path = os.path.join(HERE, "..", "data", "krisyotam_runes.txt")
    words = load_words(path)
    idx, alph = index(words)
    lens = [len(w) for w in words]
    kj = os.path.join(HERE, "..", "data", "kjv.txt")
    eng = kjv_words(kj, lens) if os.path.exists(kj) else None
    if eng is None:
        print("kjv.txt missing"); return
    rng = random.Random(3301)
    sh = []
    for w in idx:
        s = w[:]
        rng.shuffle(s)
        sh.append(s)
    print(f"words {len(idx)}  chars {sum(lens)}  alphabet {alph}  "
          f"english source {len(eng)} words")
    print(f"{'stream':9s} {'H(first)':>9} {'H(mid)':>8} {'H(last)':>8} {'chi2':>9}")
    vals = {}
    for name, w in (("LP2", idx), ("SHUFFLE", sh), ("ENGLISH", eng)):
        per, chi, tot = stats(w, alph)
        vals[name] = chi
        print(f"{name:9s} {per['first'][1]:9.3f} {per['middle'][1]:8.3f} "
              f"{per['last'][1]:8.3f} {chi:9.1f}", flush=True)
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
    print(f"\nshuffle null: mean {mu:.1f} sd {sd:.1f} p95 {p95:.1f} max {null[-1]:.1f}")
    for name in ("LP2", "SHUFFLE", "ENGLISH"):
        v = vals[name]
        print(f"  {name:9s} chi2 {v:9.1f}  z {(v-mu)/sd:+7.2f}  "
              f"{'ABOVE null' if v > null[-1] else ('above p95' if v > p95 else 'inside null')}")


if __name__ == "__main__":
    main()
