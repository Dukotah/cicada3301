#!/usr/bin/env python3
"""Lane 233 -- the 256-byte payload: hex, magic numbers, and every transcription variant.

Lane 232 showed that the three code pages are one 256-cell table whose values are byte-indistinguish-
able from uniform (occupancy chi-square 1.47 against the birthday prediction, entropy 7.17 bits
against 6.99-7.31 for 200 uniform controls). A 256-byte blob written in its own notation, placed
on three otherwise-silent pages, next to a magic square that says nothing, is the first thing in
this book that looks like *data* rather than ciphertext. So it gets attacked as data:

  1. hex dump in reading order, so a human can see it;
  2. magic numbers: PGP, gzip, PNG, JPEG, ZIP, ELF, PDF, and the shell signatures, at every
     offset -- a payload with no header is either encrypted, compressed with an unusual tool, or
     not a file at all;
  3. the nine case-ambiguous cells give 2^9 = 512 transcriptions. Each is scored for printable
     ASCII share, longest printable run, UTF-8 validity and magic numbers: if exactly one variant
     turns into text, the ambiguity is resolved by the data itself;
  4. reading-order variants: column-major, reversed, and all six page orders, since nothing
     guarantees the pages were printed in the order the book binds them;
  5. the payload read as a rune stream (byte mod 29) and scored, because 256 runes of plaintext
     would be worth more than any of the above.

Usage: python3 analysis/lane_233_payload.py
"""
from __future__ import annotations

import hashlib
import itertools
import json
import os
import re
import sys
from collections import Counter

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(os.path.dirname(HERE), "src"))

import lp.gematria as gp  # noqa: E402
from lp import score as _score  # noqa: E402
from lp.gematria import indices_to_translit  # noqa: E402

LP = os.path.dirname(HERE)
MD = os.path.join(LP, "data", "scream314_lp.md")
ALPHABET = "0123456789" + "ABCDEFGHIJKLMNOPQRSTUVWXYZ" + "abcdefghijklmnopqrstuvwx"
IDX = {c: i for i, c in enumerate(ALPHABET)}
CELL = re.compile(r"^[0-4][0-9A-Za-x]$")

MAGIC = {
    b"\x99": "PGP packet",
    b"\x1f\x8b": "gzip",
    b"\x89PNG": "PNG",
    b"\xff\xd8\xff": "JPEG",
    b"PK\x03\x04": "ZIP",
    b"PK\x05\x06": "ZIP (empty)",
    b"\x7fELF": "ELF",
    b"%PDF": "PDF",
    b"\x62\x76": "bzip2",
    b"BZh": "bzip2 (ascii)",
    b"\xfd7zXZ": "xz",
    b"7z\xbc\xaf": "7z",
    b"SOL": "SOL?",
    b"-----BEGIN": "armoured PGP",
    b"\x00asm": "wasm",
    b"\xca\xfe\xba\xbe": "Java class",
}


def tables():
    """(row-major cells per page, its 'dec' block) in the order the markdown prints them."""
    lines = open(MD, encoding="utf-8").read().splitlines()
    cur, mode, out, dec = None, None, {}, {}
    for ln in lines:
        m = re.match(r"^## (.+)$", ln)
        if m:
            cur, mode = m.group(1).strip(), None
            continue
        s = ln.strip()
        if s.startswith("base60"):
            mode = "b60"
            continue
        if s.startswith("dec"):
            mode = "dec"
            continue
        if cur is None or mode is None:
            continue
        toks = s.split()
        if mode == "b60" and len(toks) == 8 and all(CELL.match(t) for t in toks):
            out.setdefault(cur, []).append(toks)
        elif mode == "dec" and len(toks) == 8 and all(tok.isdigit() for tok in toks):
            dec.setdefault(cur, []).append(toks)
    return out, dec


def byte_of(cell, swap=0):
    """value = 60*digit + index(symbol); `swap` flips the case of the symbol if ambiguous."""
    sym = cell[1]
    if sym in "IilLoOwW" and (swap & 1):
        sym = sym.swapcase()
    return 60 * int(cell[0]) + IDX.get(sym, IDX[cell[1]])


def hexdump(b):
    for i in range(0, len(b), 16):
        chunk = b[i:i + 16]
        print("  %04x  %-47s  %s" % (i, " ".join("%02x" % x for x in chunk),
                                     "".join(chr(x) if 32 <= x < 127 else "." for x in chunk)))


def magic_scan(b):
    hits = []
    for off in range(len(b)):
        for sig, name in MAGIC.items():
            if b[off:off + len(sig)] == sig:
                hits.append((off, name))
    return hits


