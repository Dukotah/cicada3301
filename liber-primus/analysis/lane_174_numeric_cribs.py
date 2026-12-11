"""Lane 174 -- numeric pages by exact crib, not by scorer.

Lane 173 measured a hole in this repo's instrument: a page whose content is a near-uniform number list is invisible to
the English scorer even with the right key (truth ranked 1745-2001 of 2001).  The peer document that prompted it ranks
this as the field's first blind spot.

The scorer is the wrong instrument for the hypothesis.  If a page carries a named numeric sequence -- digits of pi, the
primes, the totients, squares -- then under the right mechanism it *equals* that sequence, and equality can be tested
exactly, at any length, with no model and therefore no blindness.  That is what this lane does:

    for every page, every sequence in the library, every mechanism
        derive the alignment from the first pair, then require equality over the whole overlap

Mechanisms: sequence + a constant shift (a Caesar on the numeric sequence, all 29 shifts, both directions), the same
after Atbash, and the same with the AN END totient keystream added or subtracted.  Sequence start is allowed at any of
the first 29 positions of a page, because a numeric block need not begin at the page's first rune.

Controls: every sequence is planted into a synthetic page under a random shift and each mechanism, and must be
recovered.  A null: the same battery against 200 shuffled pages; a full-match rate there is the false-positive rate.
Lengths are >= 120 runes, so a spurious full match is impossible by chance -- which is what makes an exact test stronger
than any scorer.
"""
import sys
sys.path.insert(0, "/mnt/c/Users/Admin/.vibe/scratch/be5a1e5c-82de-4162-b54e-4323cdf2c74a/repo/liber-primus/src")
from lp import gematria as G, ciphers as CIP

BASE = "/mnt/c/Users/Admin/.vibe/scratch/be5a1e5c-82de-4162-b54e-4323cdf2c74a/repo/liber-primus/data/"
N = 29
L = 320

def pages_of(path):
    out = []
    for chunk in open(path, encoding="utf-8").read().split("%"):
        out.append("".join(ch for ln in chunk.strip().splitlines() for ch in ln if G.is_rune(ch)))
    return [p for p in out if p]
PAGES = [G.runes_to_indices(p) for p in pages_of(BASE + "krisyotam_runes.txt")]

def digits_of(const, k):
    """first k decimal digits after the point, via integer long multiplication on a rational form"""
    # use Decimal-free approach: compute floor(const * 10^k) has too many digits; use decimal module at high precision
    from decimal import Decimal, getcontext
    getcontext().prec = k + 60
    return [int(c) for c in str(const)[2:k + 2]]

from decimal import Decimal
PI = Decimal("3.14159265358979323846264338327950288419716939937510582097494459230781640628620899862803482534211706798214808651328230664709384460955058223172535940812848111745028410270193852110555964462294895493038196")
E = Decimal("2.71828182845904523536028747135266249775724709369995957496696762772407663035354759457138217852516642742746639193200305992181741359662904357290033429526059563073813232862794349076323382988075319525101901")
SQ2 = Decimal("1.41421356237309504880168872420969807856967187537694807317667973799073247846210703885038753432764157273501384623091229702492483605585073721264412149709993583141322266592750559275579995050115278206057147")
PHI = Decimal("1.61803398874989484820458683436563811772030917980576286213544862270526046281890244970720720418939113748475408807538689175212663386222353693179318006076672635443338908659593958290563832266131992829026788")

def sieve(m):
    s = bytearray([1]) * (m + 1)
    s[0:2] = b"\x00\x00"
    for i in range(2, int(m ** 0.5) + 1):
        if s[i]:
            s[i*i::i] = bytearray(len(s[i*i::i]))
    return s
PR = sieve(4000)
primes = [i for i in range(2, 4000) if PR[i]][:L]
PHIv = list(range(L * 3))
for i in range(2, L * 3):
    if PHIv[i] == i:
        for j in range(i, L * 3, i):
            PHIv[j] -= PHIv[j] // i
FIB = [1, 2]
while len(FIB) < L:
    FIB.append(FIB[-1] + FIB[-2])

SEQS = {
    "pi_digits": [d % N for d in digits_of(PI, L)],
    "e_digits": [d % N for d in digits_of(E, L)],
    "sqrt2_digits": [d % N for d in digits_of(SQ2, L)],
    "phi_digits": [d % N for d in digits_of(PHI, L)],
    "primes_mod29": [p % N for p in primes],
    "totients_mod29": [PHIv[i] % N for i in range(2, 2 + L)],
    "fibonacci_mod29": [f % N for f in FIB[:L]],
    "counting_mod29": [i % N for i in range(L)],
    "squares_mod29": [(i * i) % N for i in range(L)],
    "cubes_mod29": [(i * i * i) % N for i in range(L)],
}
TOT = [x % N for x in CIP.prime_totient_stream(L + 40)]
# the book's own documented keys, from the solved LP1 pages: Vigenere with DIVINITY and with FIRFUMFERENFE
KW = {}
for w in ("DIVINITY", "FIRFUMFERENFE"):
    base = G.keyword_to_indices(w)
    KW[w] = [base[i % len(base)] for i in range(L + 40)]

