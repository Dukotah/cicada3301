"""Lane 200 -- "the primes are sacred": is there prime-sum structure in the author's own plaintext?

Page 05 says, in the clear: "SOME WISDOM THE PRIMES ARE SACRED THE TOTIENT FUNCTION IS SACRED ALL
THINGS SHOULD BE ENCRYPTED". Lane 199 found the PLAINTEXT parable has prime Gematria sums for all
three of its sentences (1259, 1031, 1229) plus its label (449) -- a 1-in-352 coincidence if accidental.
If the author treats primes as sacred, the habit should not stop at the last page.

Why this is measurable. Word boundaries are preserved by the cipher (lane 192); the five solved pages
have no interrupters (`n_interrupters: 0` for all five), so their cipher is a *bijection* and the
ciphertext's own word segmentation carries straight onto the plaintext. The plaintexts in
SOLVED-PAGES.json are truncated (page 1 gives 184 runes against 262 in the corpus), so this lane
re-derives each full plaintext by trying the method the file records -- atbash on/off x shift 0..28 --
and accepting only the decode that reproduces the recorded transliteration prefix. That self-check is
the point: no plaintext enters the statistic without having been verified against known truth.

Two questions follow:
  * do the solved pages' word sums come out prime more often than shuffling the same runes within the
    same word lengths? (mechanism, and language-independent)
  * if yes, the property is an *oracle for candidate decryptions* -- a proposed plaintext could be
    checked by arithmetic instead of by English scoring.

Inputs: SOLVED-PAGES.json, data/krisyotam_runes.txt, analysis/campaign18_skip/skipdecode.py (eng->index),
lp.gematria (index <-> rune <-> transliteration <-> prime).
"""
import json
import os
import random
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
LP = os.path.dirname(HERE)
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(LP, "src"))
sys.path.insert(0, os.path.join(LP, "analysis", "campaign18_skip"))

import skipdecode as sk  # noqa: E402
from lane_199_parable_arithmetic import RUNE_PRIME, is_prime  # noqa: E402
from lp.gematria import GEMATRIA  # noqa: E402

N = 29
RUNE_OF = {int(r[0]): r[1] for r in GEMATRIA}
TRANS_OF = {int(r[0]): r[2] for r in GEMATRIA}
PRIME_OF_IDX = {int(r[0]): int(r[3]) for r in GEMATRIA}
PLAINTEXT_SLOT = 56


def corpus_chunks():
    return open(os.path.join(LP, "data", "krisyotam_runes.txt"), encoding="utf-8").read().split("%")


def words_raw(chunk):
    """Words exactly as the transcription separates them: '-' and '.' both end a word."""
    out, cur = [], []
    for ch in chunk:
        if ch in RUNE_PRIME:
            cur.append(ch)
        elif cur:
            out.append("".join(cur))
            cur = []
    if cur:
        out.append("".join(cur))
    return out


def decode(cipher_idx, atbash, shift):
    out = []
    for i in cipher_idx:
        j = (N - 1 - i) if atbash else i
        out.append((j + shift) % N)
    return out


def translit(idx_list):
    return "".join(TRANS_OF[i] for i in idx_list)


def find_method(world, prefix):
    """Try atbash x shift and return the (atbash, shift) whose plaintext starts like the record."""
    for atb in (0, 1):
        for sh in range(N):
            if translit(decode(world, atb, sh)).startswith(prefix[:24]):
                return atb, sh
    return None


def main():
    chunks = corpus_chunks()
    solved = json.load(open(os.path.join(LP, "SOLVED-PAGES.json"), encoding="utf-8"))["pages"]

    print(f"{'page':>16} {'slot':>4} {'words':>6} {'runes':>6} {'method':>16} "
          f"{'prime sums':>10} {'%':>6} {'null med':>8} {'p95':>4} {'p':>6}")
    pooled_w = pooled_p = 0
    pooled_null_med = []
    for p in solved:
        page = int("".join(c for c in p["page_label"] if c.isdigit()))
        slot = page - 1
        ws = words_raw(chunks[slot])
        world = [[i for i in range(N) for _ in range(1)] for _ in range(0)]  # placeholder, unused
        # cipher indices, word by word
        cipher_words = []
        for w in ws:
            cipher_words.append([index_of_rune(ch) for ch in w])
        flat = [i for w in cipher_words for i in w]
        hit = find_method(flat, p["plaintext_transliteration"].upper())
        if hit is None:
            print(f"{p['page_label']:>16} {slot:>4}  -- no atbash/shift reproduces the recorded prefix")
            continue
        atb, sh = hit
        plain_words = [decode(w, atb, sh) for w in cipher_words]
        lens = [len(w) for w in plain_words]
        sums = [sum(PRIME_OF_IDX[i] for i in w) for w in plain_words]
        obs = sum(is_prime(s) for s in sums)

        # null: shuffle runes within the page, same word lengths
        flat_plain = [i for w in plain_words for i in w]
        pool = list(flat_plain)
        r = random.Random(31 + slot)
        sims = []
        for _ in range(200):
            r.shuffle(pool)
            k, c = 0, 0
            for L in lens:
                if is_prime(sum(PRIME_OF_IDX[i] for i in pool[k:k + L])):
                    c += 1
                k += L
            sims.append(c)
        sims.sort()
        rank = sum(1 for v in sims if v < obs)
        pooled_w += len(lens)
        pooled_p += obs
        pooled_null_med.append(sims[100])
        print(f"{p['page_label']:>16} {slot:>4} {len(lens):>6} {len(flat):>6} "
              f"{'atbash+' if atb else ''}shift+{sh:<3} {obs:>10} {100.0 * obs / len(lens):5.1f}% "
              f"{sims[100]:>8} {sims[190]:>4} {(200 - rank) / 200:6.3f}")

    print(f"\npooled: {pooled_p}/{pooled_w} = {100.0 * pooled_p / max(1, pooled_w):.1f} % of word sums prime"
          f"  (sum of per-page null medians: {sum(pooled_null_med)})")

    print("\nnatural-rate control (English prose -> runes, split by its own word lengths):")
    for name in ("self_reliance.txt", "mabinogion.txt"):
        path = os.path.join(LP, "data", "keys", name)
        if not os.path.exists(path):
            print(f"  {name}: missing")
            continue
        txt = open(path, encoding="utf-8", errors="ignore").read()[2000:42000]
        words = [w for w in "".join(c if c.isalpha() else " " for c in txt).split() if w][:600]
        tot = pr = 0
        for w in words:
            idx = sk.eng_to_idx(w)
            if not idx:
                continue
            tot += 1
            pr += is_prime(sum(PRIME_OF_IDX[i] for i in idx))
        print(f"  {name}: {pr}/{tot} = {100.0 * pr / max(1, tot):.1f} %")

    par = words_raw(chunks[PLAINTEXT_SLOT])
    psums = [sum(RUNE_PRIME[c] for c in w) for w in par]
    print(f"\nparable (page 57, plaintext): {len(par)} words, {sum(is_prime(s) for s in psums)} prime "
          f"({100.0 * sum(is_prime(s) for s in psums) / len(par):.1f} %)")


def index_of_rune(ch):
    for i, r in RUNE_OF.items():
        if r == ch:
            return i
    raise KeyError(ch)


if __name__ == "__main__":
    sys.exit(main())
