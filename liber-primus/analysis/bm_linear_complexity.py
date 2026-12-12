"""§5 of the external audit, answered with a number: is the printed stream an LFSR output?

Berlekamp-Massey over GF(29) gives the linear complexity of a prefix: the length of the
shortest linear recurrence reproducing it.  For a random stream it is ~n/2; a short
recurrence (LFSR of degree d << n/2) would be a structural find and would make SageMath's
lfsr module the right next instrument.

Three streams of the same length, same alphabet:
  LP2        -- the printed corpus
  SHUFFLED   -- the same symbols, order destroyed (the null)
  ENGLISH    -- the plaintext register, transliterated to rune indices

What a null here does NOT mean: the ciphertext is plaintext + keystream, and English is not
linear, so an LFSR keystream would not make the ciphertext an LFSR output.  This test
excludes "the printed stream itself is an LFSR", nothing more.  That limit is the reason the
result is reported next to the null rather than as an exclusion of generator families.
"""
import random
import sys
import time

N = 29


def bm(seq):
    """Berlekamp-Massey over GF(p). Returns linear complexity and the shortest recurrence."""
    C = [1]
    B = [1]
    L = 0
    m = 1
    b = 1
    for n in range(len(seq)):
        d = seq[n] % N
        for i in range(1, min(L, len(C) - 1) + 1):
            d = (d + C[i] * seq[n - i]) % N
        if d == 0:
            m += 1
            continue
        coef = d * pow(b, N - 2, N) % N
        T = C[:]                       # B must keep the OLD C; taking the new one is the bug
        if len(C) < len(B) + m:
            C = C + [0] * (len(B) + m - len(C))
        for i in range(len(B)):
            C[i + m] = (C[i + m] - coef * B[i]) % N
        if 2 * L <= n:
            L = n + 1 - L
            B = T
            b = d
            m = 1
        else:
            m += 1
    return L


def main():
    import lane_continuous2 as lc
    n = int(sys.argv[1]) if len(sys.argv) > 1 else 3000
    pages = lc.pages_unsolved()
    C = [x for pg in pages for x in pg]
    lp2 = C[:n]
    sh = lp2[:]
    random.Random(3301).shuffle(sh)
    eng = lc.english_stream(n)
    print(f"n = {n}  (random expectation n/2 = {n/2:.0f})")
    for name, s in (("LP2", lp2), ("SHUFFLED", sh), ("ENGLISH", eng)):
        t0 = time.time()
        print(f"  {name:9s} linear complexity {bm(s):5d}   "
              f"ratio {bm(s)/n:.3f}   {time.time()-t0:.1f}s", flush=True)


if __name__ == "__main__":
    main()
