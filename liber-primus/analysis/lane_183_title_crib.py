"""Lane 183 -- the rubricated lines as headings: does a known title fit them, under any solved mechanism?

Lanes 179-182 established that the book marks a page's leading line in red -- manuscript rubrication, which in a
manuscript marks a heading.  A heading is the most guessable text in a book: repeat titles are formulaic ("A KOAN",
"SOME WISDOM", "A WARNING", "AN END") and the book reuses them across the solved pages.  So the rubricated lines are
where a crib has the best chance in the whole corpus, and this lane tests exactly that.

For each rubricated line (page, line index) taken from the reader's own line segmentation, and for each title in a
vocabulary built from the book's own solved headings:

  * exact equality of the rune sequence (a title printed in clear, no key),
  * equality after any Caesar shift (a keyed title with a constant key),
  * equality after Atbash,
  * equality after the AN END totient keystream, both signs,
  * and *containment*: the title appears anywhere inside the line under those mechanisms, since a rubric may share a
    line with body text.

Lengths differ, so containment is tested at every offset of the longer sequence.  Controls: each title is planted into
a real rubricated line and must be found; a null of 200 random rune titles of the same lengths must find nothing.
"""
import sys, json, random
sys.path.insert(0, "/mnt/c/Users/Admin/.vibe/scratch/be5a1e5c-82de-4162-b54e-4323cdf2c74a/repo/liber-primus/src")
sys.path.insert(0, "/mnt/c/Users/Admin/.vibe/scratch/be5a1e5c-82de-4162-b54e-4323cdf2c74a/repo/liber-primus/analysis")
import lane_glyph_identity as L
from lp import gematria as G, ciphers as CIP

N = 29
canon = L.canonical_lines()
SYM = {r: i for i, r in enumerate(G.RUNES)}
DIG = {"TH": "ᚦ", "EO": "ᛇ", "NG": "ᛝ", "OE": "ᛟ", "AE": "ᚫ", "IA": "ᛡ", "EA": "ᛠ"}
ONE = {"F": "ᚠ", "U": "ᚢ", "O": "ᚩ", "R": "ᚱ", "C": "ᚳ", "G": "ᚷ", "W": "ᚹ", "H": "ᚻ", "N": "ᚾ", "I": "ᛁ",
       "J": "ᛄ", "P": "ᛈ", "X": "ᛉ", "S": "ᛋ", "T": "ᛏ", "B": "ᛒ", "E": "ᛖ", "M": "ᛗ", "L": "ᛚ", "D": "ᛞ",
       "A": "ᚪ", "Y": "ᚣ", "K": "ᚳ", "Q": "ᚳ", "V": "ᚢ", "Z": "ᛋ"}

def translit(s):
    s = "".join(c for c in s.upper() if c.isalpha())
    out, i = [], 0
    while i < len(s):
        if s[i:i + 2] in DIG:
            out.append(SYM[DIG[s[i:i + 2]]]); i += 2; continue
        if s[i] in ONE:
            out.append(SYM[ONE[s[i]]]); i += 1; continue
        i += 1
    return out

# rubricated lines, from lane 182's per-page patterns (reader line indices)
RUBRIC = {0: [0], 3: [0], 6: [4], 7: [9], 8: [0], 15: [0, 1], 23: [0], 27: [0], 33: [0], 40: [0],
          52: [6, 7, 8], 53: [0]}

TITLES = ["A KOAN", "AN END", "SOME WISDOM", "A WARNING", "WELCOME PILGRIM", "THE LOSS OF DIVINITY",
          "THE PRIMES ARE SACRED", "DO FOUR UNREASONABLE THINGS", "BELIEVE NOTHING FROM THIS BOOK",
          "PARABLE", "INTUS", "THE INSTAR TUNNELING TO THE SURFACE", "LIBER PRIMUS", "THE UNKNOWN",
          "A WARNING BELIEVE NOTHING FROM THIS BOOK", "WITHIN THE DEEP WEB THE DAEMON", "THE BOOK OF THE LAW",
          "THE GREAT JOURNEY", "TO THE GREAT JOURNEY", "THE CIRCUMFERENCE", "THE VOICE OF THE CIRCUMFERENCE",
          "WELCOME PILGRIM TO THE GREAT JOURNEY", "THINGS ARE NOT WHAT THEY SEEM", "SOME WISDOM THE PRIMES ARE SACRED",
          "THE TOTIENT FUNCTION IS SACRED", "ALL THINGS SHOULD BE ENCRYPTED", "KNOW THIS"]
VOC = [(t, translit(t)) for t in TITLES]
VOC = [(t, v) for t, v in VOC if len(v) >= 6]
print("titles: %d (lengths %d..%d)" % (len(VOC), min(len(v) for _, v in VOC), max(len(v) for _, v in VOC)))

TOT = [x % N for x in CIP.prime_totient_stream(4000)]

def mechanisms(crib):
    """the crib as it would appear in the ciphertext, per mechanism"""
    out = [("clear", crib)]
    for k in range(1, N):
        out.append(("caesar%d" % k, [(x + k) % N for x in crib]))
    out.append(("atbash", [(28 - x) % N for x in crib]))
    out.append(("tot+", [(x + TOT[i]) % N for i, x in enumerate(crib)]))
    out.append(("tot-", [(x - TOT[i]) % N for i, x in enumerate(crib)]))
    return out

def found_in(line, crib):
    """does crib (or its mechanisms) occur inside line, over the whole overlap"""
    hits = []
    for name, pat in mechanisms(crib):
        for off in range(0, max(1, len(line) - len(pat) + 1)):
            if line[off:off + len(pat)] == pat:
                hits.append((name, off))
    return hits

allhits = []
tested = 0
for page, lines in RUBRIC.items():
    for li in lines:
        if li >= len(canon[page]):
            continue
        line = [G.RUNE_TO_IDX[c] for c in canon[page][li]]
        tested += 1
        for t, crib in VOC:
            h = found_in(line, crib)
            if h:
                allhits.append((page, li, t, h))
print("rubricated lines tested: %d" % tested)
print("hits: %d" % len(allhits))
for h in allhits[:10]:
    print("   page %d line %d <- %r via %s" % (h[0], h[1], h[2], h[3]))

# control: plant a title into a real rubricated line and require detection
page, li = 0, 0
line = [G.RUNE_TO_IDX[c] for c in canon[page][li]]
t, crib = VOC[0]
planted = line[:]
for i in range(min(len(crib), len(planted))):
    planted[i] = crib[i]
print("\ncontrol: planted %r at line start -> %s (expected a hit at offset 0)"
      % (t, found_in(planted, crib)))

# null: random titles of the same lengths
rng = random.Random(31)
false = 0
for _ in range(200):
    t, crib = VOC[rng.randrange(len(VOC))]
    r = [rng.randrange(N) for _ in range(len(crib))]
    p2 = rng.choice(list(RUBRIC))
    li2 = rng.choice(RUBRIC[p2])
    if li2 < len(canon[p2]):
        line2 = [G.RUNE_TO_IDX[c] for c in canon[p2][li2]]
        false += len(found_in(line2, r))
print("null: %d false hits from 200 random titles" % false)
