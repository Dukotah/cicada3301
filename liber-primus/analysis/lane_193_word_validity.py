"""Lane 193 -- a word-validity scorer, because the dashes really are word breaks.

Lane 192b measured it: LP2's dash-separated rune lengths match English transliterated into Gematria
with the F-skip at TVD 0.071 (vs 0.159 for KJV without the convention). The solved pages confirm the
reading directly -- there the separator is '•' and the rune words are words (ᛋᚩᛗᛖ = SOME).

That means a candidate decryption can be judged word by word: under a stream cipher the separators
survive, so a true key turns ~3 200 dash-separated rune strings into ~3 200 English words, while a
wrong key turns them into strings that are almost never words. That is a much sharper instrument at
page scale than a quadgram average over the whole stream.

This lane builds the lexicon and calibrates the statistic before it is used on any candidate:
  * solved pages  -> must score high (the instrument can see words)
  * ciphertext    -> the unkeyed baseline
  * random streams-> the null, and the per-length chance rates that make short words useless
"""
import collections
import os
import random
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', 'src'))
DATA = os.path.join(HERE, '..', 'data')
from lp.gematria import keyword_to_indices, N as NRUNE, GEMATRIA   # noqa: E402
ALPHABET = [r for (_, r, _, _) in GEMATRIA]   # the 29 runes, NOT a contiguous Unicode range
F_IDX = 0

LEX_SOURCES = ['kjv.txt', 'keys/self_reliance.txt', 'keys/mabinogion.txt']


def build_lexicon():
    words = collections.Counter()
    for rel in LEX_SOURCES:
        p = os.path.join(DATA, rel)
        if not os.path.exists(p):
            continue
        import re
        txt = open(p, encoding='utf-8', errors='ignore').read()
        for w in re.findall(r"[A-Za-z]+", txt):
            try:
                idx = tuple(i for i in keyword_to_indices(w) if i != F_IDX)
            except Exception:
                continue
            if idx:
                words[idx] += 1
    return words


def split_words_runes(text, seps='-\u2022'):
    out = []
    for line in text.split('\n'):
        for w in line.split('/')[0].replace(seps[1], seps[0]).split(seps[0]):
            w = [ch for ch in w if 0x16A0 <= ord(ch) <= 0x16FF]
            if w:
                out.append(w)
    return out


def wvr(words, lex, skip_short=False):
    """Fraction of rune-words that are lexicon words; optionally ignoring len<=2."""
    from lp.gematria import runes_to_indices
    hit = tot = 0
    per = collections.Counter()
    for w in words:
        idx = tuple(runes_to_indices(''.join(w)))
        idx = tuple(i for i in idx if i != F_IDX)
        if not idx:
            continue
        L = len(idx)
        if skip_short and L <= 2:
            continue
        tot += 1
        per[L] += 1
        if idx in lex:
            hit += 1
    return (hit / tot if tot else 0.0), hit, tot


def main():
    lex = build_lexicon()
    print(f"lexicon: {len(lex)} distinct rune-words from {LEX_SOURCES}")
    bylen = collections.Counter(len(k) for k in lex)
    print("  by length: " + ", ".join(f"{k}:{bylen[k]}" for k in sorted(bylen) if k <= 10))

    # --- control: the solved pages, where the words are known to be words ---
    base = os.path.join(HERE, 'relikd')
    for fn in ('solved_0_koan_1.txt', 'solved_0_wisdom.txt', 'solved_0_loss_of_divinity.txt',
               'solved_0_warning.txt'):
        p = os.path.join(base, fn)
        if not os.path.exists(p):
            continue
        text = open(p, encoding='utf-8').read()
        w = split_words_runes(text)
        r, hit, tot = wvr(w, lex)
        r2, hit2, tot2 = wvr(w, lex, skip_short=True)
        print(f"\n  {fn:34s} WVR {100*r:5.1f}% ({hit}/{tot})   len>2: {100*r2:5.1f}% ({hit2}/{tot2})")

    # --- the unkeyed ciphertext ---
    txt = open(os.path.join(DATA, 'krisyotam_runes.txt'), encoding='utf-8').read()
    cw = split_words_runes(txt)
    r, hit, tot = wvr(cw, lex)
    r2, hit2, tot2 = wvr(cw, lex, skip_short=True)
    print(f"\n  LP2 ciphertext as printed          WVR {100*r:5.1f}% ({hit}/{tot})   "
          f"len>2: {100*r2:5.1f}% ({hit2}/{tot2})")

    # --- null: random rune streams with the same word lengths ---
    rng = random.Random(193)
    lens = [len(w) for w in cw]
    rs, rs2 = [], []
    for _ in range(30):
        rw = [[ALPHABET[rng.randrange(NRUNE)] for _ in range(L)] for L in lens]
        a, _, _ = wvr(rw, lex)
        b, _, _ = wvr(rw, lex, skip_short=True)
        rs.append(a)
        rs2.append(b)
    rs.sort(); rs2.sort()
    print(f"  null (30 random streams)           WVR median {100*rs[15]:5.1f}%  "
          f"max {100*rs[-1]:5.1f}%   len>2 median {100*rs2[15]:5.1f}% max {100*rs2[-1]:5.1f}%")
    print("\n  READ: a true decryption must lift len>2 WVR well above the random max,")
    print("  and the solved pages show what 'lifted' looks like on this instrument.")


if __name__ == '__main__':
    sys.exit(main())
