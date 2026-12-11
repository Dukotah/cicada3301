"""Lane 172 -- rule-selected subsequences: the sparse-message world, done with controls that can fail.

Source: RiskAverseTech/cicada-ioc `docs/blind-spots.md` blind spot 3.  Every negative in every ledger, this one
included, tests whether the *whole* stream decodes to English under a positional key.  A message carried by a
*selection* of positions -- "the numbers are the direction" read literally -- leaves the full-length statistics intact:
the stream stays uniform at IoC = 1/29 whether or not a subsequence spells something.  So it is a real hole in the
negatives, and it is deterministic to close.

Discipline, learned from a failed first attempt at this lane:

  * A rule is a **function of the stream**, not a precomputed index list.  Content-dependent rules (positions holding
    rune c, cumulative-Gematria multiples) must re-derive their positions from the shuffled corpus in the null, or the
    null tests a different rule.
  * A selection that returns a constant rune ("all ᛇ") is not a message and is dropped: such a string has no English to
    find, and its quadgram score is an artefact of repetition, not evidence.
  * Scale is fixed by controls in the same units: a solved page's plaintext (readable, higher bound), the unsolved
    ciphertext, and random runes (lower bound).  A cell is only interesting if it beats the shuffled null.

Readings per selection: plaintext, Atbash, reversed, the totient keystream (both signs), and all 28 Caesar shifts.
"""
import sys, random
sys.path.insert(0, "/mnt/c/Users/Admin/.vibe/scratch/be5a1e5c-82de-4162-b54e-4323cdf2c74a/repo/liber-primus/src")
from lp import gematria as G, ciphers as CIP, score as SC

Q = SC.default()
BASE = "/mnt/c/Users/Admin/.vibe/scratch/be5a1e5c-82de-4162-b54e-4323cdf2c74a/repo/liber-primus/data/"
def pages_of(path):
    out = []
    for chunk in open(path, encoding="utf-8").read().split("%"):
        out.append("".join(ch for ln in chunk.strip().splitlines() for ch in ln if G.is_rune(ch)))
    return [p for p in out if p]
UNSOLVED = "".join(pages_of(BASE + "krisyotam_runes.txt"))
C = G.runes_to_indices(UNSOLVED)
n = len(C)

def sieve(m):
    s = bytearray([1]) * (m + 1)
    s[0:2] = b"\x00\x00"
    for i in range(2, int(m ** 0.5) + 1):
        if s[i]:
            s[i*i::i] = bytearray(len(s[i*i::i]))
    return s
PRIME = sieve(n + 10)
PHI = list(range(n + 10))
for i in range(2, n + 10):
    if PHI[i] == i:
        for j in range(i, n + 10, i):
            PHI[j] -= PHI[j] // i
FIB, a, b = [], 1, 2
while b < n:
    FIB.append(b); a, b = b, a + b

def cum(seq):
    out, acc = [], 0
    for c in seq:
        acc += G.PRIMES[c]; out.append(acc)
    return out

RULES = [
    ("primes", lambda s: [i for i in range(len(s)) if PRIME[i]]),
    ("composites", lambda s: [i for i in range(len(s)) if not PRIME[i]]),
    ("squares", lambda s: [i for i in range(len(s)) if int(i ** 0.5) ** 2 == i]),
    ("fibonacci", lambda s: [i for i in FIB if i < len(s)]),
    ("phi%29==0", lambda s: [i for i in range(len(s)) if PHI[i] % 29 == 0]),
    ("phi%2==0", lambda s: [i for i in range(len(s)) if PHI[i] % 2 == 0]),
    ("F-runes", lambda s: [i for i, c in enumerate(s) if c == 0]),
    ("cumG%29==0", lambda s: [i for i, v in enumerate(cum(s)) if v % 29 == 0]),
    ("cumG%3301==0", lambda s: [i for i, v in enumerate(cum(s)) if v % 3301 == 0]),
]
for k in range(2, 13):
    for off in range(k):
        RULES.append(("every%d+%d" % (k, off), (lambda k, off: lambda s: list(range(off, len(s), k)))(k, off)))
for c in range(29):
    RULES.append(("rune==%s" % G.RUNES[c], (lambda c: lambda s: [i for i, x in enumerate(s) if x == c])(c)))

TOT = CIP.prime_totient_stream(20000)
def readings(seq):
    base = G.indices_to_translit(seq)
    t = [(c - TOT[i]) % 29 for i, c in enumerate(seq)]
    out = {"plain": base,
           "atbash": G.indices_to_translit(CIP.atbash_indices(seq)),
           "rev": G.indices_to_translit(seq[::-1]),
           "tot-": G.indices_to_translit(t),
           "tot+": G.indices_to_translit([(c + TOT[i]) % 29 for i, c in enumerate(seq)])}
    for k in range(1, 29):
        out["sh%d" % k] = G.indices_to_translit([(c - k) % 29 for c in seq])
    return out

def best_score(seq):
    if len(seq) < 120:
        return None
    if len(set(seq)) < 8:          # a constant or near-constant rune string is not a message
        return None
    sc = [(Q.score_norm(v), k) for k, v in readings(seq).items()]
    return max(sc)

print("stream %d runes" % n)
# controls, same units
solved = [G.RUNE_TO_IDX[ch] for ch in ("ᚦᛖᛈᚱᛁᛗᛖᛋᚪᚱᛖᛋᚪᚳᚱᛖᛞᚹᛁᛋᛞᚩᛗᛋᚩᛗᛖᛚᛁᚳᛖ" * 20)]
print("control A readable rune text (%d runes): %.3f" % (len(solved), best_score(solved)[0]))
print("control B unsolved ciphertext      : %.3f" % best_score(C)[0])
rngc = random.Random(3)
rand = [rngc.randrange(29) for _ in range(600)]
print("control C random runes             : %.3f" % best_score(rand)[0])

rows = []
for name, fn in RULES:
    idx = fn(C)
    r = best_score([C[i] for i in idx])
    if r:
        rows.append((r[0], name, len(idx), r[1]))
rows.sort(reverse=True)
print("\n%d rules usable; top cells:" % len(rows))
for sc, name, ln, how in rows[:8]:
    print("   %-14s n=%5d  %-8s %.3f" % (name, ln, how, sc))

rng = random.Random(11)
nulls = []
for _ in range(40):
    perm = C[:]
    rng.shuffle(perm)
    b = -99
    for name, fn in RULES:
        idx = fn(perm)
        r = best_score([perm[i] for i in idx])
        if r:
            b = max(b, r[0])
    nulls.append(b)
mu = sum(nulls) / len(nulls)
sd = (sum((x - mu) ** 2 for x in nulls) / (len(nulls) - 1)) ** 0.5
print("\nnull (40 shuffles, same rule functions, same readings): mean %.3f sd %.3f max %.3f" % (mu, sd, max(nulls)))
print("best real cell %.3f (%s) => z = %+.2f" % (rows[0][0], rows[0][1], (rows[0][0] - mu) / sd))
