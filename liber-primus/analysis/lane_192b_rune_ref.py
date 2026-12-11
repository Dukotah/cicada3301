"""Lane 192b -- LP2's word lengths against rune-transliterated English (the only fair reference).

LP2's dashes separate rune-words, and a rune-word is shorter than a letter-word: TH, NG, OE, EO, AE,
IA, EA are single runes, and the book's own convention drops the rune of a clear-text F. So the
reference must be English transliterated into Gematria and then, for the F-skip variant, with the F
rune deleted -- and only then compared length for length.
"""
import collections
import os
import re
import statistics
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', 'src'))
DATA = os.path.join(HERE, '..', 'data')
from lp.gematria import keyword_to_indices, N as NRUNE   # noqa: E402
F_IDX = 0                                                # ᚠ is index 0 in the Gematria


def lp_words():
    txt = open(os.path.join(DATA, 'krisyotam_runes.txt'), encoding='utf-8').read()
    out = []
    for line in txt.split('\n'):
        for w in line.split('/')[0].split('-'):
            w = [ch for ch in w if 0x16A0 <= ord(ch) <= 0x16FF]
            if w:
                out.append(w)
    return out


def english_words(path, limit=60000):
    txt = open(path, encoding='utf-8', errors='ignore').read()
    ws = re.findall(r"[A-Za-z']+", txt)[:limit]
    return [w for w in ws if w]


def rune_lens(words, skip_f=False):
    L = []
    for w in words:
        try:
            idx = keyword_to_indices(w)
        except Exception:
            continue
        if not idx:
            continue
        if skip_f:
            idx = [i for i in idx if i != F_IDX]
            if not idx:
                continue
        L.append(len(idx))
    return L


def dist(L):
    c = collections.Counter(L)
    n = len(L)
    return c, n, statistics.mean(L)


def show(label, c, n, mean):
    print(f"\n{label}: {n} words, mean {mean:.3f}, median {statistics.median([k for k in c.elements()]):.0f}")
    print("  " + "  ".join(f"{k}:{100*v/n:4.1f}%" for k, v in sorted(c.items()) if k <= 12))


def main():
    lp = [[ch for ch in w] for w in lp_words()]
    L_lp = [len(w) for w in lp]
    c_lp, n_lp, m_lp = dist(L_lp)
    show("LP2 (as printed)", c_lp, n_lp, m_lp)

    refs = [('KJV', os.path.join(DATA, 'kjv.txt')),
            ('Self-Reliance', os.path.join(DATA, 'keys', 'self_reliance.txt'))]
    outs = []
    for label, p in refs:
        if not os.path.exists(p):
            print(f"  (missing {p})")
            continue
        ws = english_words(p)
        for skip in (False, True):
            L = rune_lens(ws, skip_f=skip)
            c, n, m = dist(L)
            tag = f"{label}{' + F-skip' if skip else ''}"
            show(tag, c, n, m)
            outs.append((tag, c, n))

    print("\n=== per-length share: LP2 vs the rune references ===")
    print(f"{'len':>4} {'LP2':>7} " + " ".join(f"{t[:16]:>17}" for t, _, _ in outs[:2]))
    for k in range(1, 13):
        row = f"{k:>4} {100.0*c_lp.get(k,0)/n_lp:7.1f} "
        for _, c, n in outs[:2]:
            row += f"{100.0*c.get(k,0)/n:17.1f}"
        print(row)

    # total-variation distance is the honest one-number summary
    def tvd(c1, n1, c2, n2):
        keys = set(c1) | set(c2)
        return 0.5 * sum(abs(c1.get(k, 0)/n1 - c2.get(k, 0)/n2) for k in keys)
    print("\n=== total variation distance from LP2 ===")
    for tag, c, n in outs:
        print(f"  {tag:26s} TVD = {tvd(c_lp, n_lp, c, n):.3f}")
    print("\n  (TVD ~0.05-0.10 = the same language and the same segmentation convention;")
    print("   TVD > 0.25 = the dashes are not word breaks, or not this language)")


if __name__ == '__main__':
    sys.exit(main())
