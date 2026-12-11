"""Lane 189 -- is the doublet deficit a property of the ciphertext, or of the print layout?

The project's central mechanistic claim (Campaign IV, DOUBLET-INVESTIGATION.md) is that the
unsolved pages carry **0.664 % doublets against 3.45 % at random**, and that this narrow
suppression excludes every plaintext-independent additive keystream. The statistic was always
computed on a page's lines concatenated into one stream.

But a concatenated stream contains pairs that a *printer* would never place adjacently: the pair
spanning a line break, and the pair spanning a page break. If the deficit lives there, the
mechanism claim rests on a layout artifact -- which is exactly the class of error this repo has
caught before (glyph width 168, line-initial 169, colour 179, Latin/digit case 185).

So the statistic is split three ways:
  * WITHIN a line      -- pairs the author's rune stream really places next to each other
  * ACROSS a line break -- last rune of a line with the first of the next line of the same page
  * ACROSS a page break -- last rune of a page with the first of the next page

and the same is reported per page, leave-one-page-out, and with the non-prose pages (49, 50, 51,
56) removed. A control applies an additive uniform keystream to English to show the instrument
still measures ~3.45 % when nothing suppresses anything.

Run: PYTHONUTF8=1 python3 lane_189_doublet_layout.py
"""
import os
import random
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, '..', 'src'))

from lane_glyph_identity import canonical_lines          # noqa: E402
from lp.gematria import runes_to_indices, N as NRUNE     # noqa: E402

RANDOM_RATE = 1.0 / NRUNE                                # 3.448 %


def counts(lines_idx):
    """(within, across_line, n_within, n_across_line) for one page's list of index-lines."""
    w = wl = 0
    within = 0
    for ln in lines_idx:
        w += max(0, len(ln) - 1)
        within += sum(1 for a, b in zip(ln, ln[1:]) if a == b)
    for a, b in zip(lines_idx, lines_idx[1:]):
        if a and b:
            wl += 1
            if a[-1] == b[0]:
                wl_hit = True
            else:
                wl_hit = False
            if wl_hit:
                pass
    wl_hits = sum(1 for a, b in zip(lines_idx, lines_idx[1:])
                  if a and b and a[-1] == b[0])
    return within, w, wl_hits, wl


def pct(a, b):
    return 100.0 * a / b if b else float('nan')


