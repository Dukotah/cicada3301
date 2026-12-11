"""Per-page rune counts from scream314's md (which names every page) vs our 57 corpus slots."""
import os, re, sys
HERE = os.path.dirname(os.path.abspath(__file__))
RS = set("ᚠᚢᚦᚩᚱᚳᚷᚹᚻᚾᛁᛄᛇᛈᛉᛋᛏᛒᛖᛗᛚᛝᛟᛞᚪᚫᚣᛡᛠ")

def our_slots():
    txt = open(os.path.join(HERE, '..', 'data', 'krisyotam_runes.txt'), encoding='utf-8').read()
    return [sum(1 for ch in c if ch in RS) for c in txt.split('%')]

def md_pages():
    """(label, rune count) per `## ` heading, counting only the indented Runes block."""
    txt = open(os.path.join(HERE, '..', 'data', 'scream314_lp.md'), encoding='utf-8').read().split('\n')
    out, label, inrunes, n = [], None, False, 0
    for line in txt:
        if line.startswith('## '):
            if label is not None: out.append((label, n))
            label, inrunes, n = line.strip()[3:], False, 0
        elif line.strip() == 'Runes:':
            inrunes = True
        elif line.strip() == '' or line.lstrip().startswith('<a '):
            continue
        elif inrunes:
            n += sum(1 for ch in line if ch in RS)
    if label is not None: out.append((label, n))
    return [p for p in out if p[1] > 0]

ours = our_slots()
pages = md_pages()
print(f"our slots: {len(ours)}  total {sum(ours)}")
print(f"md pages with runes: {len(pages)}  total {sum(c for _, c in pages)}")
print(f"\n{'md label':<46} {'runes':>6}")
for lab, c in pages[-12:]:
    print(f"  {lab:<44} {c:>6}")
print(f"\nlast 6 of our slots: {ours[-6:]}")
