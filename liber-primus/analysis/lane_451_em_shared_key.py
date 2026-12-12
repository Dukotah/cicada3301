"""Lane 451: the only route to a long key - a shared key, pooled across blocks, by EM.

Lane 450 measured what a per-class model can do on one 240-rune block and the answer is nothing: a
unigram-optimal decode of a plant keyed with twenty runes recovered 2 of 20 key runes and no words
(coverage 0.000 against 0.206 for the true reading).  That is arithmetic, not taste - deciding one of
29 shifts from twelve runes of a class is a coin toss - so every single-block attack has a ceiling
well under ten runes, which is the ladder's overfit floor (K-INST-62) showing through.

The ceiling moves if the key is shared.  Fifty-six blocks of about 240 runes hold 13 400 runes; a
shared key of length L then has 13 400/L runes per class, thirty-four at L=40.  What stops the attack
is not the model but the unknown phase: each block may start at any offset in the key, so the blocks
cannot be pooled until the offsets are known and the offsets cannot be known until the key is.  That
is an EM problem, and it is the global search over the key that K-OPEN-19 says is missing.

The power is measured first.  Six cleartext passages of 240 runes are enciphered with one random key
of length 20 and again of length 40, at random per-passage offsets; if EM does not recover that key,
a negative on the corpus means nothing about the corpus.  The control is the same machinery on blocks
that cannot share a key - each shuffled on its own - which is the null of pooling.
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
BLOCK = 240


def unsolved():
    pages = l384.m277.parse_master()
    known = set(l384.CLEARTEXT) | {2, 3, 13, 14}
    return [n for n in range(1, len(pages) + 1) if n not in known and len(pages[n - 1]) >= 40]


def block(page, n=BLOCK):
    pages = l384.m277.parse_master()
    v = np.asarray([IDX[c] for c in pages[page - 1] if c in IDX], dtype=np.int64)
    return v[:n]


def cleartext_run(n, skip=0):
    pages = l384.m277.parse_master()
    out = []
    for page in sorted(l384.CLEARTEXT):
        out.extend([IDX[c] for c in pages[page - 1] if c in IDX])
    out = np.asarray(out, dtype=np.int64)
    s = (skip * n) % max(1, len(out) - n)
    return out[s:s + n]


def model():
    pages = l384.m277.parse_master()
    cnt = np.ones(N)
    for page in sorted(l384.CLEARTEXT):
        for c in pages[page - 1]:
            if c in IDX:
                cnt[IDX[c]] += 1
    return np.log(cnt / cnt.sum())


def class_values(blocks, offs, L):
    """Ciphertext values grouped by key class, for the blocks at their current offsets."""
    groups = [[] for _ in range(L)]
    for b, o in zip(blocks, offs):
        r = (np.arange(len(b)) + o) % L
        for cls in range(L):
            sel = b[r == cls]
            if len(sel):
                groups[cls].append(sel)
    return [np.concatenate(g) if g else np.zeros(0, dtype=np.int64) for g in groups]


def m_step(blocks, offs, L, logq):
    idx = np.arange(N)
    key = np.empty(L, dtype=np.int64)
    groups = class_values(blocks, offs, L)
    for cls in range(L):
        cnts = np.bincount(groups[cls], minlength=N).astype(float)
        ll = np.array([np.dot(cnts, logq[(idx - k) % N]) for k in range(N)])
        key[cls] = int(np.argmax(ll))
    return key


def offset_ll(b, key, logq):
    L = len(key)
    pos = np.arange(len(b))
    out = np.empty(L)
    for off in range(L):
        out[off] = logq[(b - key[(pos + off) % L]) % N].sum()
    return out


def score_offsets(blocks, key, logq):
    offs = np.empty(len(blocks), dtype=np.int64)
    total = 0.0
    for j, b in enumerate(blocks):
        v = offset_ll(b, key, logq)
        offs[j] = int(np.argmax(v))
        total += float(v.max())
    return total, offs


def em(blocks, L, logq, restarts=6, iters=30, seed=0):
    rng = np.random.default_rng(seed)
    best = None
    for _ in range(restarts):
        offs = rng.integers(0, L, size=len(blocks))
        key = rng.integers(0, N, size=L)
        total = -np.inf
        for _ in range(iters):
            key = m_step(blocks, offs, L, logq)
            new_total, offs = score_offsets(blocks, key, logq)
            if new_total <= total + 1e-6:
                total = max(total, new_total)
                break
            total = new_total
        if best is None or total > best[0]:
            best = (total, key.copy(), offs.copy())
    return best


def coverage(blocks, key, offs, lex):
    vals = []
    for b, o in zip(blocks, offs):
        pl = (b - key[(np.arange(len(b)) + o) % len(key)]) % N
        vals.append(float(phrase_score(l384.translit(pl), lex)["covered"]))
    return float(np.mean(vals))


def hit_rate(key, true, L):
    """Fraction of key runes recovered, allowing for the rotation the offsets cannot pin down."""
    return float(max(np.mean(np.roll(key, s) == true) for s in range(L)))


def run(case, blocks, L, logq, lex, restarts, note, true_key=None):
    total, key, offs = em(blocks, L, logq, restarts=restarts)
    cov = coverage(blocks, key, offs, lex)
    rec = dict(L=L, ll=round(total, 1), coverage=round(cov, 4), key=l384.translit(key)[:24],
               offs=[int(o) for o in offs], note=note, restarts=restarts)
    if true_key is not None:
        rec["key_hit"] = round(hit_rate(key, true_key, L), 3)
    print("%-9s L=%2d ll=%9.1f coverage=%.4f%s key=%s offset0=%d"
          % (case, L, total, cov, "" if true_key is None else " keyhit=%.2f" % rec["key_hit"],
             rec["key"], rec["offs"][0]), flush=True)
    return rec


def main():
    logq = model()
    lex = lexicon()
    path = os.path.join(HERE, "lane_451_em_shared_key.json")
    out = json.load(open(path)) if os.path.exists(path) else {}

    if "plant" not in out:
        out["plant"] = {}
        for L in (20, 40):
            rng = np.random.default_rng(4510 + L)
            pts = [cleartext_run(BLOCK, skip=k) for k in range(6)]
            key = rng.integers(0, N, size=L)
            offs = rng.integers(0, L, size=6)
            blocks = [(p + key[(np.arange(len(p)) + o) % L]) % N for p, o in zip(pts, offs)]
            rec = run("plant", blocks, L, logq, lex, 6, "six cleartext passages, one key, random offsets",
                      true_key=key)
            rec["true_coverage"] = round(float(np.mean(
                [float(phrase_score(l384.translit(p), lex)["covered"]) for p in pts])), 4)
            out["plant"][str(L)] = rec
            with open(path, "w") as fh:
                json.dump(out, fh, indent=2, sort_keys=True)
                fh.write("\n")
        return 0

    pages = unsolved()
    blocks = [block(p) for p in pages]
    out.setdefault("shuffled", {})
    out.setdefault("corpus", {})
    for L in (20, 40):
        if str(L) not in out["shuffled"]:
            rng = np.random.default_rng(4520 + L)
            sh = []
            for b in blocks:
                c = b.copy()
                rng.shuffle(c)
                sh.append(c)
            out["shuffled"][str(L)] = run("shuffled", sh, L, logq, lex, 3,
                                          "each block shuffled on its own")
            with open(path, "w") as fh:
                json.dump(out, fh, indent=2, sort_keys=True)
                fh.write("\n")
    for L in (20, 40):
        if str(L) not in out["corpus"]:
            out["corpus"][str(L)] = run("corpus", blocks, L, logq, lex, 6, "the 56 unsolved blocks")
            with open(path, "w") as fh:
                json.dump(out, fh, indent=2, sort_keys=True)
                fh.write("\n")
    return 0


if __name__ == "__main__":
    sys.exit(main())
