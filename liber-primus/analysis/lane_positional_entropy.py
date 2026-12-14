"""Positional entropy inside printed words: key-free, language-free, construction-free.

The statistic comes from Voynichese work (Kinnison, Cryptologia 2026): within-word positional
entropy collapse and the marginal gain from context (dBPC).  Nothing here uses a key, a
language model, a numbering convention or a transition model -- only printed word boundaries
and rune counts.  That is why it is worth running first: it is the one statistic that sits
outside all three conditions under which every decode null in the ledger is conditional.

Word boundaries come from data/krisyotam_runes.txt, where '-' separates words, '.'
sentences and '/' or a newline ends a line.  The rune-to-index map is arbitrary: entropy is
invariant under relabelling (that is lemma L1 of the audit), so sorting by codepoint is safe.

Controls, both required before any reading:
  SHUFFLE  -- runes permuted inside each word: word lengths and the monogram law survive,
              positional structure dies.  dBPC must fall to ~0.
  ENGLISH  -- an English source cut into the corpus's own word-length distribution, written
              in rune indices.  This is what a plaintext-shaped stream scores.

Usage: py -3 lane_positional_entropy.py [maxpos]
"""
import collections
import math
import os
import random
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
RUNE_LO, RUNE_HI = 0x16A0, 0x16F1


def load_words(path):
    words, cur = [], []
    for ch in open(path, encoding="utf-8", errors="replace").read():
        o = ord(ch)
        if RUNE_LO <= o < RUNE_HI:
            cur.append(ch)
        else:
            if cur:
                words.append(cur)
                cur = []
    if cur:
        words.append(cur)
    return words


def index(words):
    alpha = sorted({c for w in words for c in w})
    m = {c: i for i, c in enumerate(alpha)}
    return [[m[c] for c in w] for w in words], len(alpha)


def entropy(counts, total):
    return -sum((v / total) * math.log2(v / total) for v in counts.values() if v) if total else 0.0


def profile(words, alph, maxpos=8):
    mono = collections.Counter()
    per = [collections.Counter() for _ in range(maxpos)]
    tots = [0] * maxpos
    for w in words:
        for i, x in enumerate(w):
            mono[x] += 1
            j = min(i, maxpos - 1)
            per[j][x] += 1
            tots[j] += 1
    n = sum(mono.values())
    h_mono = entropy(mono, n)
    h_pos = sum((t / n) * entropy(per[j], t) for j, t in enumerate(tots) if t)
    return h_mono, h_pos, h_mono - h_pos, n, len(words)


def shuffle_within(words, rng):
    out = []
    for w in words:
        s = w[:]
        rng.shuffle(s)
        out.append(s)
    return out


def main():
    maxpos = int(sys.argv[1]) if len(sys.argv) > 1 else 8
    path = os.path.join(HERE, "..", "data", "krisyotam_runes.txt")
    words = load_words(path)
    idx, alph = index(words)
    lens = [len(w) for w in words]
    print(f"words {len(idx)}  runes {sum(lens)}  alphabet {alph}  "
          f"mean word {sum(lens)/len(lens):.2f}  max {max(lens)}", flush=True)
    print(f"{'stream':10s} {'H(mono)':>8} {'H(sym|pos)':>11} {'dBPC':>7} {'n':>7}")
    for name, w in (("LP2", idx),
                    ("SHUFFLE", shuffle_within(idx, random.Random(3301)))):
        hm, hp, d, n, nw = profile(w, alph, maxpos)
        print(f"{name:10s} {hm:8.4f} {hp:11.4f} {d:7.4f} {n:7d}", flush=True)

    # ENGLISH: the repo's plaintext stream cut into these word lengths
    import lane_continuous2 as lc
    eng = lc.english_stream(sum(lens) + 100)
    e, k = [], 0
    for L in lens:
        e.append(eng[k:k + L])
        k += L
    hm, hp, d, n, nw = profile(e, alph, maxpos)
    print(f"{'ENGLISH':10s} {hm:8.4f} {hp:11.4f} {d:7.4f} {n:7d}", flush=True)
    print("\nRead: dBPC is the marginal gain from knowing the position in the word.")
    print("SHUFFLE is the floor (no positional structure); ENGLISH is the plaintext-shaped")
    print("target.  LP2 between them is the only thing this lane needs to answer.")


if __name__ == "__main__":
    main()
