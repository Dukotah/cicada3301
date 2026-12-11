"""Lane 175 -- known-plaintext crib drag with an implied-key structure test, anywhere in the book.

Lane 174's working idea, generalised.  For a guess about part of the plaintext, do not score the decode -- look at the
*key the guess implies*.  If a page carries phrase P at position t, then D = C - P over that window is the key used
there, and a key is not free text: it is constant (a Caesar) or periodic with a small period (a repeating-keyword
Vigenere, keyword unknown).  So the test is "is D periodic with p <= min(30, m/3)", which is a known-plaintext attack
with no scorer in it -- it cannot suffer lane 173's blindness -- and whose false-positive rate is 29^-(m-p), i.e. zero
for the lengths used here.

Two mistakes were made and fixed in writing this, and both are worth keeping in view:

  * The first version accepted any period up to 30 on *any* crib length, so a crib shorter than 31 satisfied the test
    vacuously (the check loop is empty when p >= len(d)) and 41 344 "hits" appeared, including a run of period-29 hits
    at every offset.  The period bound must be a fraction of the window, not a constant: here p <= min(30, m/3), so at
    least two periods are verified.
  * The first version built cribs with a keyword encoder that rejects K, Q, V, Z -- the letters the runic alphabet does
    not have -- so only 4 phrases survived.  Transliteration applies the book's own substitutions instead (K -> C,
    Q -> C, V -> U, Z -> S) plus the seven digraphs.

Controls: a crib planted at a known position under an arbitrary 9-rune keyword must be found there with period 9, and
200 random cribs of the same lengths must produce no hits.
"""
import sys, json, random
sys.path.insert(0, "/mnt/c/Users/Admin/.vibe/scratch/be5a1e5c-82de-4162-b54e-4323cdf2c74a/repo/liber-primus/src")
from lp import gematria as G

N = 29
BASE = "/mnt/c/Users/Admin/.vibe/scratch/be5a1e5c-82de-4162-b54e-4323cdf2c74a/repo/liber-primus"
SYM = {r: i for i, r in enumerate(G.RUNES)}
DIG = {"TH": "ᚦ", "EO": "ᛇ", "NG": "ᛝ", "OE": "ᛟ", "AE": "ᚫ", "IA": "ᛡ", "EA": "ᛠ"}
ONE = {"F": "ᚠ", "U": "ᚢ", "O": "ᚩ", "R": "ᚱ", "C": "ᚳ", "G": "ᚷ", "W": "ᚹ", "H": "ᚻ", "N": "ᚾ", "I": "ᛁ",
       "J": "ᛄ", "P": "ᛈ", "X": "ᛉ", "S": "ᛋ", "T": "ᛏ", "B": "ᛒ", "E": "ᛖ", "M": "ᛗ", "L": "ᛚ", "D": "ᛞ",
       "A": "ᚪ", "Y": "ᚣ", "K": "ᚳ", "Q": "ᚳ", "V": "ᚢ", "Z": "ᛋ"}

def translit(s):
    s = "".join(c for c in s.upper() if c.isalpha())
    out, i = [], 0
    while i < len(s):
        two = s[i:i + 2]
        if two in DIG:
            out.append(SYM[DIG[two]]); i += 2; continue
        if s[i] in ONE:
            out.append(SYM[ONE[s[i]]]); i += 1; continue
        i += 1
    return out

def pages_of(path):
    out = []
    for chunk in open(path, encoding="utf-8").read().split("%"):
        out.append("".join(ch for ln in chunk.strip().splitlines() for ch in ln if G.is_rune(ch)))
    return [p for p in out if p]
PAGES = [G.runes_to_indices(p) for p in pages_of(BASE + "/data/krisyotam_runes.txt")]

raw = []
blob = open(BASE + "/SOLVED-PAGES.json", encoding="utf-8").read()
def walk(o):
    if isinstance(o, str):
        raw.append(o)
    elif isinstance(o, dict):
        for v in o.values():
            walk(v)
    elif isinstance(o, list):
        for v in o:
            walk(v)
walk(json.loads(blob))
texts = [t for t in raw if len(t) > 60 and not t.startswith(("The transliteration", "LP2", "python3", "DERIVED"))]
phrases = []
for t in texts:
    w = "".join(c if c.isalpha() else " " for c in t).split()
    for i in range(0, max(1, len(w) - 10)):
        phrases.append(" ".join(w[i:i + 10]))
phrases += ["WELCOME PILGRIM TO THE GREAT JOURNEY", "BELIEVE NOTHING FROM THIS BOOK",
            "THE PRIMES ARE SACRED", "DO FOUR UNREASONABLE THINGS",
            "THE INSTAR TUNNELING TO THE SURFACE", "WITHIN THE DEEP WEB THE DAEMON",
            "THE LOSS OF DIVINITY", "THE CIRCUMFERENCE IS THE VOICE", "WE MUST SHED OUR OWN",
            "LIKE THE INSTAR TUNNELING TO THE SURFACE"]
CREED = {}
for p in phrases:
    idx = translit(p)
    if 45 <= len(idx) <= 150:
        CREED[" ".join(p.split())] = idx
IDX = list(CREED.items())
print("cribs usable (45..150 runes): %d" % len(IDX))

def periodic(d, maxp):
    for p in range(1, maxp + 1):
        ok = True
        for i in range(p, len(d)):
            if d[i] != d[i - p]:
                ok = False
                break
        if ok:
            return p
    return 0

def drag(page, crib):
    m, n = len(crib), len(page)
    maxp = min(30, m // 3)
    out = []
    for t in range(0, n - m + 1):
        d = [(page[t + i] - crib[i]) % N for i in range(m)]
        p = periodic(d, maxp)
        if p:
            out.append((t, p))
    return out

print("\ndragging %d cribs over %d pages (%d runes), period bound min(30, m/3)"
      % (len(IDX), len(PAGES), sum(len(p) for p in PAGES)))
hits = []
for pi_, page in enumerate(PAGES):
    for cname, crib in IDX:
        for t, p in drag(page, crib):
            hits.append((pi_, cname[:44], t, p, len(crib)))
print("hits: %d" % len(hits))
for h in hits[:12]:
    print("   page %-3d t=%-5d period %-2d len %-3d crib %r" % (h[0], h[2], h[3], h[4], h[1]))

kw = [5, 17, 0, 22, 9, 3, 28, 11, 7]
cname, crib = IDX[0]
planted = PAGES[1][:]
t0 = 40
for i in range(len(crib)):
    planted[t0 + i] = (crib[i] + kw[i % 9]) % N
found = [x for x in drag(planted, crib) if x[0] == t0]
print("\ncontrol: planted crib at t=%d under a 9-rune keyword -> %s (expected [(t0, 9)])" % (t0, found))

rng = random.Random(9)
false = 0
for _ in range(200):
    cname, crib = IDX[rng.randrange(len(IDX))]
    randcrib = [rng.randrange(N) for _ in range(len(crib))]
    false += len(drag(PAGES[rng.randrange(len(PAGES))], randcrib))
print("null: %d false hits from 200 random cribs of the same lengths" % false)
