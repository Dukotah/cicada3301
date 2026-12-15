"""C24 tier 2 (java.util.Random, NO crib): make your own crib from the printed word marks, then run the tier-1 lattice.

    python challenges/examples/c24_tier2_wordcrib.py --dev-seed 1 [--guesses 40]

The tiers print word marks, as LP2 does. A printed word of >= 12 runes is a long English word, and long words
are few: guess it from a frequency-ranked dictionary of words with the same rune length, take the guess as a
12-16 rune crib, and hand it to c24_tier1_attack.Solver (the same one-LLL hidden-number lattice). Guesses go
breadth-first by rank over every long word in the tier, so the cheapest guesses everywhere are tried first.
A candidate state is confirmed by the checker's own exact block-0 test after stepping back over the unknown
number of key skips before the word. The dictionary is built from repo dev texts that are NOT the plaintext
(Mill, On Liberty + Shelley, Frankenstein); a sealed tier's plaintext is a different book again.
"""
import argparse
import collections
import os
import random
import re
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "c24"))
sys.path.insert(0, os.path.join(HERE, ".."))
sys.path.insert(0, HERE)
import generators as G  # noqa: E402
import tierlib as T  # noqa: E402
import _heavy as H  # noqa: E402
import c24_tier1_attack as A  # noqa: E402

MINLEN, MAXEQ = 12, 16


def dictionary():
    cnt = collections.defaultdict(collections.Counter)
    for p in (H.DEV_ENGLISH[1], H.DEV_ENGLISH[3]):
        for s in T.text_sentences(H.read_text(p)):
            for w in s:
                if len(w) >= MINLEN:
                    cnt[len(w)][tuple(w)] += 1
    return {L: [list(w) for w, _ in c.most_common()] for L, c in cnt.items()}


def printed_words(text):
    """(start position, length) of every printed word, from the transcription marks."""
    out, pos = [], 0
    for tok in re.split(r"[-./%\s]+", text):
        n = len(T.runes_of(tok))
        if n:
            out.append((pos, n))
            pos += n
    return out


def attack(C, text, hashes, guesses=40, log=print):
    t0 = time.time()
    dic = dictionary()
    longw = [(p, n) for p, n in printed_words(text) if n >= MINLEN and n in dic]
    log(f"  {len(longw)} printed words of >= {MINLEN} runes; dictionary sizes "
        f"{ {L: len(v) for L, v in sorted(dic.items())} }")
    solvers, tried = {}, 0
    for r in range(guesses):
        for pos, n in longw:
            if r >= len(dic[n]):
                continue
            neq = min(n, MAXEQ)
            P = dic[n][r][:neq]
            ks = [(C[pos + i] - P[i]) % 29 for i in range(neq)]
            if neq not in solvers:
                solvers[neq] = A.Solver(neq)
            tried += 1
            for X in solvers[neq].solve(ks):
                for s in range(pos // 8 + 60):
                    st = {"generator": "java.util.Random", "state48": G.java_step_back(X, pos + s + 1), "discard": 0}
                    if T.exact_decipher(C[:T.BLOCK], T.keystream(st, 2 * T.BLOCK), hashes[:1])[1] == 1:
                        log(f"  hit: rank-{r + 1} guess {T.latin(P)} at rune {pos} ({s} key skips before it), "
                            f"{tried} guesses, {time.time() - t0:.0f}s")
                        return st, time.time() - t0, tried
    return None, time.time() - t0, tried


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--dev-seed", type=int, required=True)
    ap.add_argument("--guesses", type=int, default=40, help="dictionary ranks tried per long word")
    a = ap.parse_args()
    rec = T.dev_tier(2, a.dev_seed)
    print(f"dev tier 2, seed {a.dev_seed}: {len(rec['cipher'])} runes, no crib")
    st, secs, tried = attack(rec["cipher"], rec["text"], T.block_hashes(rec["plaintext"]), a.guesses)
    if st is None:
        print(f"NO STATE FOUND after {tried} guesses, {secs:.0f}s")
        sys.exit(1)
    print(f"recovered state48 {st['state48']} ({'= the answer' if st['state48'] == rec['state']['state48'] else 'DIFFERS'}) "
          f"in {secs:.0f}s, 1 core")


if __name__ == "__main__":
    random.seed(0)
    main()
