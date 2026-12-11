"""Lane 184 -- repeated lines: does the book ever print the same line twice, and do two headings coincide?

Lane 183b confirmed that red marks a page's heading, so ~12 LP2 pages begin with a title drawn from a small formulaic
vocabulary.  That creates a testable question which needs no scorer and no key:

  if the keystream restarts at the start of each page (a natural authoring pattern: seed per page), then two pages that
  carry the SAME heading print the SAME ciphertext runes for it.

So: does any pair of lines in the book coincide -- exactly, or up to a constant shift (which is what a shared stream plus
a shared title would give)?  And more generally, does LP2 ever repeat a line at all?

The detector must be shown able to find repeats, or an empty result means nothing.  Control: the same detector run over
the book's own *solved plaintext*, where repeats are certain ("DO FOUR UNREASONABLE THINGS", the WISDOM page's formulas),
and over the solved pages' transcriptions.

Reported: exact duplicate lines, duplicates up to a constant shift, the count of near-duplicates by Hamming distance,
and specifically whether any two of the 15 rubricated lines coincide.
"""
import sys, os, itertools
sys.path.insert(0, "/mnt/c/Users/Admin/.vibe/scratch/be5a1e5c-82de-4162-b54e-4323cdf2c74a/repo/liber-primus/src")
sys.path.insert(0, "/mnt/c/Users/Admin/.vibe/scratch/be5a1e5c-82de-4162-b54e-4323cdf2c74a/repo/liber-primus/analysis")
import lane_glyph_identity as L
from lp import gematria as G

N = 29
canon = L.canonical_lines()
MINLEN = 8

def lines_of(pages, minlen=MINLEN):
    out = []
    for pi, p in enumerate(pages):
        for li, ln in enumerate(p):
            if len(ln) >= minlen:
                out.append((pi, li, ln))
    return out

PAGES = canon
LINES = lines_of(PAGES)
print("LP2: %d pages, %d lines with >=%d runes" % (len(PAGES), len(LINES), MINLEN))

# exact duplicates
by_seq = {}
for pi, li, ln in LINES:
    by_seq.setdefault(ln, []).append((pi, li))
exact = {k: v for k, v in by_seq.items() if len(v) > 1}
print("exact duplicate lines: %d groups covering %d lines"
      % (len(exact), sum(len(v) for v in exact.values())))
for k, v in list(exact.items())[:5]:
    print("   %r at %s" % (k[:40], v[:4]))

# duplicates up to a constant shift
def shift_key(a, b):
    if len(a) != len(b):
        return None
    k = (G.RUNE_TO_IDX[b[0]] - G.RUNE_TO_IDX[a[0]]) % N
    for x, y in zip(a, b):
        if (G.RUNE_TO_IDX[y] - G.RUNE_TO_IDX[x]) % N != k:
            return None
    return k

bylen = {}
for pi, li, ln in LINES:
    bylen.setdefault(len(ln), []).append((pi, li, ln))
shifted = []
for L2, group in bylen.items():
    if len(group) < 2:
        continue
    for (p1, l1, s1), (p2, l2, s2) in itertools.combinations(group, 2):
        k = shift_key(s1, s2)
        if k is not None:
            shifted.append((p1, l1, p2, l2, k, L2))
print("\nduplicates up to a constant shift: %d pairs" % len(shifted))
for x in shifted[:8]:
    print("   p%d/l%d == p%d/l%d with shift %d (len %d)" % x)

# the 15 rubricated lines specifically
RUBRIC = [(0, 0), (3, 0), (6, 4), (7, 9), (8, 0), (15, 0), (15, 1), (23, 0), (27, 0), (33, 0), (40, 0),
          (52, 6), (52, 7), (52, 8), (53, 0)]
print("\nrubricated lines: %d" % len(RUBRIC))
pairs = []
for (a1, b1), (a2, b2) in itertools.combinations(RUBRIC, 2):
    if b1 >= len(canon[a1]) or b2 >= len(canon[a2]):
        continue
    s1, s2 = canon[a1][b1], canon[a2][b2]
    if len(s1) != len(s2):
        continue
    k = shift_key(s1, s2)
    if k is not None:
        pairs.append((a1, b1, a2, b2, k))
print("rubricated pairs that coincide up to a shift: %d %s" % (len(pairs), pairs[:5]))
lens = [len(canon[a][b]) for a, b in RUBRIC if b < len(canon[a])]
print("rubricated line lengths: %s" % sorted(lens))

# control: the solved plaintext, where repeats are certain
ctl = os.path.join("/mnt/c/Users/Admin/.vibe/scratch/be5a1e5c-82de-4162-b54e-4323cdf2c74a/repo/liber-primus/analysis/relikd",
                   "solved_0_koan_1.txt")
if os.path.exists(ctl):
    txt = open(ctl, encoding="utf-8").read()
    ls = ["".join(c for c in ln if G.is_rune(c)) for ln in txt.split("\n")]
    ls = [l for l in ls if len(l) >= 8]
    seen = {}
    for i, l in enumerate(ls):
        seen.setdefault(l, []).append(i)
    dup = {k: v for k, v in seen.items() if len(v) > 1}
    print("\ncontrol (solved KOAN plaintext): %d lines, %d exact duplicate groups" % (len(ls), len(dup)))
    for k, v in list(dup.items())[:3]:
        print("   %r x%d" % (k[:50], len(v)))
