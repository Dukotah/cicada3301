#!/usr/bin/env python3
"""Audit pass 4 -- recompute the numbers the map still carries as `unverified`.

Thirty-eight claims sit in that bucket, and the ones that matter are not opinions: they are
numbers that were *located* in a project document rather than recomputed from the corpus
(the provenance audit said so in its own words). Two of them already look wrong against the
constants the later lanes established:

  K-STAT-01 records IoC x 29 = 0.99987, while the census that the doublet work rests on
             reports 1.00203;
  K-STAT-03 records an additive-control doublet rate of 3.464 %, while the recomputation
             that produced K-STAT-24 gives 3.3732 %.

Either the corpus state moved or the quoted figures were never ours. This pass settles that
by rebuilding every number from `data/krisyotam_runes.txt` and `data/sources/relikd_*`:

  1. slot and rune census (K-COR-01/02/03/05/11);
  2. index of coincidence (K-STAT-01) and the doublet census with its additive control
     (K-STAT-03);
  3. word-position statistics from the '-' markers (K-STAT-06/07);
  4. prime sums at sentence and word scale (K-STR-06/08);
  5. the 256-entry code table (K-COR-14).

Usage: python3 analysis/audit_pass4.py [--json analysis/audit_pass4.json]
"""
from __future__ import annotations

import argparse
import json
import os
import sys
from math import sqrt

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(os.path.dirname(HERE), "src"))

import lp.gematria as gp  # noqa: E402

N = gp.N
RUNE_SET = set(gp.RUNES)
PRIME = {i: p for i, (_i, _r, _t, p) in enumerate(gp.GEMATRIA)}
LP = os.path.dirname(HERE)
SRC = os.path.join(LP, "data", "krisyotam_runes.txt")


def slots():
    return open(SRC, encoding="utf-8").read().split("%")


def isprime(n):
    if n < 2:
        return False
    if n % 2 == 0:
        return n == 2
    d = 3
    while d * d <= n:
        if n % d == 0:
            return False
        d += 2
    return True


def rune_counts(idx):
    return np.bincount(np.asarray(idx, dtype=np.int64), minlength=N)


def ioc_x_n(idx):
    a = rune_counts(idx).astype(float)
    n = a.sum()
    return float((a * a).sum() / (n * n) * N)


