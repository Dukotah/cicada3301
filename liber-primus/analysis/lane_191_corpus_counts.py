"""Per-page rune counts: our corpus vs the relikd transcription, page by page.

Every statistic in this repo reads `data/krisyotam_runes.txt`. If a page's count is wrong --
because a Latin glyph or a digit was dropped, or a line was merged -- every downstream number
for that page is wrong too. relikd's files are an independent transcription, so a per-page
comparison is the cheapest possible integrity check.
"""
import os, re, sys, glob
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
RUNES = "ᚠᚢᚦᚩᚱᚳᚷᚹᚻᚾᛁᛄᛇᛈᛉᛋᛏᛒᛖᛗᛚᛝᛟᛞᚪᚫᚣᛡᛠ"
RS = set(RUNES)

def our_pages():
    txt = open(os.path.join(HERE, '..', 'data', 'krisyotam_runes.txt'), encoding='utf-8').read()
    out = []
    for chunk in txt.split('%'):
        n = sum(1 for ch in chunk if ch in RS)
        out.append(n)
    return out

RANGES = [('p0-2.txt', 0, 2), ('p3-7.txt', 3, 7), ('p8-14.txt', 8, 14), ('p15-22.txt', 15, 22),
          ('p23-26.txt', 23, 26), ('p27-32.txt', 27, 32), ('p33-39.txt', 33, 39),
          ('p40-53.txt', 40, 53), ('p56_an_end.txt', 56, 56), ('p57_parable.txt', 57, 57)]

def relikd_pages():
    """Split each relikd file into pages at blank lines that follow a heading, then count runes."""
    base = os.path.join(HERE, 'relikd')
    counts = {}
    for fn, lo, hi in RANGES:
        txt = open(os.path.join(base, fn), encoding='utf-8').read()
        # a page in these files ends at a line beginning with the heading marker '⁜'
        blocks, cur = [], []
        for line in txt.splitlines():
            if line.strip().startswith('⁜') and cur:
                blocks.append(cur); cur = [line]
            else:
                cur.append(line)
        if cur: blocks.append(cur)
        text = ['\n'.join(b) for b in blocks]
        # keep only blocks that look like page text (contain runes)
        blocks = [b for b in text if any(ch in RS for ch in b)]
        counts[(lo, hi)] = [sum(1 for ch in b if ch in RS) for b in blocks]
    return counts

our = our_pages()
print(f"our corpus: {len(our)} page slots, {sum(our)} runes")
rk = relikd_pages()
tot_rk = 0
print(f"\n{'range':>12} {'pages':>6} {'relikd blocks':>13} {'relikd runes':>12} {'ours':>7} {'delta':>7}")
for (lo, hi), counts in rk.items():
    ours = sum(our[lo:hi+1])
    tot_rk += sum(counts)
    print(f"{lo:>5}-{hi:<6} {hi-lo+1:>6} {len(counts):>13} {sum(counts):>12} {ours:>7} {ours-sum(counts):>+7}")
print(f"\nrelikd total {tot_rk}, ours {sum(our)}")
