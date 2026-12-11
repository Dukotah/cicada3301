#!/usr/bin/env python3
"""Lane 229 -- is the prime-sum excess at word scale real, or a length and monogram effect?

The audit pass (analysis/audit_pass4.py) recomputed the sentence-scale claim K-STR-06 and
found it holds: 0 of 55 pages have every sentence sum prime. It also recomputed the
word-scale claim K-STR-08 and found something the map does not say. Prime sums of *words*:

    LP2            575 of 2 768 = 20.8 %
    Self-Reliance  ~13.9 %   (English transliterated into runes, same valuation)
    Mabinogion     ~13.6 %

An excess of that size would be the first arithmetic structure anyone has found in the
enciphered block, and the theme is not neutral -- the book's own first page says the primes
are sacred, and K-STR-11 verified the PARABLE's prime arithmetic exactly.

But this project has already paid for one lesson about exactly this comparison (K-STAT-25:
per-bucket rates tested against 1/29 measure the deficit, not its constancy). A word's sum
grows with the word's length, prime density falls as the sum grows, and LP2's words are
0.5-0.9 runes longer than English words. So three controls are needed before any excess is
believed:

  A. length-matched English: the prime rate per rune-length bucket, re-weighted to LP2's own
     length distribution (direct standardisation);
  B. within-block shuffle: LP2's runes permuted across the block with the word lengths held
     fixed. This preserves the monogram and every length, so it isolates "the words are
     arranged so that their sums are prime" from "the alphabet and the lengths make prime
     sums common";
  C. the same census on the PARABLE, where the plaintext is known.

Only if A and B both leave a gap is there a claim here.

Usage: python3 analysis/lane_229_prime_words.py [--mc 2000]
"""
from __future__ import annotations

import argparse
import json
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(os.path.dirname(HERE), "src"))

import lp.gematria as gp  # noqa: E402

N = gp.N
RUNE_SET = set(gp.RUNES)
PRIME = np.array([p for (_i, _r, _t, p) in gp.GEMATRIA], dtype=np.int64)
LP = os.path.dirname(HERE)
SRC = os.path.join(LP, "data", "krisyotam_runes.txt")


def isprime_scalar(n):
    if n < 2 or n % 2 == 0:
        return n == 2
    d = 3
    while d * d <= n:
        if n % d == 0:
            return False
        d += 2
    return True


_SIEVE = None


def prime_mask(limit):
    """Boolean mask up to limit, so millions of sums are cheap."""
    global _SIEVE
    if _SIEVE is None or _SIEVE.size <= limit:
        m = np.ones(limit + 1, dtype=bool)
        m[:2] = False
        for p in range(2, int(limit ** 0.5) + 1):
            if m[p]:
                m[p * p::p] = False
        _SIEVE = m
    return _SIEVE[:limit + 1]


def slots():
    return open(SRC, encoding="utf-8").read().split("%")


def words_of(chunk):
    out, cur = [], []
    for ch in chunk:
        if ch in RUNE_SET:
            cur.append(ch)
        elif ch == "-" or ch == ".":
            if cur:
                out.append("".join(cur))
            cur = []
    if cur:
        out.append("".join(cur))
    return out


def word_indices(chunk):
    return [gp.runes_to_indices(w) for w in words_of(chunk)]


def prime_flags(words, limit=400000):
    mask = prime_mask(limit)
    flags = []
    for idx in words:
        s = int(PRIME[np.asarray(idx, dtype=np.int64)].sum()) if idx else 0
        flags.append(bool(mask[s]) if s < mask.size else isprime_scalar(s))
    return np.array(flags, dtype=bool)


def english_words(path, cap=6000):
    txt = open(path, encoding="utf-8", errors="ignore").read().upper()
    trans = {t: k for k, (_i, _r, t, _p) in enumerate(gp.GEMATRIA)}
    ws, cur, i = [], [], 0
    while i < len(txt) and len(ws) < cap:
        for L in (2, 1):
            piece = txt[i:i + L]
            if piece in trans:
                cur.append(trans[piece])
                i += L
                break
        else:
            if cur:
                ws.append(cur)
            cur = []
            i += 1
    return ws


