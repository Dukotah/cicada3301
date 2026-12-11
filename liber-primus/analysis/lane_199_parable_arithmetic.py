"""Lane 199 -- the PARABLE's line-sum arithmetic as a calibrated probe, applied to the unsolved pages.

The one page of LP2 that is PLAINTEXT (slot 56, book page 57, the instar-emergence parable) has a
fan-known arithmetic property: the three sentences' Gematria-Primus sums are 1259, 1031 and 1229, and
their product 1259 x 1031 x 1229 = 1 595 277 641 is prime, as is its decimal reversal.

That is a *calibration target*, and the first job here is to hit it from the corpus file alone. Any
instrument that computes rune sums must reproduce all four numbers, or its mapping/segmentation is
wrong. The first attempt at this failed for an instructive reason: the transcribed printed lines break
mid-word (page 57 reads "...-ᛏ / ᚢᚾᚾᛖᛚᛝ-..."), so line sums are an artefact of the page layout.
Sentences are the unit the arithmetic is about.

With the instrument calibrated, the same counter is pointed at the 55 enciphered pages. Sentence sums
are still meaningful there, because under an additive keystream

    sum(sentence of C) = sum(sentence of P) + sum(sentence of K)   (mod 29),

and in the unrestricted sense any *structural* regularity in the sums (all-prime, divisibility, digit
patterns) would be a property of the keystream rather than of the plaintext.

Honest note on multiplicity, recorded before the numbers: the fan claim was found by searching, so any
"coincidence rate" measured on the plaintext page is a post-hoc statistic. The only correction applied
here is the null distribution for the statistic actually measured on the unsolved pages.
"""
import collections
import os
import random
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
LP = os.path.dirname(HERE)
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(LP, "src"))

from lp.gematria import GEMATRIA  # noqa: E402

RUNE_PRIME = {row[1]: int(row[3]) for row in GEMATRIA}
PLAINTEXT_SLOT = 56
CORPUS = os.path.join(LP, "data", "krisyotam_runes.txt")


def is_prime(n):
    """Deterministic Miller-Rabin for n < 3.3e24, which covers every sum and product here."""
    if n < 2:
        return False
    for p in (2, 3, 5, 7, 11, 13, 17, 19, 23, 29, 31, 37):
        if n % p == 0:
            return n == p
    d, s = n - 1, 0
    while d % 2 == 0:
        d //= 2
        s += 1
    for a in (2, 3, 5, 7, 11, 13, 17, 19, 23, 29, 31, 37, 41):
        x = pow(a, d, n)
        if x in (1, n - 1):
            continue
        for _ in range(s - 1):
            x = x * x % n
            if x == n - 1:
                break
        else:
            return False
    return True


def prod(xs):
    p = 1
    for x in xs:
        p *= x
    return p


def sentence_groups(chunk):
    """Rune-only sentences: split on '.', which is the corpus's punctuation.

    Printed lines cannot be used -- they break mid-word on this very page.
    """
    flat = chunk.replace("\n", "").replace("/", "")
    out = []
    for part in flat.split("."):
        x = "".join(c for c in part if c in RUNE_PRIME)
        if x:
            out.append(x)
    return out


def sums_of(chunk):
    return [sum(RUNE_PRIME[c] for c in g) for g in sentence_groups(chunk)]


def main():
    chunks = open(CORPUS, encoding="utf-8").read().split("%")
    print(f"pages {len(chunks)}")

    # ---- calibration on the plaintext page ----
    all_sums = sums_of(chunks[PLAINTEXT_SLOT])
    label, body = all_sums[0], all_sums[1:]
    print(f"\npage 57 sentence sums: {all_sums}  (first group is the label 'PARABLE' = {label})")
    if len(body) == 3:
        P = prod(body)
        rev = int(str(P)[::-1])
        # The product of three primes is composite by construction, so the claim to check is the
        # one the fans actually make: the sums are 1259/1031/1229 and the REVERSAL is prime.
        cal = body == [1259, 1031, 1229] and P == 1595277641 and is_prime(rev)
        print(f"  product {P} (composite by construction: {is_prime(P)}), "
              f"reversal {rev} prime: {is_prime(rev)}")
        print(f"  each sum prime: {[is_prime(x) for x in body]}")
        print(f"  CALIBRATION to 1259 x 1031 x 1229 = 1595277641 with prime reversal: "
              f"{'PASS' if cal else 'FAIL'}")
        import math
        p_all = 1.0
        for x in body:
            p_all *= 1.0 / math.log(x)
        print(f"  chance that three natural-prose sentence sums are all prime, this size: "
              f"~{p_all:.4f} (1 in {1 / p_all:.0f})")
    else:
        print("  unexpected sentence count; calibration not applicable")

    # ---- the enciphered pages ----
    rows = []
    for i in range(PLAINTEXT_SLOT):
        s = sums_of(chunks[i])
        if len(s) >= 2:
            rows.append((i, len(s), sum(is_prime(x) for x in s), s))
    allprime = [r[0] for r in rows if r[2] == r[1]]
    atleast2 = [r[0] for r in rows if r[2] >= 2]
    print(f"\nenciphered pages {len(rows)}")
    print(f"  every sentence sum prime: {len(allprime)} -> {allprime}")
    print(f"  at least two prime      : {len(atleast2)} -> {atleast2}")
    dist = collections.Counter(r[2] for r in rows if r[1] >= 3)
    print(f"  #prime-sums distribution (pages with >=3 sentences): {dict(sorted(dist.items()))}"
          f"  n={sum(dist.values())}")

    # ---- null: shuffle runes inside each page, preserving the per-sentence lengths ----
    def null_count(seed):
        r = random.Random(seed)
        n = 0
        for i in range(PLAINTEXT_SLOT):
            groups = sentence_groups(chunks[i])
            if len(groups) < 2:
                continue
            pool = list("".join(groups))
            r.shuffle(pool)
            k, ss = 0, []
            for g in groups:
                ss.append(sum(RUNE_PRIME[c] for c in pool[k:k + len(g)]))
                k += len(g)
            if all(is_prime(x) for x in ss):
                n += 1
        return n

    sims = sorted(null_count(7000 + s) for s in range(200))
    obs, rank = len(allprime), 0
    rank = sum(1 for v in sims if v < obs)
    print(f"\nnull over 200 within-page rune shuffles: median {sims[100]}, p95 {sims[190]}, "
          f"max {sims[-1]}")
    print(f"observed {obs} all-prime pages -> p = {(200 - rank) / 200:.3f}")

    print(f"\n{'page':>4} {'sentences':>9} {'#prime':>6}  sums")
    for i, n, np_, s in rows:
        print(f"{i:>4} {n:>9} {np_:>6}  {s}")


if __name__ == "__main__":
    sys.exit(main())
