"""Lane 203 -- is a word-subsequence metric a usable instrument for the `vdelete` class?

Lane 196 measured the production scorer at power **0.000** on the construction where ~18.7 % of the
material is deleted: the decoded text is English with about one letter in five missing, the trigram LM
punishes that, and the drift decoder has no axis for plaintext drift. Upstream's round 48 lists ~18.7 %
deletion among the four mechanisms it cannot distinguish, so an instrument that sees it would be worth
more than another sweep of a class already covered at 1.000.

Before building a decoder for it, the *metric* has to be shown to work, because the metric is the only
part that could be cheap. Word boundaries are preserved by this cipher (lane 192), so under deletion each
surviving ciphertext word is a **subsequence** of its plaintext word: "TH PRMS R SCRD" is "THE PRIMES ARE
SACRED" with letters removed. The question this lane answers, with no decoding anywhere:

    does "is a subsequence of some length-matched English word" separate a deleted English word from a
    random rune word of the same length, and by how much?

If the separation is not large at realistic word lengths, the whole route is dead and no decoder should
be built. If it is large, the route is costed: a beam over (ciphertext position, keystream position, and
whether the plaintext advances) scored by this metric.

Three families are compared at each length: intact English, English with 18.7 % of letters deleted at
random positions, and uniform random runes. The lexicon is the project's own corpora, so frequencies
match what the scorer sees elsewhere.
"""
import os
import random
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
LP = os.path.dirname(HERE)
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(LP, "src"))
sys.path.insert(0, os.path.join(LP, "analysis", "campaign18_skip"))

import skipdecode as sk  # noqa: E402

N = 29
LEX_SOURCES = ["kjv.txt", "keys/mabinogion.txt", "keys/self_reliance.txt"]
MINLEN = 4
MAX_RATIO = 1.35          # a deleted word of length L came from an original of length up to L/0.813
DELETE_FRAC = 0.187
TRIALS = 700


def build_lexicon():
    """English words as rune-index tuples, bucketed by length."""
    seen, by_len = set(), {}
    for rel in LEX_SOURCES:
        p = os.path.join(LP, "data", rel)
        if not os.path.exists(p):
            continue
        for w in re.findall(r"[A-Za-z]+", open(p, encoding="utf-8", errors="ignore").read()):
            w = w.upper()
            if len(w) < MINLEN:
                continue
            idx = tuple(sk.eng_to_idx(w))
            if len(idx) < MINLEN or idx in seen:
                continue
            seen.add(idx)
            by_len.setdefault(len(idx), []).append(idx)
    return seen, by_len


def is_subseq(short, long_):
    it = iter(long_)
    return all(c in it for c in short)


def matched(word, by_len, ratio=MAX_RATIO):
    """Is `word` a subsequence of some lexicon word whose length is consistent with the deletion rate?"""
    lo = len(word)
    hi = int(len(word) * ratio) + 1
    for L in range(lo, hi + 1):
        for cand in by_len.get(L, ()):
            if is_subseq(word, cand):
                return True
    return False


def main():
    seen, by_len = build_lexicon()
    print(f"lexicon {len(seen)} words, lengths {min(by_len)}..{max(by_len)}")
    rng = random.Random(3301)

    lengths = [4, 5, 6, 7, 8]
    pools = {L: by_len.get(L, []) + by_len.get(L + 1, []) for L in lengths}
    print(f"\n{'len':>4} {'intact':>8} {'deleted':>8} {'random':>8} {'sep':>8} (fraction matched, "
          f"{TRIALS} trials each)")
    verdict_rows = []
    for L in lengths:
        pool = [w for w in pools[L] if len(w) == L]
        if len(pool) < 50:
            print(f"{L:>4}  skipped (only {len(pool)} lexicon words)")
            continue
        intact = deleted = rnd = 0
        for _ in range(TRIALS):
            w = list(rng.choice(pool))
            intact += matched(tuple(w), by_len)
            keep = [c for c in w if rng.random() >= DELETE_FRAC]
            if len(keep) >= MINLEN:
                deleted += matched(tuple(keep), by_len)
            rw = tuple(rng.randrange(N) for _ in range(L))
            rnd += matched(rw, by_len)
        i_f, d_f, r_f = intact / TRIALS, deleted / TRIALS, rnd / TRIALS
        sep = d_f - max(r_f, 0.0)
        verdict_rows.append((L, i_f, d_f, r_f, sep))
        print(f"{L:>4} {i_f:8.3f} {d_f:8.3f} {r_f:8.3f} {sep:+8.3f}")

    print("\nreading: 'deleted' must sit far above 'random' for the metric to be an instrument;")
    print("'intact' shows the ceiling. A separation below ~0.15 at the lengths that dominate LP2")
    print("(mean 3.9-4.1 runes) means the route needs a decoder and is not worth building blind.")

    if verdict_rows:
        worst = min(r[4] for r in verdict_rows)
        print(f"\nminimum separation across lengths {lengths}: {worst:+.3f} -> "
              f"{'usable' if worst > 0.15 else 'NOT usable as a standalone statistic'}")


if __name__ == "__main__":
    sys.exit(main())