def main():
    pages = [p for p in canonical_lines() if p]
    idx_pages = [[runes_to_indices(l) for l in pg] for pg in pages]
    print(f"pages {len(idx_pages)}  runes {sum(len(l) for pg in idx_pages for l in pg)}")
    print(f"random reference 1/29 = {100*RANDOM_RATE:.3f} %\n")

    # ---- the three categories, whole book ----
    W = Wn = A = An = 0
    for pg in idx_pages:
        wi, wn, wh, hn = counts(pg)
        W += wi
        Wn += wn
        A += wh
        An += hn
    P = 0
    Pn = len(idx_pages) - 1
    for a, b in zip(idx_pages, idx_pages[1:]):
        fa = next((l for l in a if l), None)
        la_ = next((l for l in reversed(a) if l), None)
        fb = next((l for l in b if l), None)
        if la_ and fb and la_[-1] == fb[0]:
            P += 1
    print("=== whole book, split by where the pair sits ===")
    print(f"  within a line     {W:5d}/{Wn:6d} = {pct(W, Wn):6.3f} %")
    print(f"  across line break {A:5d}/{An:6d} = {pct(A, An):6.3f} %")
    print(f"  across page break {P:5d}/{Pn:6d} = {pct(P, Pn):6.3f} %")
    tot = W + A + P
    totn = Wn + An + Pn
    print(f"  concatenated      {tot:5d}/{totn:6d} = {pct(tot, totn):6.3f} %")

    # ---- per page, within-line only ----
    print("\n=== per page, within-line doublet rate (pages with >= 40 pairs) ===")
    rows = []
    for i, pg in enumerate(idx_pages):
        wi, wn, _, _ = counts(pg)
        if wn >= 40:
            rows.append((pct(wi, wn), i, wi, wn))
    rows.sort()
    for r, i, wi, wn in rows:
        bar = '#' * int(r / 0.25)
        print(f"  page {i:2d}  {r:6.3f} %  ({wi:3d}/{wn:5d})  {bar}")
    import statistics
    med = statistics.median([r[0] for r in rows])
    print(f"  median page {med:.3f} %   pages below random rate: "
          f"{sum(1 for r, *_ in rows if r < 100*RANDOM_RATE)}/{len(rows)}")

    # ---- leave-one-page-out on the concatenated statistic ----
    allw = [x for pg in idx_pages for l in pg for x in l]
    base = pct(sum(1 for a, b in zip(allw, allw[1:]) if a == b), len(allw) - 1)
    worst = []
    for i, pg in enumerate(idx_pages):
        seq = [x for j, p in enumerate(idx_pages) if j != i for l in p for x in l]
        r = pct(sum(1 for a, b in zip(seq, seq[1:]) if a == b), len(seq) - 1)
        worst.append((abs(r - base), i, r))
    worst.sort(reverse=True)
    print(f"\n=== leave-one-page-out on the concatenated rate (base {base:.3f} %) ===")
    for d, i, r in worst[:3]:
        print(f"  dropping page {i:2d} -> {r:.3f} %  (shift {r-base:+.3f})")

    # ---- non-prose pages removed ----
    keep = [pg for i, pg in enumerate(idx_pages) if i not in (49, 50, 51, 56)]
    seq = [x for pg in keep for l in pg for x in l]
    r = pct(sum(1 for a, b in zip(seq, seq[1:]) if a == b), len(seq) - 1)
    Wk = Wkn = 0
    for pg in keep:
        wi, wn, _, _ = counts(pg)
        Wk += wi
        Wkn += wn
    print(f"\n=== with pp49-51 and p56 (non-prose / anchor pages) removed ===")
    print(f"  concatenated {len(seq)} runes: {r:.3f} %")
    print(f"  within a line: {pct(Wk, Wkn):.3f} %")

    # ---- control: additive uniform keystream on English ----
    # English-ish plaintext: draw letters from a rough English rune distribution.
    print("\n=== control: additive uniform keystream over English-like plaintext ===")
    from lp.gematria import indices_to_translit
    rng = random.Random(189)
    # rough English rune frequencies (from the solved EP1 pages' shape, not fitted here)
    weights = {0: 12, 1: 3, 2: 3, 3: 8, 4: 6, 5: 3, 6: 2, 7: 2, 8: 4, 9: 5, 10: 7, 11: 1,
               12: 1, 13: 2, 14: 1, 15: 6, 16: 9, 17: 1, 18: 12, 19: 4, 20: 1, 21: 1,
               22: 1, 23: 1, 24: 5, 25: 2, 26: 1, 27: 1, 28: 1}
    pop = [k for k, v in weights.items() for _ in range(v)]
    cw = can = 0
    page = []
    for _ in range(4000):
        pl = [rng.choice(pop) for _ in range(20)]
        page.append([(p + rng.randrange(NRUNE)) % NRUNE for p in pl])
    wi, wn, wh, hn = counts(page)
    print(f"  within a line {pct(wi, wn):.3f} %   across line break {pct(wh, hn):.3f} %")
    print(f"  (an additive stream injects doublets everywhere, so both must sit near "
          f"{100*RANDOM_RATE:.2f} %)")

    print("\n=== READ THIS BEFORE QUOTING THE DEFICIT ===")
    print("  within-line is the only category the author's rune stream controls; the")
    print("  across-break categories are layout. If within-line sits near 3.45 %, the")
    print("  deficit is a concatenation artifact and the mechanistic exclusion of")
    print("  additive keystreams must be restated on within-line pairs only.")
    return 0


if __name__ == '__main__':
    sys.exit(main())
