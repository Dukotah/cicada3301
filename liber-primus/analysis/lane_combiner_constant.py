"""L2 on the corpus: the combiner constant is a redundancy, not a parameter.

Invariants.lean proves `diff_shift_invariant` (adding a constant to both key symbols leaves
their difference unchanged) and, exhaustively over Q29, `skipVal_shift_29` (the skip
predicate of the keyskip construction is invariant under shifting the whole key by m mod 29).

This script is the same statement measured on real data, with controls, because the Lean
version is over an abstract stream and the ledger's claim is about a 244-decode sweep that
was actually run.

Model.  The skip predicate upstream's decoder uses reads only (C, K):

    skipVal(C[i], K[j+step], K[j]) = (C[i] - K[j+step] + K[j]) mod 29  ==  C[i-1]

The plaintext never enters, so the value at every (i, j, step) cell is fixed by the key
stream alone.  Claim: shifting the whole key stream by a constant m leaves every cell of the
grid unchanged, for every m in 0..28.  Consequence: a sweep over the combiner constant
(`analysis/insertion_model.py` runs m = 1..28, 244 decodes) tests one hypothesis 29 times.

Controls, because "everything coincides" is what a broken comparator also reports:
  * shift only the *next* key symbol -> the grid must change;
  * shift the two factors by *different* amounts (+7 and +3) -> the grid must change;
  * shift by j % 3, i.e. a key-index-dependent shift -> the grid must change;
  * the shift must be non-trivial: report how many non-empty cells / legal-skip cells the
    baseline grid has, so the comparison is not 0 == 0 everywhere.

One earlier version of control B shifted both factors by the same m * (j % 2), which cannot
change anything -- a common shift cancels whatever its source.  That is the same
cancellation this lane is about, appearing inside its own control.

Usage: py -3 lane_combiner_constant.py [n_positions]
"""
import os
import random
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import lane_continuous2 as lc  # noqa: E402

N = 29
STEPS = (1, 2)


def skip_eq(ci, k_next, k_cur, cprev):
    """The decoder's skip predicate, exactly as the encoders compute it."""
    return (ci - k_next + k_cur) % N == cprev


def grid(C, K, shift_next, shift_cur):
    """Boolean grid over (i, j, step).  shift_* are functions of (j) -> integer."""
    out = {}
    for i in range(2, len(C)):
        ci, cprev = C[i], C[i - 1]
        for j in range(len(K) - max(STEPS)):
            for step in STEPS:
                out[(i, j, step)] = skip_eq(ci, K[j + step] + shift_next(j),
                                            K[j] + shift_cur(j), cprev)
    return out


def main():
    n = int(sys.argv[1]) if len(sys.argv) > 1 else 2000
    pages = lc.pages_unsolved()
    stream = [r for pg in pages for r in pg][:n]
    if len(stream) < n:
        raise SystemExit(f"corpus too short: got {len(stream)}")
    rng = random.Random(0)
    K = [rng.randrange(N) for _ in range(n + 4)]
    C = stream                       # real runes as the ciphertext stream

    base = grid(C, K, lambda j: 0, lambda j: 0)
    nonempty = sum(1 for v in base.values() if v)
    print(f"positions {n}, key cells {len(base)}, legal-skip cells {nonempty} "
          f"({nonempty / len(base):.4f})")

    zero = lambda j: 0                                    # noqa: E731
    worst = 0
    for m in range(1, N):
        g = grid(C, K, (lambda m: lambda j: m)(m), (lambda m: lambda j: m)(m))
        diff = sum(1 for k in base if base[k] != g[k])
        worst = max(worst, diff)
        print(f"  m={m:2d}  differing cells {diff}")

    print(f"\nconsistent shift: worst {worst} differing cells out of {len(base)}")

    # controls
    c1 = grid(C, K, (lambda j: 7), zero)
    d1 = sum(1 for k in base if base[k] != c1[k])
    # a shift that differs between the two factors cannot cancel, so it must move the grid
    c2 = grid(C, K, (lambda j: 7), (lambda j: 3))
    d2 = sum(1 for k in base if base[k] != c2[k])
    # a shift that depends on the key index is also not a constant, so it must move it too
    c3 = grid(C, K, (lambda j: j % 3), zero)
    d3 = sum(1 for k in base if base[k] != c3[k])
    print(f"control A (shift only the next symbol): {d1} differing cells")
    print(f"control B (next +7, cur +3: different amounts): {d2} differing cells")
    print(f"control C (shift depends on key index): {d3} differing cells")

    ok = worst == 0 and d1 > 0 and d2 > 0 and d3 > 0 and nonempty > 0
    print("\nVERDICT:", "invariant confirmed, controls fire" if ok
          else "FAILED -- see controls above")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
