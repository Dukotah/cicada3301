"""Lane 171 -- value arithmetic on the Gematria primes as the combine operation.  Can it be a cipher at all?

Source: RiskAverseTech/cicada-ioc `docs/blind-spots.md` (2026-10-29), blind spot 2 -- every lane in every public lab
adds or subtracts rune *indices* mod 29, while the Gematria Primus is a table of primes, so a cipher whose arithmetic
is on the values is invisible to all the ledgers.  Their recommended fix is "value-arithmetic combine operations as a
small family (a handful of reductions and back-maps)".

A combine f(P, K) is a cipher only if for every fixed key rune K the map P -> C is a bijection on the 29 runes.
Otherwise two plaintext runes give the same ciphertext rune under the same key, the author could not have written the
text, and no decode is well defined.  So the family is settled before it is swept: build the 29x29 table for each
reduction and back-map and count the columns that are permutations.

The structural reason is one line: the 29 primes run 2..109 and are **not distinct mod 29** (2 and 31, 3 and 61, ...),
so p_i + p_j mod 29 = p_i' + p_j mod 29 whenever p_i = p_i' (mod 29), for *every* key.  The measurement below is that
statement, per family.
"""
import sys
sys.path.insert(0, "/mnt/c/Users/Admin/.vibe/scratch/be5a1e5c-82de-4162-b54e-4323cdf2c74a/repo/liber-primus/src")
from lp import gematria as G

P = G.PRIMES
RUNES = G.RUNES
N = 29
print("primes: %s" % P)
res = [p % 29 for p in P]
print("residues mod 29: %s" % res)
print("distinct residues: %d of 29 -> collisions: %s"
      % (len(set(res)), [(RUNES[i], RUNES[j], P[i], P[j]) for i in range(N) for j in range(i + 1, N) if res[i] == res[j]]))

def back_index(r):
    return r % N

def back_nearest(r):
    return min(range(N), key=lambda i: (abs(P[i] - r), i))

def back_ceiling(r):
    return min(range(N), key=lambda i: (P[i] < r, P[i] - r, i))

def back_floor(r):
    return min(range(N), key=lambda i: (P[i] > r, r - P[i], i))

print("\n%-5s %-8s %-2s | permutation columns / 29 | verdict" % ("M", "back", "op"))
valid = []
for M in (29, 1033, 3301):
    for bname, bfn in (("idx", back_index), ("nearest", back_nearest),
                       ("ceil", back_ceiling), ("floor", back_floor)):
        for op in ("+", "-"):
            tab = [[0] * N for _ in range(N)]
            for p in range(N):
                for k in range(N):
                    v = P[p] + P[k] if op == "+" else P[p] - P[k]
                    tab[p][k] = bfn(v % M)
            cols = sum(1 for k in range(N) if len(set(tab[p][k] for p in range(N))) == N)
            if cols == N:
                valid.append((M, bname, op))
            print("%-5d %-8s %-2s | %2d | %s" % (M, bname, op, cols,
                  "QUASIGROUP" if cols == N else "not injective"))

print("\n%d of 24 families are injective in P for every key rune." % len(valid))
print("A value sum spans 4..218, so any 'value -> rune' back-map is 215 -> 29 by construction; the only injective")
print("reading passes through mod 29 on the *primes*, which collides on 2/31, 3/61, 7/73, ... -- i.e. either the")
print("combine is not injective, or it is index arithmetic already covered by every ledger.")
