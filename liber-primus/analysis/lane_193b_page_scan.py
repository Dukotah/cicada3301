"""Lane 193b -- per-page word validity: is any page of LP2 plaintext?

If the author left even one page in the clear among the enciphered ones, a page-level word-validity
rate would show it immediately: a clear page scores 50-90 % on length>2 words, an enciphered one
sits at the random level (~1 %). This is the cheapest possible use of the lane-193 instrument, and
the per-page resolution matters because a corpus average would bury a single clear page.
"""
import collections
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', 'src'))
DATA = os.path.join(HERE, '..', 'data')
sys.path.insert(0, HERE)
from lane_193_word_validity import build_lexicon, wvr   # noqa: E402


def main():
    lex = build_lexicon()
    txt = open(os.path.join(DATA, 'krisyotam_runes.txt'), encoding='utf-8').read()
    print(f"lexicon {len(lex)} rune-words; per-page WVR over LP2\n")
    rows = []
    for i, chunk in enumerate(txt.split('%')):
        words = []
        for line in chunk.split('\n'):
            for w in line.split('/')[0].split('-'):
                w = [ch for ch in w if 0x16A0 <= ord(ch) <= 0x16FF]
                if w:
                    words.append(w)
        if not words:
            continue
        r, hit, tot = wvr(words, lex, skip_short=True)
        rows.append((r, i, hit, tot))
    rows.sort(reverse=True)
    print(f"{'page':>5} {'WVR len>2':>10} {'hits':>7}  note")
    for r, i, hit, tot in rows[:12]:
        note = ''
        if r >= 0.15:
            note = '<-- ABOVE the random band, inspect'
        print(f"{i:>5} {100*r:9.1f}% {hit:>4}/{tot:<4} {note}")
    print(f"\nmax {100*rows[0][0]:.1f}%  median {100*rows[len(rows)//2][0]:.1f}%")
    print("random-stream band from lane 193: median 0.9 %, max 1.3 % on 2260 words,")
    print("so small pages must be judged against a page-sized null, not that number.")


if __name__ == '__main__':
    sys.exit(main())