def doublets(idx):
    a = np.asarray(idx, dtype=np.int64)
    return int(np.count_nonzero(a[1:] == a[:-1])), a.size - 1


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--json", default="analysis/audit_pass4.json")
    args = ap.parse_args()
    out = {}

    # ---- 1. census -------------------------------------------------------------
    sl = slots()
    print("== 1. slot and rune census ==")
    print("slots split by '%%': %d  (claim: 57)" % len(sl))
    all_runes, per_slot = [], []
    for i, chunk in enumerate(sl):
        idx = gp.runes_to_indices("".join(ch for ch in chunk if ch in RUNE_SET))
        per_slot.append(len(idx))
        all_runes.extend(idx)
    total = len(all_runes)
    enc = sum(per_slot[:-2])
    print("runes total %d (claim 13 136) | enciphered %d (claim 12 956) | "
          "slot55 %d (claim 85) | slot56 %d (claim 95)"
          % (total, enc, per_slot[-2], per_slot[-1]))
    print("12 956 + 85 + 95 = %d  -> %s" % (enc + per_slot[-2] + per_slot[-1],
                                           enc + per_slot[-2] + per_slot[-1] == total))
    out["census"] = {"slots": len(sl), "runes_total": total, "enciphered": enc,
                     "slot55": per_slot[-2], "slot56": per_slot[-1]}

    enc_idx = []
    for chunk in sl[:-2]:
        enc_idx.extend(gp.runes_to_indices("".join(ch for ch in chunk if ch in RUNE_SET)))
    enc_idx = np.asarray(enc_idx, dtype=np.int64)

    # ---- 2. IoC and doublets ---------------------------------------------------
    print("\n== 2. IoC and the doublet census ==")
    ioc = ioc_x_n(enc_idx)
    d_obs, pairs = doublets(enc_idx)
    print("IoC x 29 = %.5f   (K-STAT-01 records 0.99987; the census reports 1.00203)"
          % ioc)
    print("doublets %d in %d pairs = %.4f %%  (claim 86 / 0.6666 %%)"
          % (d_obs, pairs, 100.0 * d_obs / pairs))
    rng = np.random.default_rng(1337)
    rates = []
    for _ in range(200):
        k = rng.integers(0, N, size=enc_idx.size)
        c = (enc_idx + k) % N
        rates.append(100.0 * doublets(c)[0] / pairs)
    rates = np.array(rates)
    print("additive iid control: %.4f %% +- %.4f  (K-STAT-03 records 3.464 %%; "
          "K-STAT-24 recomputes 3.3732 %%)" % (rates.mean(), rates.std(ddof=1)))
    out["ioc_x29"] = ioc
    out["doublets"] = {"count": d_obs, "pairs": pairs, "pct": 100.0 * d_obs / pairs}
    out["additive_control_pct"] = {"mean": float(rates.mean()),
                                   "sd": float(rates.std(ddof=1))}

    # ---- 3. word-position statistics ------------------------------------------
    print("\n== 3. word-position statistics ('-' markers) ==")
    words = []
    for chunk in sl[:-2]:
        cur = []
        for ch in chunk:
            if ch in RUNE_SET:
                cur.append(ch)
            elif ch == "-":
                if cur:
                    words.append("".join(cur))
                cur = []
        if cur:
            words.append("".join(cur))
    first = []
    interior = []
    for w in words:
        idx = gp.runes_to_indices(w)
        if not idx:
            continue
        first.append(idx[0])
        interior.extend(idx[1:])
    print("tokens %d (first runes %d, interior runes %d)" % (len(words), len(first),
                                                            len(interior)))
    ioc_first = ioc_x_n(first)
    ioc_int = ioc_x_n(interior)
    print("IoC x 29: first-rune %0.4f vs interior %0.4f (claim: first/interior = 1.003)"
          % (ioc_first, ioc_int))
    cf = rune_counts(first).astype(float)
    ci = rune_counts(interior).astype(float)
    ef = cf.sum() * ci / ci.sum()
    chi2 = float(((cf - ef) ** 2 / np.where(ef > 0, ef, np.inf)).sum())
    print("chi-square first-vs-interior, 28 df = %.1f (claim 58.0; reported p = 0.100 "
          "against a 200-corpus null with median 41.4 and p95 65.6)" % chi2)
    out["word_position"] = {"tokens": len(words), "ioc_first": ioc_first,
                            "ioc_interior": ioc_int, "chi2_28df": chi2}

    # ---- 4. prime sums ---------------------------------------------------------
    print("\n== 4. prime sums, sentence and word scale ==")
    page_all_prime, page_frac = 0, []
    sentence_sums = []
    for chunk in sl[:-2]:
        sums = []
        for s in chunk.split("."):
            idx = gp.runes_to_indices("".join(ch for ch in s if ch in RUNE_SET))
            if idx:
                sums.append(sum(PRIME[i] for i in idx))
        if not sums:
            continue
        sentence_sums.extend(sums)
        ok = all(isprime(x) for x in sums)
        page_all_prime += ok
        page_frac.append(sum(isprime(x) for x in sums) / len(sums))
    print("pages whose every sentence sum is prime: %d of %d (claim 0 of 53)"
          % (page_all_prime, len(page_frac)))
    print("sentence sums: %d, prime share %.3f" % (len(sentence_sums),
                                                   np.mean([isprime(x) for x in sentence_sums])))
    word_prime = [isprime(sum(PRIME[i] for i in gp.runes_to_indices(w))) for w in words]
    print("LP2 word-scale prime share %.3f (%d of %d)   [PARABLE claim: 6/23 = 26.1 %%]"
          % (np.mean(word_prime), sum(word_prime), len(word_prime)))

    def english_word_prime_rate(path, n=4000):
        txt = open(path, encoding="utf-8", errors="ignore").read().upper()
        trans = {t: k for k, (_i, _r, t, _p) in enumerate(gp.GEMATRIA)}
        letters = []
        i = 0
        while i < len(txt):
            for L in (2, 1):
                piece = txt[i:i + L]
                if piece in trans:
                    letters.append(trans[piece])
                    i += L
                    break
            else:
                letters.append(None)   # a space: word break
                i += 1
        ws, cur = [], []
        for x in letters:
            if x is None:
                if cur:
                    ws.append(cur)
                cur = []
            else:
                cur.append(x)
            if len(ws) >= n:
                break
        r = [isprime(sum(PRIME[i] for i in w)) for w in ws if len(w) > 1]
        return float(np.mean(r)), len(r)

    for name, path in (("Self-Reliance", "data/keys/self_reliance.txt"),
                       ("Mabinogion", "data/keys/mabinogion.txt")):
        p = os.path.join(LP, path)
        if os.path.exists(p):
            rate, n = english_word_prime_rate(p)
            print("  %s natural word-scale prime rate %.3f over %d words (claim 15.0/11.3 %%)"
                  % (name, rate, n))
    out["primes"] = {"pages_all_prime": page_all_prime, "pages": len(page_frac),
                     "word_prime_share": float(np.mean(word_prime))}

    # ---- 5. the code table -----------------------------------------------------
    print("\n== 5. the 256-entry code table ==")
    rel = os.path.join(LP, "data", "sources", "relikd_p40-53.txt")
    if os.path.exists(rel):
        raw = open(rel, encoding="utf-8").read()
        cells = []
        for line in raw.splitlines():
            toks = line.split()
            if len(toks) == 8 and all(len(t) >= 2 for t in toks):
                cells.extend(toks)
        print("8-column rows parsed: %d rows, %d cells (claim 32 x 8 = 256)"
              % (len(cells) // 8, len(cells)))
        print("distinct cells %d (claim 161)" % len(set(cells)))
        firsts = sorted({c[0] for c in cells})
        seconds = sorted({c[1:] for c in cells})
        print("first symbols %s ; distinct second symbols %d" % ("".join(firsts),
                                                                 len(seconds)))
        out["code_table"] = {"rows": len(cells) // 8, "cells": len(cells),
                             "distinct": len(set(cells)), "firsts": "".join(firsts),
                             "n_seconds": len(seconds)}
    else:
        print("relikd transcription not found; the table cannot be recomputed here")

    with open(args.json, "w") as f:
        json.dump(out, f, indent=1)
    print("\nwrote", args.json)


if __name__ == "__main__":
    main()