def report(name, flags, lengths):
    lengths = np.asarray(lengths)
    print("%-16s %d words, prime share %.4f" % (name, flags.size, flags.mean()))
    return lengths


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--mc", type=int, default=2000)
    ap.add_argument("--json", default="analysis/lane_229.json")
    args = ap.parse_args()

    sl = slots()
    lp2_words = []
    for chunk in sl[:-2]:
        lp2_words.extend(word_indices(chunk))
    lp2_words = [w for w in lp2_words if w]
    flags = prime_flags(lp2_words)
    lens = np.array([len(w) for w in lp2_words])
    print("== LP2 ==")
    print("words %d, runes %d, mean length %.3f, prime share %.4f"
          % (len(lp2_words), lens.sum(), lens.mean(), flags.mean()))

    print("\n== A. length-matched English (direct standardisation) ==")
    eng = []
    for path in ("data/kjv.txt", "data/keys/self_reliance.txt",
                 "data/keys/mabinogion.txt"):
        p = os.path.join(LP, path)
        if os.path.exists(p):
            eng.extend(english_words(p, cap=4000 if "kjv" in path else 3000))
    eng = [w for w in eng if len(w) > 1]
    eflags = prime_flags(eng)
    elens = np.array([len(w) for w in eng])
    print("English pool: %d words, mean length %.3f, prime share %.4f"
          % (len(eng), elens.mean(), eflags.mean()))

    print("%-6s %8s %8s %10s %10s" % ("len", "LP2 n", "LP2 %", "ENG n", "ENG %"))
    std_pred, weights = 0.0, 0
    for L in range(1, 19):
        m1 = lens == L
        m2 = elens == L
        if m1.sum() == 0:
            continue
        gr = eflags[m2].mean() if m2.sum() >= 20 else np.nan
        print("%-6d %8d %8.3f %10d %10s"
              % (L, int(m1.sum()), flags[m1].mean(), int(m2.sum()),
                 "%.3f" % gr if not np.isnan(gr) else "-"))
        if not np.isnan(gr):
            std_pred += flags[m1].sum() * 0 + gr * m1.sum()
            weights += m1.sum()
    std_rate = std_pred / weights
    n = int(flags.sum())
    obs_rate = flags.mean()
    sd = np.sqrt(std_rate * (1 - std_rate) / len(flags))
    print("standardised English rate at LP2's lengths: %.4f (over %d words)"
          % (std_rate, weights))
    print("LP2 %.4f -> z = %+.1f  (excess %+.1f percentage points)"
          % (obs_rate, (obs_rate - std_rate) / sd, 100 * (obs_rate - std_rate)))

    print("\n== B. within-block shuffle, word lengths held fixed ==")
    flat = np.concatenate([np.asarray(w, dtype=np.int64) for w in lp2_words])
    bounds = np.cumsum([0] + [len(w) for w in lp2_words])
    rng = np.random.default_rng(229)
    counts = []
    for _ in range(args.mc):
        sh = rng.permutation(flat)
        f = 0
        mask = prime_mask(400000)
        for i in range(len(lp2_words)):
            s = int(PRIME[sh[bounds[i]:bounds[i + 1]]].sum())
            f += bool(mask[s]) if s < mask.size else isprime_scalar(s)
        counts.append(f)
    counts = np.array(counts)
    z = (n - counts.mean()) / counts.std(ddof=1)
    print("shuffle null: mean %.1f sd %.1f  min %d max %d  (observed %d)"
          % (counts.mean(), counts.std(ddof=1), counts.min(), counts.max(), n))
    print("z = %+.2f, p(two-sided) = %.4f" % (z, float(min(
        (counts >= n).mean(), (counts <= n).mean()) * 2)))

    print("\n== C. the PARABLE (known plaintext) ==")
    par = word_indices(sl[-1])
    par = [w for w in par if w]
    pf = prime_flags(par)
    print("parable words %d, prime share %.4f (%d of %d)"
          % (len(par), pf.mean(), int(pf.sum()), len(par)))

    out = {"lp2_words": len(lp2_words), "lp2_prime": int(n),
           "lp2_rate": float(obs_rate), "lp2_mean_len": float(lens.mean()),
           "english_rate": float(eflags.mean()), "english_words": len(eng),
           "standardised_english_rate": float(std_rate), "z_vs_english": float(
               (obs_rate - std_rate) / sd),
           "shuffle_mean": float(counts.mean()), "shuffle_sd": float(counts.std(ddof=1)),
           "z_vs_shuffle": float(z), "parable_rate": float(pf.mean()),
           "parable_words": len(par), "per_length": {
               str(L): {"lp2_n": int((lens == L).sum()),
                        "lp2_rate": float(flags[lens == L].mean()),
                        "eng_n": int((elens == L).sum()),
                        "eng_rate": float(eflags[elens == L].mean())
                        if (elens == L).sum() >= 20 else None}
               for L in range(1, 19) if (lens == L).sum()}}
    with open(args.json, "w") as f:
        json.dump(out, f, indent=1)
    print("\nwrote", args.json)


if __name__ == "__main__":
    main()
