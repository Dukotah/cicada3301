"""q19: the acrostic sequence test that the per-symbol z in lane 68 cannot do.

Lane 68 showed that LP2's line-initial distribution is more concentrated than its body in both halves of the
book, and that no single-symbol forcing clears a multiple-testing bar.  An acrostic would not show up that
way: a message spelled by the line initials is a *sequence*, and its evidence is whether the sequence reads
as text, not whether one symbol is over-represented.

So: take the line initials (594 runes) and the word initials (3,316 runes), score them with the project's own
quadgram model in the project's own index convention, and compare against shuffles of the same multiset -- a
shuffle keeps the marginal exactly, so what is tested is order and nothing else.

The plant is real English cut to the same length.  If the instrument cannot separate it at 594 letters, the
null is uninformative and gets reported as such, not as a negative.

Usage: py -3 lane_q19_acrostic.py [nshuffle]
"""
import os
import random
import statistics
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import lane_continuous2 as lc          # noqa: E402  (repo path setup)
import skipdecode as sk                # noqa: E402
from lp import gematria as gp, score as sc   # noqa: E402

RUNE_LO, RUNE_HI = 0x16A0, 0x16F1


def parse_chars(path):
    """Pages -> lines -> words, as rune characters, with the file's own separators."""
    pages, lines, line, word = [], [], [], []
    for ch in open(path, encoding="utf-8", errors="replace").read():
        if RUNE_LO <= ord(ch) < RUNE_HI:
            word.append(ch)
        else:
            if word:
                line.append(word)
                word = []
            if ch == "/":
                if line:
                    lines.append(line)
                line = []
            elif ch == "%":
                if line:
                    lines.append(line)
                line = []
                if lines:
                    pages.append(lines)
                lines = []
    if line:
        lines.append(line)
    if lines:
        pages.append(lines)
    return pages


def to_idx(chars):
    return [gp.runes_to_indices(c)[0] for c in chars if gp.runes_to_indices(c)]


def main():
    nsh = int(sys.argv[1]) if len(sys.argv) > 1 else 300
    pages = parse_chars(os.path.join(HERE, "..", "data", "krisyotam_runes.txt"))[:-2]
    q = sc.default()
    rng = random.Random(3301)

    line_init = [ln[0][0] for pg in pages for ln in pg if ln and ln[0]]
    word_init = [w[0] for pg in pages for ln in pg for w in ln if w]
    print(f"line initials {len(line_init)}, word initials {len(word_init)}")

    txt = open(os.path.join(lc.LP, "data", "keys", "self_reliance.txt"),
               encoding="utf-8", errors="ignore").read()
    eng_all = sk.eng_to_idx(txt)

    for name, chars in (("line initials", line_init), ("word initials", word_init)):
        seq = to_idx(chars)
        s = q.score_norm(sk.idx_to_trans(seq))
        nulls = []
        perm = list(seq)
        for _ in range(nsh):
            rng.shuffle(perm)
            nulls.append(q.score_norm(sk.idx_to_trans(perm)))
        mu, sd = statistics.fmean(nulls), statistics.pstdev(nulls)
        z = (s - mu) / sd if sd else float("nan")
        off = rng.randrange(0, len(eng_all) - len(seq) - 1)
        plant = q.score_norm(sk.idx_to_trans(eng_all[off:off + len(seq)]))
        pz = (plant - mu) / sd if sd else float("nan")
        top = sorted(nulls)[int(0.99 * len(nulls))]
        print(f"\n{name} (n={len(seq)}): score/char {s:.4f}")
        print(f"  shuffle null {mu:+.4f} +- {sd:.4f}, 99th {top:+.4f}  -> z {z:+.2f}")
        print(f"  plant (English, same length) {plant:+.4f} -> {pz:+.1f} sigma")
        print(f"  verdict: {'SUPPORTED' if (s > top and pz > 3) else 'not supported'}"
              f"   (instrument {'separates' if pz > 3 else 'DOES NOT separate'} at this length)")
        print(f"  first 60 runes: {''.join(chars[:60])}")
    print("\n  rule fixed before looking: the acrostic is supported only if the initials beat the shuffle's")
    print("  99th percentile AND the plant separates at this length.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
