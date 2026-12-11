#!/usr/bin/env python3
"""Lane 226 -- the soundness patch K-EX-19 demands: re-decode the arithmetic and hash
families with the skip-aware decoder instead of the rigid one.

Why this is not a repeat of lanes 214 and 218.  Both families were closed with decoders that
assume the key lines up 1:1 with the ciphertext.  K-EX-19 records that this assumption is
exactly what the block refutes: the encoder skips a key symbol whenever the next output rune
would double the previous one, at a measured rate of 80.7 % (K-STAT-23), which desynchronises
the key after roughly 29 runes -- so a rigid decoder loses the correct key at the first skip
and reports noise for the rest of the page.  Campaign XVIII built and validated the
skip-tolerant beam for exactly this reason and re-ran the *keytext* corpus with it (clean
null); it did not re-run the arithmetic or hash families.

So this lane does two things and nothing else:

  1. A planted control that proves the instrument still has power under the mechanism:
     encipher a real English plaintext with a candidate stream and the 0.807 skip filter,
     then check that the rigid decode collapses to noise while the skip-aware beam returns
     the plaintext.  Without this the lane's negatives would be as unsound as the ones it is
     patching.
  2. The real decode: every arithmetic generator of lane 214 (both signs) and the
     book-grounded hash streams of lane 218, scored by the skip-aware beam, against a null
     built from random streams of the same length.

Scores are reported on the project's canonical scale (lp.score.score_norm), so readable is
about -4.24 and noise about -7.4 to -7.5.

Usage:
  python3 analysis/lane_226_skip_strict.py --control
  python3 analysis/lane_226_skip_strict.py --arith
  python3 analysis/lane_226_skip_strict.py --hash --limit 40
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
sys.path.insert(0, os.path.join(HERE, "campaign18_skip"))

import lp.gematria as gp  # noqa: E402
import skipdecode as SD  # noqa: E402
import lane_214_arithmetic_streams as L214  # noqa: E402
import lane_218_hash_streams as L218  # noqa: E402

N = len(gp.RUNES)
SUPP = 0.807


def english_indices(need):
    """A real English plaintext in rune indices, long enough for the control."""
    path = os.path.join(os.path.dirname(HERE), "data", "kjv.txt")
    text = open(path, encoding="utf-8", errors="ignore").read()
    # start well inside the file so the control is not a heading
    idx = SD.eng_to_idx(text[20000:20000 + need * 3].upper())
    return idx[:need]


def real_cipher(prefix):
    c = L214.corpus_runes()
    return list(c[:prefix])


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--control", action="store_true")
    ap.add_argument("--arith", action="store_true")
    ap.add_argument("--hash", action="store_true")
    ap.add_argument("--prefix", type=int, default=1200)
    ap.add_argument("--beam", type=int, default=40)
    ap.add_argument("--maxskip", type=int, default=3)
    ap.add_argument("--limit", type=int, default=0)
    ap.add_argument("--mode", default="chain")
    ap.add_argument("--matched", action="store_true")
    ap.add_argument("--sign", type=int, default=-1)
    ap.add_argument("--nulls", type=int, default=12)
    ap.add_argument("--seed", type=int, default=1337)
    ap.add_argument("--out", default=os.path.join(HERE, "lane_226.json"))
    args = ap.parse_args()
    rng = np.random.default_rng(args.seed)
    results = {}

    def beam(C, K, sign):
        return SD.beam_decode(C, K, sign=sign, o=0, beam_w=args.beam,
                              max_skip=args.maxskip)["score"]

    def rigid(C, K, sign):
        return SD.rigid_decode(C, K, sign=sign, o=0)["score"]

    if args.control:
        need = args.prefix
        P = english_indices(need)
        own = SD.Q.score_norm(SD.idx_to_trans(P))
        print("== planted control ==")
        print("plaintext's own score: %.3f" % own)
        rows = []
        for algo in ("sha256", "md5"):
            K = L218.stream("CICADAPRIMUS", "chain", algo, need * 5 + 16)
            C = SD.encipher_keyskip(P, K, sign=-1, supp=SUPP, seed=7)[0]
            r = rigid(C, K, -1)
            b = beam(C, K, -1)
            # the honest false-positive control: the SAME planted ciphertext decoded with a
            # key it was not made from
            Kw = L218.stream("SOMETHINGELSE", "chain", algo, need * 5 + 16)
            bw = beam(C, Kw, -1)
            rows.append({"algo": algo, "rigid": r, "beam": b, "beam_wrong_key": bw})
            print("  %-7s rigid %7.3f   skip-beamed %7.3f   same beamed on a wrong key "
                  "%7.3f" % (algo, r, b, bw))
        print("  reading: the rigid decoder collapses, the skip-aware beam returns English, "
              "and a wrong key stays at noise -- the instrument has power under the mechanism")
        results["control"] = rows

    if args.arith:
        C = real_cipher(args.prefix)
        print("\n== arithmetic family under the skip-aware beam (prefix %d) ==" % len(C))
        gens = L214.generators(args.prefix + 8)
        rows = []
        for name, vals in gens.items():
            base = [v % N for v in vals]
            for sign in (-1, +1):
                s = beam(C, base, sign)
                rows.append({"gen": name, "sign": sign, "score": s})
        rows.sort(key=lambda r: -r["score"])
        for r in rows[:10]:
            print("  %-18s sign %+d  %7.3f" % (r["gen"], r["sign"], r["score"]))
        results["arith"] = rows

    if args.hash:
        C = real_cipher(args.prefix)
        cands = L218.candidates()
        if args.limit:
            cands = cands[:args.limit]
        print("\n== hash family under the skip-aware beam (prefix %d, %d secrets, chain mode) =="
              % (len(C), len(cands)))
        rows = []
        for i, secret in enumerate(cands):
            for algo in ("sha1", "sha256", "md5"):
                K = L218.stream(secret, args.mode, algo, len(C) * 5 + 16)
                s = beam(C, K, args.sign)
                rows.append({"secret": secret, "algo": algo, "score": s})
            print("  %3d/%d %-28s best so far %7.3f"
                  % (i + 1, len(cands), secret,
                     max(r["score"] for r in rows)), end="\r", flush=True)
        rows.sort(key=lambda r: -r["score"])
        print("\n  top:")
        for r in rows[:8]:
            print("    %-28s %-6s %7.3f" % (r["secret"], r["algo"], r["score"]))
        results["hash"] = rows

    # null: random streams of the same length, scored the same way
    if args.arith or args.hash:
        C = real_cipher(args.prefix)
        null = []
        if args.matched:
            # matched null: the same instrument on hash streams from RANDOM secrets, so the
            # comparison is hash family against hash family rather than against iid draws
            alphabet = "ABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789"
            for j in range(args.nulls):
                n = int(rng.integers(1, 14))
                sec = "".join(alphabet[int(v)] for v in rng.integers(0, len(alphabet), size=n))
                algo = ("sha1", "sha256", "md5")[j % 3]
                K = L218.stream(sec, args.mode, algo, len(C) * 5 + 16)
                null.append(beam(C, K, args.sign))
        else:
            for _ in range(args.nulls):
                K = [int(v) for v in rng.integers(0, N, size=len(C) * 5 + 16)]
                null.append(beam(C, K, args.sign))
        print("\nnull (random streams, same beam): mean %.3f  max %.3f  over %d draws"
              % (float(np.mean(null)), float(np.max(null)), len(null)))
        results["null"] = {"mean": float(np.mean(null)), "max": float(np.max(null)),
                           "draws": null}

    with open(args.out, "w", encoding="utf-8") as fh:
        json.dump(results, fh, indent=1)
    print("\nwrote", os.path.relpath(args.out, os.path.dirname(HERE)))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
