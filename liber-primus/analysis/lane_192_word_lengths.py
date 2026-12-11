"""Lane 192 -- are the separator marks real word boundaries?

`data/krisyotam_runes.txt` writes '-' between runes and '/' at line ends. If those dashes mark the
*plaintext's* word boundaries -- which a position-wise stream cipher preserves -- then the corpus
carries the plaintext's word-length sequence, and a lexicon scorer becomes possible where quadgrams
have been running out of resolution.

This lane only measures: the word-length distribution of the unsolved pages against real English
corpora already in the repo, plus the internal evidence (does the distribution look like a language,
or like noise?).
"""
import collections
import os
import re
import statistics
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
DATA = os.path.join(HERE, '..', 'data')


def words_from_runes(path):
    """Split the rune transcription on '-' (word) and '/' (line break)."""
    txt = open(path, encoding='utf-8').read()
    out = []
    for line in txt.split('\n'):
        for w in line.split('/')[0].split('-'):
            w = ''.join(ch for ch in w if 0x16A0 <= ord(ch) <= 0x16FF)
            if w:
                out.append(w)
    return out


def words_english(path):
    txt = open(path, encoding='utf-8', errors='ignore').read()
    return [w for w in re.findall(r"[A-Za-z']+", txt.upper()) if w]


def stats(words, label):
    L = [len(w) for w in words]
    c = collections.Counter(L)
    n = len(L)
    print(f"\n{label}: {n} words, mean {statistics.mean(L):.3f}, "
          f"median {statistics.median(L):.1f}, max {max(L)}")
    tot = sum(c.values())
    row = "  ".join(f"{k}:{100*v/tot:4.1f}%" for k, v in sorted(c.items()) if k <= 12)
    print("  length share  " + row)
    return c, n


def main():
    lp = words_from_runes(os.path.join(DATA, 'krisyotam_runes.txt'))
    c_lp, n_lp = stats(lp, "LP2 (unsolved, '-' separated)")

    refs = [('KJV Genesis', 'keys/kjb_genesis.txt'), ('Mabinogion v1', 'keys/mabinogion_vol1_guest_edwards_ed.txt'),
            ('Pilgrim\'s Progress', 'keys/bunyan_pilgrims_progress.txt')]
    refs_out = []
    for label, rel in refs:
        p = os.path.join(DATA, rel)
        if not os.path.exists(p):
            print(f"  (missing {rel})")
            continue
        w = words_english(p)
        c, n = stats(w, f"{label}")
        refs_out.append((label, c, n))

    print("\n=== comparison: LP2 vs English, per-length share (percentage points) ===")
    print(f"{'len':>4} {'LP2':>7} " + " ".join(f"{lab[:12]:>13}" for lab, _, _ in refs_out))
    for k in range(1, 13):
        lp_pct = 100.0 * c_lp.get(k, 0) / n_lp
        cells = " ".join(f"{100.0*c.get(k,0)/nn:12.1f}" for _, c, nn in refs_out)
        print(f"{k:>4} {lp_pct:7.1f} {cells}")

    # a language has ~1-rune words (a, I) and a monotone tail; noise from a uniform stream does not
    singles = 100.0 * c_lp.get(1, 0) / n_lp
    print(f"\n  1-rune words: LP2 {singles:.1f}%  vs English "
          + ", ".join(f"{lab} {100.0*c.get(1,0)/nn:.1f}%" for lab, c, nn in refs_out))
    print("  (an English text runs ~3-5% single-letter words; if LP2 matches, the dashes are word breaks)")


if __name__ == '__main__':
    sys.exit(main())