def main():
    tab, dec_blocks = tables()
    pages = sorted(tab)
    cells = [c for p in pages for r in tab[p] for c in r]
    print("pages %s, cells %d" % (pages, len(cells)))
    payload = bytes(byte_of(c) for c in cells)
    print("payload sha256 %s" % hashlib.sha256(payload).hexdigest())

    print("\n== 1. hex, reading order ==")
    hexdump(payload)

    print("\n== 2. magic numbers ==")
    hits = magic_scan(payload)
    print("  %s" % ("none" if not hits else hits[:10]))

    print("\n== 3. the case-ambiguous transcriptions ==")
    # Only the cells where the transcriber's own decimal rendering disagrees with the notation
    # are *known* to be ambiguous. Enumerating every cell that happens to contain I/i/l/L/O/o/W/w
    # would be 2^41, and in most of those the glyph is unambiguous -- lane 232 found exactly nine
    # disagreements and all nine are case pairs.
    amb = []
    offset = 0
    for p in pages:
        rows = tab[p]
        dec = dec_blocks.get(p, [])
        for i, r in enumerate(rows):
            for j, cell in enumerate(r):
                if i < len(dec) and int(dec[i][j]) != byte_of(cell):
                    amb.append(offset + i * 8 + j)
        offset += sum(len(r) for r in rows)
    print("  known-ambiguous cells: %d -> 2^%d = %d variants"
          % (len(amb), len(amb), 2 ** len(amb)))
    scored = []
    for mask in range(2 ** len(amb)):
        b = bytearray(payload)
        for k, i in enumerate(amb):
            if (mask >> k) & 1:
                b[i] = byte_of(cells[i], 1)
        bb = bytes(b)
        pr = sum(1 for x in bb if 32 <= x < 127)
        run = max((len(s) for s in re.findall(rb"[\x20-\x7e]+", bb)), default=0)
        m = magic_scan(bb)
        scored.append((pr, run, len(m), mask, bb, m))
    scored.sort(key=lambda t: (-t[0], -t[1]))
    best = scored[0]
    print("  best printable share %d of 256 (baseline %d), longest printable run %d, magic %s"
          % (best[0], sum(1 for x in payload if 32 <= x < 127), best[1], best[5]))
    with_text = [s for s in scored if s[1] >= 12]
    print("  variants with a printable run of 12 or more: %d of %d"
          % (len(with_text), len(scored)))
    if best[0] > sum(1 for x in payload if 32 <= x < 127) + 20:
        print("  -> a variant that reads as text:")
        hexdump(best[4])

    print("\n== 4. reading-order variants ==")
    variants = {}
    for order in itertools.permutations(pages):
        cc = [c for p in order for r in tab[p] for c in r]
        variants["pages " + "|".join(p[:2] for p in order)] = bytes(byte_of(c) for c in cc)
    col = []
    for p in pages:
        rows = tab[p]
        for j in range(8):
            for r in rows:
                col.append(r[j])
    variants["column-major"] = bytes(byte_of(c) for c in col)
    variants["reversed"] = payload[::-1]
    for name, b in variants.items():
        pr = sum(1 for x in b if 32 <= x < 127)
        run = max((len(s) for s in re.findall(rb"[\x20-\x7e]+", b)), default=0)
        print("  %-24s printable %3d, longest run %2d, magic %s"
              % (name, pr, run, magic_scan(b) or "-"))

    print("\n== 5. the payload read as runes (byte mod 29) ==")
    sc = _score.default()
    ridx = [x % 29 for x in payload]
    txt = indices_to_translit(ridx)
    print("  256 runes: score_norm %+.4f (readable -4.018, noise -7.497); text %r"
          % (sc.score_norm(txt), txt[:80]))
    import numpy as np
    rng = np.random.default_rng(233)
    nulls = [sc.score_norm(indices_to_translit(list(rng.integers(0, 29, size=256))))
             for _ in range(300)]
    nulls = np.array(nulls)
    print("  null of 300 random 256-rune streams: mean %+.4f sd %.4f max %+.4f"
          % (nulls.mean(), nulls.std(ddof=1), nulls.max()))

    out = {"pages": pages, "cells": len(cells),
           "sha256": hashlib.sha256(payload).hexdigest(),
           "hex": payload.hex(), "magic": hits,
           "ambiguous_cells": len(amb),
           "best_variant_printable": best[0], "best_variant_mask": best[3],
           "rune_score": sc.score_norm(txt),
           "rune_null_mean": float(nulls.mean()), "rune_null_max": float(nulls.max())}
    with open(os.path.join(HERE, "lane_233.json"), "w") as f:
        json.dump(out, f, indent=1)
    print("\nwrote analysis/lane_233.json")


if __name__ == "__main__":
    main()
