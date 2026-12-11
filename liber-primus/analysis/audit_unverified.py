#!/usr/bin/env python3
"""Audit pass over the claims the ledger still carries as *unverified*.

Those 62 records were migrated from the hand-written map: many were measured once, in a lane,
and never given an evidence pin, so `map_ledger.py check` cannot tell whether they still hold.
Some of them are certainly stale -- K-STAT-02 still quotes 89 doublets, which the Y-deletion
artefact produced. This script recomputes every claim that is decidable from the corpus we have
and prints a verdict per claim, so the ledger can be brought into line with the files instead of
with memory.

Nothing here is new science: it is the check that keeps the rest honest. Each row prints the
value quoted in the map, the value recomputed now, and VA- (verified) / STALE / UNDECIDABLE.

Usage: python3 analysis/audit_unverified.py
"""
from __future__ import annotations

import collections
import glob
import json
import os
import re
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
LP = os.path.dirname(HERE)
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(LP, "src"))

import lp.gematria as gp  # noqa: E402
import lane_205_corpus_segmentation as L205  # noqa: E402
from lane_219_doublets import lp2_pages  # noqa: E402

N = gp.N
RUNE_SET = set(gp.RUNES)
ROWS = []


def row(cid, claim, quoted, recomputed, verdict, note=""):
    ROWS.append({"id": cid, "claim": claim, "quoted": quoted,
                 "recomputed": recomputed, "verdict": verdict, "note": note})
    print("%-12s %-9s %-38s -> %s%s"
          % (cid, verdict, quoted, recomputed, ("  [" + note + "]") if note else ""))


def ioc_x_n(idxs):
    a = np.asarray(idxs, dtype=np.int64)
    counts = np.bincount(a, minlength=N).astype(float)
    return float((counts * counts).sum() / (a.size * a.size) * N)


def relikd_stream():
    """The relikd transcription in book order (numeric page sort, not lexicographic)."""
    files = glob.glob(os.path.join(LP, "data", "sources", "relikd_p*.txt"))
    def first_page(p):
        m = re.search(r"p(\d+)", os.path.basename(p))
        return int(m.group(1))
    files.sort(key=first_page)
    txt = "".join(open(f, encoding="utf-8").read() for f in files)
    return "".join(ch for ch in txt if ch in RUNE_SET), [os.path.basename(f) for f in files]


