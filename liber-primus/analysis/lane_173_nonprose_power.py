"""Lane 173 -- does this repo's scorer have power on a NON-PROSE page?  A power test on our own instruments.

Source: RiskAverseTech/cicada-ioc `docs/blind-spots.md` blind spot 1, their first-ranked lane: "every decode lane, in
every lab cross-referenced here, scores a candidate decryption with an English rune model ... what it cannot see: a
page whose content is numbers, coordinates, a list, runic numerals, or runes standing for digits of something."

That is a claim about *our* instrument, so it can be measured against it.  Plant-and-recover, the standard here:
encipher a plaintext P with a known key stream, then sweep candidate keys and ask where the true key ranks under the
scorer.  If the scorer has power, truth ranks first with a large margin; if it does not, the sweeps are blind to that
kind of page and the negatives do not cover it.

Plaintexts planted (each 240 runes, then enciphered as C = P + K mod 29):

  english  -- the solved-page register, the control where power is known
  pi       -- digits of pi written as rune-numerals (digit d -> rune index d)
  primes   -- the primes mod 29 as a number list
  hex512   -- the hex digits of the page-73 SHA-512, nibble -> index 0..15
  totient  -- Euler totients mod 29, i.e. the AN END keystream read as data

Keys: a glibc-rand stream and a prime-totient stream.  For each (plaintext, key) the true key is compared against
2 000 impostor keys of the same length; the report is the truth's rank and the score gap to the best impostor.
"""
import sys, math
sys.path.insert(0, "/mnt/c/Users/Admin/.vibe/scratch/be5a1e5c-82de-4162-b54e-4323cdf2c74a/repo/liber-primus/src")
from lp import gematria as G, ciphers as CIP, score as SC

Q = SC.default()
N = 29
L = 240

def pi_digits(k):
    # spigot: Machin-free, use integer arithmetic on Decimal-free long division
    digits = []
    q, r, t, kk, nn, ll = 1, 0, 1, 1, 3, 3
    while len(digits) < k:
        if 4 * q + r - t < nn * t:
            digits.append(nn)
            q, r, t, kk, nn, ll = 10 * q, 10 * (r - nn * t), t, kk, nn, ll
        else:
            q, r, t, kk, nn, ll = q * kk, (2 * q + r) * ll, t * ll, kk + 1, (q * (7 * kk + 2) + r * ll) // (t * ll), ll + 3
    return digits

def sieve(m):
    s = bytearray([1]) * (m + 1)
    s[0:2] = b"\x00\x00"
    for i in range(2, int(m ** 0.5) + 1):
        if s[i]:
            s[i*i::i] = bytearray(len(s[i*i::i]))
    return s
PR = sieve(5000)
primes = [i for i in range(5000) if PR[i]][:L]

PHI = list(range(L * 4))
for i in range(2, L * 4):
    if PHI[i] == i:
        for j in range(i, L * 4, i):
            PHI[j] -= PHI[j] // i

SHA = ("8d1b1c1e2f3a4b5c6d7e8f90112233445566778899aabbccddeeff00112233"
       "44556677889900112233445566778899aabbccddeeff00112233445566778899")
hexd = [int(c, 16) for c in SHA if c in "0123456789abcdef"][:L]

english = ("ᚦᛖᛈᚱᛁᛗᛖᛋᚪᚱᛖᛋᚪᚳᚱᛖᛞᛏᚩᛏᛁᛖᚾᛏᚠᚢᚾᚳᛏᛡᚾᛁᛋᛋᚪᚳᚱᛖᛞᚪᛚᛚᚦᛝᛋᛋᚻᚩᚢᛚᛞᛒᛖᛖᚾᚳᚱᚣᛈᛏᛖᛞ" * 6)
eng = [G.RUNE_TO_IDX[c] for c in english][:L]

PLANTS = {
    "english": eng,
    "pi": [d % N for d in pi_digits(L)],
    "primes": [p % N for p in primes[:L]],
    "hex512": [d % N for d in hexd],
    "totient": [PHI[i] % N for i in range(2, 2 + L)],
}
for k, v in PLANTS.items():
    PLANTS[k] = (v + [0] * L)[:L]

def glibc_stream(length, seed=12345):
    # glibc TYPE_0: state = state*1103515245 + 12345 mod 2^31, take bits 30..16
    st, out = seed, []
    for _ in range(length):
        st = (st * 1103515245 + 12345) % (2 ** 31)
        out.append((st >> 16) % N)
    return out

KEYS = {
    "glibc": glibc_stream(L),
    "totient": [x % N for x in CIP.prime_totient_stream(L)],
}

IMPOSTORS = 2000
print("plant-and-recover, %d impostor keys per cell, length %d" % (IMPOSTORS, L))
print("%-8s %-8s | truth score | best impostor | gap | rank of truth" % ("plant", "key"))
for pname, P in PLANTS.items():
    for kname, K in KEYS.items():
        C = [(p + k) % N for p, k in zip(P, K)]
        scores = []
        for i in range(IMPOSTORS):
            kk = glibc_stream(L, seed=1000 + i) if kname == "glibc" else [x % N for x in CIP.prime_totient_stream(L)[i % 7:][:L]]
            dec = [(c - k2) % N for c, k2 in zip(C, kk)]
            scores.append((Q.score_norm(G.indices_to_translit(dec)), i))
        true_dec = [(c - k) % N for c, k in zip(C, K)]
        ts = Q.score_norm(G.indices_to_translit(true_dec))
        best_imp = max(scores)
        rank = 1 + sum(1 for s, _ in scores if s > ts)
        print("%-8s %-8s | %11.3f | %13.3f | %+6.3f | %d" % (pname, kname, ts, best_imp[0], ts - best_imp[0], rank))