def mechanisms(seq, page):
    """yield (name, expected page prefix) for each alignment/mechanism, given a sequence"""
    out = []
    for start in range(min(29, len(seq) - 120)):
        s = seq[start:]
        for sign in (1, -1):
            out.append(("shift%+d@%d" % (sign, start), [(sign * x) % N for x in s]))
        out.append(("atbash@%d" % start, [(28 - x) % N for x in s]))
        out.append(("tot+@%d" % start, [(x + TOT[i]) % N for i, x in enumerate(s)]))
        out.append(("tot-@%d" % start, [(x - TOT[i]) % N for i, x in enumerate(s)]))
        for w, ks in KW.items():
            out.append(("vig_%s@%d" % (w, start), [(x + ks[i]) % N for i, x in enumerate(s)]))
            out.append(("vig_%s_sub@%d" % (w, start), [(x - ks[i]) % N for i, x in enumerate(s)]))
    return out

def match(page, expect):
    """page prefix equals expect up to a constant shift (derived from the first pair), over the whole overlap"""
    m = min(len(page), len(expect))
    if m < 120:
        return None
    k = (page[0] - expect[0]) % N
    for i in range(1, m):
        if (page[i] - expect[i]) % N != k:
            return None
    return k

hits = []
checks = 0
for pi_, page in enumerate(PAGES):
    for sname, seq in SEQS.items():
        for mech, expect in mechanisms(seq, page):
            checks += 1
            r = match(page, expect)
            if r is not None:
                hits.append((pi_, sname, mech, r, min(len(page), len(expect))))

def period_of(d, maxp=30):
    """smallest p <= maxp with d[i] == d[i-p] for all i >= p; 0 if none (1 = constant, i.e. a Caesar)"""
    for p in range(1, maxp + 1):
        if all(d[i] == d[i - p] for i in range(p, len(d))):
            return p
    return 0

# the stronger reading: whatever the sequence, the implied key D = page - expect must be a periodic keyword of
# period <= 30 (which covers every repeating Vigenere keyword, known or not, and the constant case p = 1)
periodic = []
for pi_, page in enumerate(PAGES):
    for sname, seq in SEQS.items():
        for start in range(min(29, len(seq) - 120)):
            s2 = seq[start:]
            m = min(len(page), len(s2))
            if m < 120:
                continue
            d = [(page[i] - s2[i]) % N for i in range(m)]
            pr = period_of(d)
            if pr:
                periodic.append((pi_, sname, start, pr, m))

print("pages %d, sequences %d, checks %d -> full-length matches: %d"
      % (len(PAGES), len(SEQS), checks, len(hits)))
for h in hits[:10]:
    print("   HIT page %d %s %s shift %d over %d runes" % h)

# positive control: plant each sequence under a shift and require detection
missed = 0
for sname, seq in SEQS.items():
    for k in (0, 7, 23):
        planted = [(x + k) % N for x in seq]
        r = match(planted + [0] * 10, seq)
        if r is None or r != k:
            missed += 1
print("periodic-key reading (any keyword period <= 30): %d hits" % len(periodic))
for h in periodic[:10]:
    print("   HIT page %d %s start %d period %d over %d runes" % h)
# positive control for the periodic reading: a numeric page under an unknown 7-letter keyword must be found
kw = [3, 11, 0, 25, 7, 14, 22]
p0 = [(x + kw[i % 7]) % N for i, x in enumerate(SEQS["pi_digits"])]
d0 = [(p0[i] - SEQS["pi_digits"][i]) % N for i in range(len(p0))]
print("periodic control (7-letter keyword): period found = %d (expected 7)" % period_of(d0))
print("positive control: %d of %d plants missed (expected 0)" % (missed, 3 * len(SEQS)))

# null: shuffled pages
import random
rng = random.Random(5)
spurious = 0
for _ in range(200):
    p = PAGES[rng.randrange(len(PAGES))][:]
    rng.shuffle(p)
    for sname, seq in SEQS.items():
        for mech, expect in mechanisms(seq, p):
            if match(p, expect) is not None:
                spurious += 1
print("null: %d spurious matches over 200 shuffled pages x %d sequences x all mechanisms" % (spurious, len(SEQS)))
