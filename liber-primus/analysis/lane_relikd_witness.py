"""Lane 166 -- second transcription witness, aligned by line signature.

Lane 165 found that on the 14 gate pages 53 of the 154 cells the krisyotam transcription calls isa (ᛁ) print with
the naud (ᚾ) glyph: ink 215 px against 132, distance to the ᚾ template ~38 bits (the same as true ᚾ cells), and the
confusion is one-directional (0 of 123 ᚾ cells read as ᛁ).  Those pages have no known plaintext, so the pixels
cannot say who is right on their own -- they can only say the two glyphs differ by 81 bits, i.e. that the
distinction is easy, not hard.

A second independent human transcription can.  relikd/LiberPrayground publishes per-page rune text (word sep '•',
line break '\n'), independent of krisyotam's file.  It is grouped by page ranges, not page-by-page, so pages are
located by matching each of our pages' line-length sequence inside the witness stream -- a signature the two readers
share because both record the same printed line breaks.

Output: per page, the aligned length, the number of positions where the witnesses disagree, and the disagreement
confined to the ᛁ/ᚾ pair.
"""
import sys, os, json
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import lane_glyph_identity as L
import lane_glyph_rows as R

RUNES = L.RUNES
D = os.path.join(os.path.dirname(os.path.abspath(__file__)), "relikd")

def relikd_lines():
    out = []
    for f in ("p23-26", "p27-32", "p33-39", "p40-53"):
        t = open(os.path.join(D, f + ".txt"), encoding="utf-8").read()
        for line in t.split("\n"):
            r = "".join(ch for ch in line if ch in RUNES)
            out.append(r)
    return out

def our_lines(idx):
    return [l for l in L.canonical_lines()[idx] if l]

W = relikd_lines()
wlens = [len(x) for x in W]

def find(seq):
    """index in W where seq occurs (exact), else the index of the best alignment"""
    n = len(seq)
    best = None
    for i in range(len(W) - n + 1):
        s = 0
        for k in range(n):
            if wlens[i + k] != seq[k]:
                s += 1
                if best is not None and s > best[0]:
                    break
        if best is None or s < best[0]:
            best = (s, i)
            if s == 0:
                break
    return best

pages = list(range(23, 54))
print("page | lines | witness idx | line mismatches | rune positions | disagreements | of which ᛁ/ᚾ | other")
tot_all = tot_diff = tot_isa = 0
other_examples = []
for idx in pages:
    ol = our_lines(idx)
    seq = [len(l) for l in ol]
    s, i = find(seq)
    wseg = W[i:i + len(seq)]
    # compare rune by rune within each line
    n = diff = isa = 0
    others = []
    for a, b in zip(ol, wseg):
        for x, y in zip(a, b):
            n += 1
            if x != y:
                diff += 1
                if {x, y} == set("ᛁᚾ"):
                    isa += 1
                else:
                    others.append(x + y)
    tot_all += n; tot_diff += diff; tot_isa += isa
    other_examples.extend(others[:3])
    print("p%-3d | %2d/%2d | %4d | %2d | %5d | %4d | %4d | %s"
          % (idx, len(seq), len(ol), i, s, n, diff, isa, " ".join(others[:6])))
print("\nTOTAL over pages 23-53: %d rune positions, %d disagreements (%.4f), %d of them ᛁ/ᚾ (%.1f%%)"
      % (tot_all, tot_diff, tot_diff / tot_all, tot_isa, 100.0 * tot_isa / max(diff, 1)))
