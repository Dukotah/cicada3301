"""Lane 201 -- can the solved pages be located in the transcription at all? An affine sweep with the
word-validity instrument.

Lane 200 left a blocker: `SOLVED-PAGES.json` records five solved pages with their plaintexts and their
methods (`atbash+shift+k`), yet no corpus slot contains them -- the plaintext rune counts appear among
no slot counts, and no affine map at any offset reproduces a recorded prefix. Before recording that as
a transcription defect, one hypothesis has to be eliminated: that the pages *are* in the corpus, under
one of the 58 affine maps (atbash on/off x shift 0..28), and lane 200 simply compared the wrong thing
(it compared ciphertext to plaintext position by position, which any single rune-identity difference
between the two transcription conventions would break).

The instrument here is the one from lane 193, which does not care about rune identity *conventions*: it
decodes each slot under each map and asks what fraction of the resulting words are real words from a
16k lexicon. A solved page sitting in the corpus under any affine map will light up at 40-90 %; the
ciphertext sits at ~1 %; and the plaintext PARABLE page is the positive control at ~54 %.

Script: this file. Depends on `analysis/lane_193_word_validity.py`.
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
LP = os.path.dirname(HERE)
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(LP, "src"))

from lane_193_word_validity import build_lexicon, split_words_runes, wvr  # noqa: E402
from lp.gematria import GEMATRIA  # noqa: E402

N = 29
ALPHABET = [r for (_, r, _, _) in GEMATRIA]
PLAINTEXT_SLOT = 56


def main():
    lex = build_lexicon()
    chunks = open(os.path.join(LP, "data", "krisyotam_runes.txt"), encoding="utf-8").read().split("%")
    print(f"lexicon {len(lex)} rune-words; {len(chunks)} slots; 58 maps per slot\n")

    # positive control: the plaintext page, unmapped
    w = split_words_runes(chunks[PLAINTEXT_SLOT])
    print(f"control (slot {PLAINTEXT_SLOT}, plaintext, no map): WVR {wvr(w, lex, skip_short=True)[0]:.3f}")

    results = []
    for si, chunk in enumerate(chunks):
        if si == PLAINTEXT_SLOT:
            continue
        for atb in (0, 1):
            for sh in range(N):
                out = []
                for ch in chunk:
                    if 0x16A0 <= ord(ch) <= 0x16FF and ch in ALPHABET:
                        i = (N - 1 - ALPHABET.index(ch)) if atb else ALPHABET.index(ch)
                        out.append(ALPHABET[(i + sh) % N])
                    else:
                        out.append(ch)
                v, hit, tot = wvr(split_words_runes("".join(out)), lex, skip_short=True)
                if tot >= 8:
                    results.append((v, hit, tot, si, atb, sh))

    results.sort(reverse=True)
    print(f"\n{'WVR':>6} {'hit':>4} {'tot':>4} {'slot':>4} {'map':>12}")
    for v, hit, tot, si, atb, sh in results[:15]:
        print(f"{v:6.3f} {hit:4d} {tot:4d} {si:4d} {'atbash+' if atb else ''}shift+{sh:<3}")

    print("\nper-slot best WVR (all 57 slots):")
    best = {}
    for v, hit, tot, si, atb, sh in results:
        if si not in best:
            best[si] = (v, atb, sh)
    for si in range(len(chunks)):
        if si == PLAINTEXT_SLOT or si not in best:
            continue
        v, atb, sh = best[si]
        print(f"  slot {si:2d}: best WVR {v:.3f} ({'atbash+' if atb else ''}shift+{sh})")

    vals = sorted(v for v, *_ in results)
    print(f"\nall-slot all-map WVR distribution: median {vals[len(vals) // 2]:.3f}, "
          f"p99 {vals[int(0.99 * len(vals))]:.3f}, max {vals[-1]:.3f}")


if __name__ == "__main__":
    sys.exit(main())
