"""Lane 327: the anti-repeat rule measured on ground truth - the book's own Vigenere pages.

Every decoder in this map assumes something nobody has watched happen: that when the encipherer is about
to write a rune equal to the one before, it re-draws, and that the re-draw costs a key step (K-COR-53,
K-COR-54).  On the unsolved pages the key is unknown, so the assumption cannot be checked.  On the two
Vigenere pages it can: the plaintext is in the corpus, the key is FIRFUMFERENFE, and lane 285 verified
that `c = p + shift` with the literal-F escape reproduces the transcription exactly, rune for rune.  If
that reconstruction is exact, then every repeat opportunity in it is visible, and so is what the
encipherer actually wrote.

Three things are counted here:
  * how often the reconstruction puts two equal runes side by side, against 1/29 of the positions;
  * whether any of those positions are the F-escape positions, where the plaintext letter is copied
    verbatim and an adjacency can be created by the escape rather than by arithmetic;
  * what the page looks like at those positions in the transcription - which, if the reconstruction is
    exact, is simply the same rune.

The answer decides whether the anti-repeat apparatus is book-wide or belongs to the unsolved block
alone, and that is a fact about the generator rather than about a search.
"""
import json
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import lane_277_master_gpos as m277  # noqa: E402
import lane_285_vigenere_check as m285  # noqa: E402

N = 29
Q = 0.763
CORPUS_RATIO = 0.2372      # K-COR-68, inside words, measured on the unsolved pages


def main():
    pages = m277.parse_master()
    IDX = m277.IDX
    c = [IDX[ch] for ch in pages[12]] + [IDX[ch] for ch in pages[13]]
    plain = m285.corpus_plaintext()
    p = m285.to_idx(plain)

    enc, s, skipped, esc = [], 0, 0, []
    for x in p:
        if x == 0:
            enc.append(0)
            esc.append(len(enc) - 1)
            skipped += 1
        else:
            enc.append((x + m285.KEY[s % len(m285.KEY)]) % 29)
            s += 1

    out = {"cipher_runes": len(c), "rebuilt_runes": len(enc), "exact": enc == c,
           "key": m285.KEY, "F_escape_positions": len(esc)}

    a = np.array(enc, dtype=np.int32)
    eq = np.where(a[:-1] == a[1:])[0]
    n_pairs = len(a) - 1
    expected = n_pairs / N
    out["repeat_opportunities"] = {
        "adjacent_pairs": int(n_pairs), "equal": int(len(eq)),
        "expected_uniform": round(float(expected), 2),
        "ratio": round(len(eq) / expected, 3) if expected else None,
        "positions": [int(i) for i in eq]}
    esc_set = set(esc)
    out["repeat_opportunities"]["equal_touching_F_escape"] = [
        int(i) for i in eq if i in esc_set or (i + 1) in esc_set]

    # the same count on the transcription, which is exact by construction if the claim holds
    b = np.array(c[:len(enc)], dtype=np.int32)
    out["transcription_matches_rebuild"] = bool((a == b).all())
    out["repeats_in_transcription"] = int((b[:-1] == b[1:]).sum())

    # what the plaintext looks like at those positions: a doubled plaintext letter is impossible in
    # English beyond a handful of cases, so a repeat that is NOT a doubled plaintext letter is a repeat
    # the encipherer accepted
    doubled_plain = []
    for i in eq:
        if i + 1 < len(p) and p[i] == p[i + 1]:
            doubled_plain.append(int(i))
    out["repeat_opportunities"]["equal_with_doubled_plaintext"] = doubled_plain
    out["ratio_against_unsolved_corpus"] = round(len(eq) / expected / CORPUS_RATIO, 3) if expected else None

    print(json.dumps(out, ensure_ascii=False, indent=1), flush=True)
    with open(os.path.join(m277.LP, "analysis", "lane_327_known_repeats.json"), "w",
              encoding="utf-8") as fh:
        json.dump(out, fh, ensure_ascii=False, indent=1)


if __name__ == "__main__":
    main()
