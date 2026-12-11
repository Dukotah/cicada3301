"""Lane 204 -- is the deletion class (`vdelete`) instrumentable cheaply? Two answers, one of them useful.

Lane 196 measured every sweep here at power **0.000** on a construction that deletes ~18.7 % of the
material; upstream's round 48 lists deletion among the four mechanisms it cannot tell apart. Lane 203
showed the metric half is viable (a word with letters removed is still a subsequence of its original,
0.449 vs 0.036 at length 4). This lane asks the decoder half: can a *cheap, per-word* search recover the
alignment?

The construction (lane 196's plant): a dropped rune takes its plaintext rune **and** its key symbol, so the
ciphertext is the same stream with holes and one keystream index serves both plaintext and key. Two
measurements decide the question:

  1. **ceiling** -- decode with the TRUE alignment and score the result. This is the best any decoder could
     do, and it says whether the class carries a signal at all;
  2. **cheap per-word search** -- let each word pick its own advance pattern (0-2 skipped keystream runes)
     and score it, against the same procedure on 200 wrong keys. This is the only version that would cost
     nothing on the GPU.

One trap is worth recording because it looked like a working instrument for ten minutes: exact-match
scoring of the recovered words is *structurally* zero, since 19 % of the letters are missing by
construction. The recovered word is a subsequence, never the word. So the ceiling here is computed with
lane 203's subsequence metric, and the lexicon is inverted into subsequence sets (per target length) so the
test stays fast: for a query of length L, a match is a member of a precomputed set built from lexicon words
of length L..floor(1.35 L).
"""
import itertools
import os
import random
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
LP = os.path.dirname(HERE)
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(LP, "src"))
sys.path.insert(0, os.path.join(LP, "analysis", "campaign18_skip"))

import skipdecode as sk  # noqa: E402
from lane_196_power_audit import keys_host  # noqa: E402

N = 29
DELTA = 0.187
TRUTH = 200001
NULLS = 120
LEX_SOURCES = ["kjv.txt", "keys/mabinogion.txt", "keys/self_reliance.txt"]
MINLEN, MAXLEN = 4, 6
RATIO = 1.35


def build_subseq_index():
    """(length of query, length of target) -> set of subsequences of that target length."""
    targets = {}
    for rel in LEX_SOURCES:
        p = os.path.join(LP, "data", rel)
        if not os.path.exists(p):
            continue
        for w in re.findall(r"[A-Za-z]+", open(p, encoding="utf-8", errors="ignore").read()):
            idx = tuple(sk.eng_to_idx(w.upper()))
            if MINLEN <= len(idx) <= int(MAXLEN * RATIO) + 1:
                targets[idx] = True
    index = {}
    for idx in targets:
        T = len(idx)
        for L in range(MINLEN, MAXLEN + 1):
            if L <= T <= int(L * RATIO) + 1:
                bucket = index.setdefault((L, T), set())
                for sub in itertools.combinations(idx, L):
                    bucket.add(sub)
    return index, len(targets)


def subseq_match(word, index):
    L = len(word)
    w = tuple(word)
    for (Lq, T), bucket in index.items():
        if Lq == L and w in bucket:
            return True
    return False


def plaintext_words(nwords, seed=11):
    r = random.Random(seed)
    txt = open(os.path.join(LP, "data", "keys", "mabinogion.txt"), encoding="utf-8", errors="ignore").read()
    words = []
    for w in re.findall(r"[A-Za-z]+", txt):
        idx = tuple(sk.eng_to_idx(w.upper()))
        if MINLEN <= len(idx) <= MAXLEN:
            words.append(idx)
    start = r.randrange(0, max(1, len(words) - nwords - 1))
    return words[start:start + nwords]


def plant(words, K, delta=DELTA, seed=7):
    """Word-aware vdelete; returns ciphertext words and the deletion mask of each."""
    r = random.Random(seed)
    j = 0
    C_words, gaps = [], []
    for w in words:
        surv, g = [], []
        for p in w:
            if r.random() < delta:
                j += 1
                g.append(1)
                continue
            surv.append((p + int(K[j])) % N)
            j += 1
            g.append(0)
        if surv:
            C_words.append(surv)
            gaps.append(g)
    return C_words, gaps


def ceiling(C_words, gaps, K, index):
    j = hit = 0
    for w, g in zip(C_words, gaps):
        out, t = [], 0
        for c in w:
            while t < len(g) and g[t] == 1:
                j += 1
                t += 1
            out.append((c - int(K[j])) % N)
            j += 1
            t += 1
        # trailing deletions still consumed keystream symbols, and forgetting them makes every later word
        # decode at the wrong offset -- which is exactly the bug that made this ceiling read 0.010.
        while t < len(g) and g[t] == 1:
            j += 1
            t += 1
        hit += subseq_match(out, index)
    return hit / len(C_words), hit, len(C_words)


def per_word_search(C_words, K, index, max_skips=2):
    """Each word independently picks an advance pattern; cursor reset to the no-deletion alignment on a miss."""
    j = hit = 0
    for w in C_words:
        L = len(w)
        found = False
        for skips in range(max_skips + 1):
            for pos in itertools.combinations(range(L), skips):
                pat = [1] * L
                for q in pos:
                    pat[q] = 2
                jj, out = j, []
                for a, c in zip(pat, w):
                    jj += a - 1
                    out.append((c - int(K[jj])) % N)
                    jj += 1
                if subseq_match(out, index):
                    found = True
                    break
            if found:
                break
        hit += found
        j += L
    return hit / len(C_words), hit, len(C_words)


def main():
    index, n_targets = build_subseq_index()
    print(f"lexicon targets {n_targets}; subsequence index {sum(len(v) for v in index.values())} entries")
    words = plaintext_words(300)
    print(f"plant over {len(words)} words ({sum(len(w) for w in words)} runes), delta {DELTA}")

    m = 6000
    K_true = keys_host(TRUTH, 1, m)[0]
    C_words, gaps = plant(words, K_true)
    print(f"ciphertext {len(C_words)} words ({sum(len(w) for w in C_words)} runes, "
          f"kept {sum(len(w) for w in C_words) / sum(len(w) for w in words):.3f})")

    c_rate, c_hit, c_tot = ceiling(C_words, gaps, K_true, index)
    print(f"\nCEILING (true alignment, subsequence metric): {c_hit}/{c_tot} = {c_rate:.3f}")

    t_rate, t_hit, t_tot = per_word_search(C_words, K_true, index)
    print(f"per-word search, true key: {t_hit}/{t_tot} = {t_rate:.3f}")

    nulls = []
    for K0 in keys_host(999000, NULLS, m):
        nulls.append(per_word_search(C_words, K0, index)[0])
    nulls.sort()
    p95 = nulls[int(0.95 * NULLS)]
    above = sum(1 for v in nulls if v >= t_rate)
    print(f"per-word search, {NULLS} null keys: median {nulls[NULLS // 2]:.3f}, p95 {p95:.3f}, "
          f"max {nulls[-1]:.3f}")
    print(f"nulls reaching the true key's rate: {above}/{NULLS}")

    print(f"\nVERDICT"
          f"\n  signal exists?        {'YES' if c_rate > 0.30 else 'NO'} (ceiling {c_rate:.3f})"
          f"\n  cheap route works?    {'YES' if above == 0 and t_rate > p95 else 'NO'} "
          f"(true {t_rate:.3f} vs null p95 {p95:.3f})")


if __name__ == "__main__":
    sys.exit(main())
