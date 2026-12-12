"""Lane 450: the long-key wall attacked without a search - the unigram-optimal decode of every period.

The map's key-length wall is K-OPEN-19: a repeating key longer than six runes cannot be searched
(29^L keys) and cannot be scored, because a quadgram screen on a 240-rune block with L=40 has six
runes per class and scores noise.  K-INST-62 puts the overfit floor at -15.4 by L=10, so the ladder
stops there.

But one plaintext model is separable: a unigram model scores each residue class independently, so the
best key of *any* length is computable exactly and instantly - for each class, take the shift that
minimises cross-entropy against the book's own English (the twelve cleartext pages).  No search, no
restarts, no overfit floor from restarts: whatever a unigram model can see, it sees at L=40 as well as
at L=4.  What it cannot see is context, and that is the whole question.

So the instrument is measured before it is believed.  A 240-rune cleartext passage is enciphered with
a random key of length 20 and of length 40, and the attack is run on it: if the unigram-optimal decode
of the plant is not more word-like than the same attack on a shuffled block, then a negative on the
corpus says nothing about long keys, only about the model.  The coverage is the map's own lexicon
coverage (phrase_score), which K-INST-58 set at 0.039-0.065 for noise against 0.253 for a real
reading.
"""
import json
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(os.path.dirname(HERE), "src"))
import lane_384_phrase_keys as l384  # noqa: E402
from lane_293_certificate import lexicon  # noqa: E402
from lane_301_phrase_certificate import phrase_score  # noqa: E402

N = 29
IDX = l384.IDX
LMIN, LMAX = 2, 40


def unsolved():
    pages = l384.m277.parse_master()
    known = set(l384.CLEARTEXT) | {2, 3, 13, 14}
    return [n for n in range(1, len(pages) + 1) if n not in known and len(pages[n - 1]) >= 40]


def block(page):
    pages = l384.m277.parse_master()
    return np.asarray([IDX[c] for c in pages[page - 1] if c in IDX], dtype=np.int64)


def cleartext_run(n, seed=0):
    pages = l384.m277.parse_master()
    out = []
    for page in sorted(l384.CLEARTEXT):
        s = pages[page - 1]
        out.extend([IDX[c] for c in s if c in IDX])
        if len(out) >= n:
            break
    return np.asarray(out[:n], dtype=np.int64)


def model():
    """Rune frequencies of the book's own English, smoothed."""
    pages = l384.m277.parse_master()
    cnt = np.ones(N)
    for page in sorted(l384.CLEARTEXT):
        for c in pages[page - 1]:
            if c in IDX:
                cnt[IDX[c]] += 1
    q = cnt / cnt.sum()
    return np.log(q)


def unigram_key(ct, L, logq):
    key = np.empty(L, dtype=np.int64)
    shifts = np.arange(N)
    for r in range(L):
        cl = ct[r::L]
        cnts = np.bincount(cl, minlength=N).astype(float)
        # log-likelihood of shift k: sum_v cnts[v] * logq[(v - k) % N]
        ll = np.array([np.dot(cnts, logq[(np.arange(N) - k) % N]) for k in shifts])
        key[r] = int(np.argmax(ll))
    return key


def decode(ct, key):
    return (ct - key[np.arange(len(ct)) % len(key)]) % N


def coverage(pl, lex):
    return float(phrase_score(l384.translit(pl), lex)["covered"])


def curve(ct, lex, logq, tag, out):
    rows = []
    for L in range(LMIN, LMAX + 1):
        key = unigram_key(ct, L, logq)
        rows.append((L, round(coverage(decode(ct, key), lex), 4)))
    sh = ct.copy()
    np.random.default_rng(450).shuffle(sh)
    null = []
    for L in range(LMIN, LMAX + 1):
        key = unigram_key(sh, L, logq)
        null.append((L, round(coverage(decode(sh, key), lex), 4)))
    out[tag] = dict(rows=rows, null=null)
    best = max(rows, key=lambda r: r[1])
    nb = dict(null)
    excess = best[1] - nb[best[0]]
    print("%-9s best coverage %.4f at L=%2d (null at that L %.4f, excess %+.4f)"
          % (tag, best[1], best[0], nb[best[0]], excess), flush=True)
    return best, excess


def main():
    lex = lexicon()
    logq = model()
    path = os.path.join(HERE, "lane_450_unigram_key.json")
    out = json.load(open(path)) if os.path.exists(path) else {}

    if "plant" not in out:
        plant_rows = {}
        for L in (20, 40):
            rng = np.random.default_rng(4500 + L)
            pt = cleartext_run(240, seed=L)
            key = rng.integers(0, N, size=L)
            ct = (pt + key[np.arange(len(pt)) % L]) % N
            attacked = decode(ct, unigram_key(ct, L, logq))
            truth = coverage(pt, lex)
            rec = dict(true_coverage=round(truth, 4), attacked_coverage=round(coverage(attacked, lex), 4),
                       key_hits=int(np.sum(unigram_key(ct, L, logq) == key)))
            plant_rows[str(L)] = rec
            print("plant L=%2d: true reading covers %.4f, unigram attack recovers %.4f, %d of %d key runes exact"
                  % (L, truth, rec["attacked_coverage"], rec["key_hits"], L), flush=True)
        out["plant"] = plant_rows
        with open(path, "w") as fh:
            json.dump(out, fh, indent=2, sort_keys=True)
            fh.write("\n")

    for page in unsolved():
        if str(page) in out:
            continue
        curve(block(page), lex, logq, str(page), out)
        with open(path, "w") as fh:
            json.dump(out, fh, indent=2, sort_keys=True)
            fh.write("\n")

    excesses = []
    bests = []
    for k, v in out.items():
        if k == "plant":
            continue
        nb = dict(v["null"])
        best = max(v["rows"], key=lambda r: r[1])
        bests.append((best[1], k, best[0]))
        excesses.append(best[1] - nb[best[0]])
    bests.sort(reverse=True)
    print("\nblocks %d; highest coverage %.4f (page %s at L=%d); median excess over shuffled %+.4f"
          % (len(bests), bests[0][0], bests[0][1], bests[0][2], float(np.median(excesses))))
    print("top five:", bests[:5])
    return 0


if __name__ == "__main__":
    sys.exit(main())
