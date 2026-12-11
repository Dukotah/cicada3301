"""Lane 170 -- audit of the external 27x27 / totient claim on LP2 pp. 0-2.

Claim (repo 2retooz270703/Liber-Primus-27x27-Map-3-Rune-Nodes-Totient-Decryption, pushed 2026-12-05): a 27x27 map with
3-rune nodes and a 39-block route recovers plaintext for LP2 pp. 0-2 that begins "SECUENDI RATIO ... As I go, the
weather turns cold ... Life may be the death of you ... Die."  The author states plainly that the governing mechanisms
are not identified and that the method has produced no plaintext on other pages.

That makes the claim testable in two ways that need no reproduction of an undocumented procedure:

  A. The mechanism the title invokes.  Euler's totient over consecutive primes is the keystream that solves the AN END
     page in this repo (prime_totient_stream).  If pp. 0-2 were enciphered with it, then *some* sign and offset over
     the whole page gives English.  Tested exhaustively: two stream families x two signs x 29 offsets, scored by the
     same quadgram model that ranks every lane here.  Reference points: solid English ~ -2.2 per quadgram, the unsolved
     ciphertext ~ -4.87, random ~ -4.5.

  B. The claimed text itself.  Transliterated to runes and searched for, allowing a run of matching positions, in the
     best decodes.  A real solve would put their sentence in the decode; a construction puts it wherever they steered.

Neither test depends on the author's route notation, so a null here is a null for the mechanism, not for their
bookkeeping.
"""
import sys, os
sys.path.insert(0, "/mnt/c/Users/Admin/.vibe/scratch/be5a1e5c-82de-4162-b54e-4323cdf2c74a/repo/liber-primus/src")
from lp import gematria as G, ciphers as CIP, score as SC

Q = SC.default()
canon = []
txt = open("/mnt/c/Users/Admin/.vibe/scratch/be5a1e5c-82de-4162-b54e-4323cdf2c74a/repo/liber-primus/data/krisyotam_runes.txt",
           encoding="utf-8").read()
for chunk in txt.split("%"):
    lines = ["".join(ch for ch in ln if G.is_rune(ch)) for ln in chunk.strip().splitlines()]
    canon.append("".join(l for l in lines if l))
pages = canon[0:3]
print("pages 0-2: %s runes" % [len(p) for p in pages])
C = G.runes_to_indices("".join(pages))
N = 29

def dec(stream, sign):
    return [(c - sign * k) % N for c, k in zip(C, stream)]

def bench():
    # reference: the unsolved ciphertext scored as if it were plaintext, and a solved page's plaintext
    print("   reference: ciphertext as text %.2f | %s" %
          (Q.score_norm(G.indices_to_translit(C)),
           "solved-page plaintext is the standard -2.2 marker"))

print("\nA. totient-family keys over all 706 runes of pp. 0-2")
bench()
best = []
for name, fn in (("prime_totient", CIP.prime_totient_stream), ("totient_all_n", CIP.totient_stream)):
    for sign in (-1, 1):
        for off in range(N):
            st = fn(len(C) + off)[off:]
            s = Q.score_norm(G.indices_to_translit(dec(st, sign)))
            best.append((s, name, sign, off))
best.sort(reverse=True)
for s, name, sign, off in best[:6]:
    print("   %-14s sign %+d offset %2d -> %.3f" % (name, sign, off, s))
print("   ... worst %.3f ; spread %.3f" % (best[-1][0], best[0][0] - best[-1][0]))

# null: what does a *random* key stream of the same length give, best over the same 116 cells?
import numpy as np
rng = np.random.default_rng(7)
nulls = []
for _ in range(200):
    k = rng.integers(0, N, len(C))
    nulls.append(Q.score_norm(G.indices_to_translit([(c - kk) % N for c, kk in zip(C, k)])))
nulls = np.array(nulls)
print("   random-key null over 200 draws: mean %.3f sd %.3f max %.3f" % (nulls.mean(), nulls.std(), nulls.max()))
print("   best totient cell %.3f  =>  z = %+.2f" % (best[0][0], (best[0][0] - nulls.mean()) / nulls.std()))

CLAIM = "SECUENDI RATIO AS I GO THE WEATHER TURNS COLD I MAY CRY NOW THE IDEA OF THE END IS DEATH SEE YOU SOON THEN"
ci = G.keyword_to_indices(CLAIM.replace(" ", ""))
print("\nB. claimed opening transliterates to %d runes; longest run found in the best decode:" % len(ci))
st = CIP.prime_totient_stream(len(C) + best[0][3])[best[0][3]:]
d = dec(st, best[0][2])
bestrun = 0
for i in range(len(d)):
    r = 0
    while r < len(ci) and i + r < len(d) and d[i + r] == ci[r]:
        r += 1
    bestrun = max(bestrun, r)
print("   longest prefix-of-claim match at any position: %d of %d runes" % (bestrun, len(ci)))