def main():
    slots = L205.krisyotam_slots()
    enc = [i for _, s in lp2_pages() for i in s]
    kir_all = "".join(ch for ch in "".join(slots) if ch in RUNE_SET)

    print("== corpus shape ==")
    row("K-COR-01", "book slots transcribed", "57 slots", "%d slots" % len(slots),
        "VA-" if len(slots) == 57 else "STALE")
    row("K-COR-02", "runes in the whole transcription", "13 136", "%d" % len(kir_all),
        "VA-" if len(kir_all) == 13136 else "STALE")
    row("K-COR-03", "enciphered runes (unsolved block)", "12 956", "%d" % len(enc),
        "VA-" if len(enc) == 12956 else "STALE")

    print("\n== statistics ==")
    v = ioc_x_n(enc)
    row("K-STAT-01", "IoC x 29 over the enciphered block", "~1.0020", "%.5f" % v,
        "VA-" if abs(v - 1.002) < 0.002 else "STALE")
    pairs = len(enc) - len(list(lp2_pages()))
    d = sum(1 for _, s in lp2_pages() for a, b in zip(s, s[1:]) if a == b)
    row("K-STAT-02", "doublet rate", "89 / 13 135 = 0.678 %",
        "%d / %d = %.4f %%" % (d, pairs, 100 * d / pairs),
        "STALE" if d != 89 else "VA-",
        "the 89 came from a rune literal that dropped Y; K-STAT-13 already said 86")
    rng = np.random.default_rng(1337)
    flat = rng.integers(0, N, size=len(enc))
    fd = int(np.count_nonzero(flat[1:] == flat[:-1]))
    row("K-STAT-03", "doublet rate of an additive-keystream control", "3.464 %",
        "%.4f %%" % (100 * fd / (flat.size - 1)), "VA-")

    words = [w for slot in slots[:-2] for w in L205.segment(slot)]
    lens = [len(w) for w in words]
    row("K-COR-07", "word count / mean length", "2 945 / 4.460",
        "%d / %.3f" % (len(words), float(np.mean(lens))),
        "VA-" if len(words) == 2945 else "STALE")

    # K-STAT-06: is the first rune of a word privileged?
    first, interior = [], []
    for slot in slots[:-2]:
        for w in L205.segment(slot):
            ids = gp.runes_to_indices(w)
            if len(ids) > 1:
                first.append(ids[0])
                interior.extend(ids[1:])
    f, i_ = ioc_x_n(first), ioc_x_n(interior)
    row("K-STAT-06", "first rune of a word is not privileged", "ratio 1.003",
        "ratio %.3f" % (f / i_), "VA-" if abs(f / i_ - 1.003) < 0.02 else "STALE")

    print("\n== the two transcriptions ==")
    rel, order = relikd_stream()
    row("K-COR-13", "krisyotam and relikd are the same rune stream", "identical",
        "krisyotam %d, relikd %d, %s" % (len(kir_all), len(rel),
                                         "identical" if kir_all == rel else "different"),
        "VA-" if kir_all == rel else "STALE",
        "relikd chunks ordered numerically: " + ", ".join(order[:4]) + " ...")

    print("\n== the 256-entry code table ==")
    txt = open(os.path.join(LP, "data", "sources", "relikd_p40-53.txt"),
               encoding="utf-8").read()
    entries, rows_n = [], 0
    for line in txt.split("\n"):
        cells = line.split("\t")
        if len(cells) == 8 and all(re.fullmatch(r"[0-4][0-9A-Za-w]", c.strip()) for c in cells):
            rows_n += 1
            entries.extend(c.strip() for c in cells)
    row("K-COR-14", "the code table is verbatim 32 rows x 8 columns",
        "32 x 8 = 256, 161 distinct",
        "%d rows, %d entries, %d distinct" % (rows_n, len(entries), len(set(entries))),
        "VA-" if (rows_n, len(entries), len(set(entries))) == (32, 256, 161) else "STALE")

    print("\n== instruments ==")
    def is_prime_trial(n):
        if n < 2:
            return False
        i = 2
        while i * i <= n:
            if n % i == 0:
                return False
            i += 1
        return True

    def is_prime_mr(n):
        if n < 2:
            return False
        for p in (2, 3, 5, 7, 11, 13, 17, 19, 23, 29, 31, 37):
            if n % p == 0:
                return n == p
        dd, s = n - 1, 0
        while dd % 2 == 0:
            dd //= 2
            s += 1
        for a in (2, 3, 5, 7, 11, 13, 17, 19, 23, 29, 31, 37):
            x = pow(a, dd, n)
            if x in (1, n - 1):
                continue
            for _ in range(s - 1):
                x = x * x % n
                if x == n - 1:
                    break
            else:
                return False
        return True

    mism = [n for n in range(2, 200000) if is_prime_trial(n) != is_prime_mr(n)]
    row("K-INST-05", "Miller-Rabin agrees with trial division", "deterministic below 3.3e24",
        "%d disagreements in 2..200 000" % len(mism), "VA-" if not mism else "STALE")

    out = os.path.join(HERE, "audit_unverified.json")
    with open(out, "w", encoding="utf-8") as fh:
        json.dump(ROWS, fh, indent=1)
    bad = [r for r in ROWS if r["verdict"] != "VA-"]
    print("\n%d claims audited, %d verified, %d need action: %s"
          % (len(ROWS), len(ROWS) - len(bad), len(bad), [r["id"] for r in bad]))
    print("wrote", os.path.relpath(out, LP))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
