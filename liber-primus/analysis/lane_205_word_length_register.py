"""Lane 205 -- whose word lengths are these? A register test that every English-register null depends on.

Word boundaries are preserved by this cipher (lane 192), so the ciphertext's word-length distribution *is*
the plaintext's: whatever the keystream does, the sequence of word lengths survives untouched. That makes
one assumption behind nearly every negative in this project directly testable, without a key:

    is the plaintext of the 55 enciphered pages English prose?

If the lengths look like English prose, the English-register bars are the right bars. If they look like
something else -- a word list, a different language, an acronym stream, a text with far more short
function words -- then every "0 flags" produced with an English scorer is bounded by an assumption that
the data itself does not support.

Method: tokenise LP2 and three English corpora with the *same* rule, compare length distributions by total
variation distance and chi-square, and calibrate both against a within-corpus resampling null (so the test
answers "is the difference bigger than English's own page-to-page variation", not "is it bigger than
sampling noise"). Also reported per page, because a handful of pages with a very different profile would be
a lead rather than a nuisance.

Tokenisation matters and is stated explicitly: the corpus uses `-` as the word separator and `.` as
punctuation. Treating `.` as a separator too splits a few words at sentence boundaries; both variants are
reported so a later reader can see the difference rather than inherit it.
"""
import collections
import os
import random
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
LP = os.path.dirname(HERE)
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(LP, "src"))

from lane_199_parable_arithmetic import RUNE_PRIME  # noqa: E402

CORPORA = ["data/kjv.txt", "data/keys/mabinogion.txt", "data/keys/self_reliance.txt"]
MAXLEN = 12
PLAINTEXT_SLOT = 56


def lp2_words(chunk):
    """Words of a slot, with '.' also treated as a separator."""
    out, cur = [], []
    for ch in chunk:
        if ch in RUNE_PRIME:
            cur.append(ch)
        elif cur:
            out.append(len(cur))
            cur = []
    if cur:
        out.append(len(cur))
    return out


def lp2_words_dash_only(chunk):
    out, cur = [], []
    for ch in chunk:
        if ch in RUNE_PRIME:
            cur.append(ch)
        elif ch == ".":
            continue                     # '.' is punctuation, not a separator in this variant
        elif cur:
            out.append(len(cur))
            cur = []
    if cur:
        out.append(len(cur))
    return out


def english_words(path, limit=200_000):
    import re
    txt = open(path, encoding="utf-8", errors="ignore").read()
    return [len(w) for w in re.findall(r"[A-Za-z]+", txt)][:limit]


def dist(lengths):
    c = collections.Counter(min(L, MAXLEN) for L in lengths)
    n = sum(c.values())
    return [c.get(L, 0) / n for L in range(1, MAXLEN + 1)], n


def tvd(p, q):
    return 0.5 * sum(abs(a - b) for a, b in zip(p, q))


def chi2(p_counts, q_probs, n):
    """Pearson statistic of the observed counts against the reference distribution."""
    s = 0.0
    for k, (c, q) in enumerate(zip(p_counts, q_probs), start=1):
        e = q * n
        if e > 0:
            s += (c - e) ** 2 / e
    return s


def main():
    raw = open(os.path.join(LP, "data", "krisyotam_runes.txt"), encoding="utf-8").read()
    slots = raw.split("%")

    per_page = [lp2_words(c) for i, c in enumerate(slots) if i != PLAINTEXT_SLOT]
    all_lp2 = [L for w in per_page for L in w]
    lp2_p, lp2_n = dist(all_lp2)
    dash_only = [L for i, c in enumerate(slots) if i != PLAINTEXT_SLOT for L in lp2_words_dash_only(c)]

    print(f"LP2: {lp2_n} words, mean {sum(all_lp2) / lp2_n:.3f} "
          f"(dash-only tokenisation: {len(dash_only)} words, mean {sum(dash_only) / len(dash_only):.3f})")
    print(f"{'len':>4} " + " ".join(f"{L:>6}" for L in range(1, MAXLEN + 1)))
    print(f"{'LP2':>4} " + " ".join(f"{100 * p:6.2f}" for p in lp2_p))

    refs = {}
    print()
    for rel in CORPORA:
        p = os.path.join(LP, rel)
        if not os.path.exists(p):
            print(f"{rel}: missing")
            continue
        wl = english_words(p)
        q, n = dist(wl)
        refs[rel] = (q, n, wl)
        print(f"{os.path.basename(rel):>16} {n:>6} words, mean {sum(wl) / n:.3f}")
        print(f"{'':>16} " + " ".join(f"{100 * x:6.2f}" for x in q))

    print(f"\n{'reference':>16} {'TVD':>7} {'chi2':>9} {'df':>4} {'resample p95 chi2':>18} {'null p95 TVD':>13}")
    counts_lp2 = [max(1, int(round(p * lp2_n))) for p in lp2_p]
    for rel, (q, n, wl) in refs.items():
        observed_chi2 = chi2(counts_lp2, q, lp2_n)
        observed_tvd = tvd(lp2_p, q)
        # null: split the reference corpus into LP2-sized chunks and compare chunks to the whole
        rng = random.Random(3301)
        chi2s, tvds = [], []
        for _ in range(300):
            sample = [rng.choice(wl) for _ in range(lp2_n)]
            sp, _ = dist(sample)
            sc = [max(1, int(round(x * lp2_n))) for x in sp]
            chi2s.append(chi2(sc, q, lp2_n))
            tvds.append(tvd(sp, q))
        chi2s.sort()
        tvds.sort()
        print(f"{os.path.basename(rel):>16} {observed_tvd:7.4f} {observed_chi2:9.1f} {MAXLEN - 1:4d} "
              f"{chi2s[int(0.95 * len(chi2s))]:18.1f} {tvds[int(0.95 * len(tvds))]:13.4f}")

    print(f"\npage-level outliers (TVD of a page's own lengths against the pooled LP2 distribution, "
          f"pages with >= 40 words):")
    rows = []
    for i, w in enumerate(per_page):
        if len(w) < 40:
            continue
        p, _ = dist(w)
        rows.append((tvd(p, lp2_p), i, len(w), sum(w) / len(w)))
    rows.sort(reverse=True)
    for v, i, n, mean in rows[:8]:
        print(f"  slot {i:2d}: TVD {v:.4f}, {n:3d} words, mean {mean:.2f}")
    if rows:
        vals = sorted(r[0] for r in rows)
        print(f"  typical page TVD: median {vals[len(vals) // 2]:.4f}, p95 {vals[int(0.95 * len(vals))]:.4f}")


if __name__ == "__main__":
    sys.exit(main())
