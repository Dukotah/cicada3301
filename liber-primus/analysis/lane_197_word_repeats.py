"""Lane 197 -- does the ciphertext repeat whole words, and does that beat a length-matched null?

Rationale. Lanes 192-194 established that word boundaries are preserved and that the cipher is
position-wise (no word-initial structure, no word-transposition of runes). Those two facts leave two
surviving cipher classes that make opposite predictions about repeated words:

  * position-wise stream (additive keystream from any generator): two occurrences of the same
    plaintext word are enciphered under different keystream, so they almost never come out identical.
    The ciphertext's repeated-word count is that of a random rune stream with the same word lengths.
  * word-level codebook (each plaintext word type maps to a ciphertext word type, read at rune level):
    the same plaintext word yields the SAME ciphertext word every time, so repeated ciphertext words
    track English word repetition -- far above the null.

Counting repeated ciphertext words against a length-matched null therefore separates the two classes
with no key, no scoring model and no language dependence. The corpus's own doublet deficit (lane 189)
already rules out a codebook *with a flat substitution*, so a null here bounds the codebook class
rather than merely failing to find it.

Corpus: data/krisyotam_runes.txt -- '%' separates book pages, '/' ends a line, '-' separates words,
'.' also occurs. Slot 56 (book page 57, PARABLE) is PLAINTEXT and is excluded: it must never enter an
"enciphered" statistic.
"""
import collections
import os
import random
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
LP = os.path.dirname(HERE)
sys.path.insert(0, HERE)

# The 29 Futhorc runes are not the first 29 code points of the Runic block (U+16A0..U+16E1 with
# holes), so take the project's own set and treat every non-rune character as a separator.
from lane_glyph_identity import RUNES  # noqa: E402

N_RUNE = len(RUNES)
_WORD = re.compile("[^" + "".join(re.escape(c) for c in RUNES) + "]+")
PLAINTEXT_SLOT = 56


def words_by_slot(path=None):
    path = path or os.path.join(LP, "data", "krisyotam_runes.txt")
    txt = open(path, encoding="utf-8").read()
    return [_WORD.sub(" ", chunk).split() for chunk in txt.split("%")]


def repeats(ws):
    c = collections.Counter(ws)
    return sum(v - 1 for v in c.values() if v > 1), len(ws), len(c)


def main():
    slots = words_by_slot()
    allw = [w for i, ws in enumerate(slots) if i != PLAINTEXT_SLOT for w in ws]
    n_rep, n, types = repeats(allw)
    print(f"slots {len(slots)}; words {n}; types {types}; mean length {sum(map(len, allw))/n:.2f}"
          f" (slot {PLAINTEXT_SLOT} excluded: it is plaintext)")
    print(f"LP2 repeated-word extra occurrences: {n_rep} ({100.0 * n_rep / n:.3f} %)")

    lens = [len(w) for w in allw]
    sims = []
    for s in range(200):
        r = random.Random(3301 + s)
        sim = ["".join(r.choice(RUNES) for _ in range(L)) for L in lens]
        sims.append(repeats(sim)[0])
    sims.sort()
    med, p95 = sims[len(sims) // 2], sims[int(0.95 * len(sims))]
    rank = sum(1 for v in sims if v < n_rep)
    print(f"null (200 length-matched random-rune corpora): median {med}, p95 {p95}, max {sims[-1]}")
    print(f"LP2 beats {rank}/200 nulls -> p = {(200 - rank) / 200:.4f}")

    rep = [(c, w) for w, c in collections.Counter(allw).most_common() if c > 1]
    print(f"repeated types in LP2: {len(rep)}")
    for c, w in rep[:12]:
        print(f"  {len(w):2d} runes  x{c}  {w}")


if __name__ == "__main__":
    sys.exit(main())
