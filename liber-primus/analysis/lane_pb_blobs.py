#!/usr/bin/env python3
"""Lane 161b -- what the unknown blobs in the archived pastes actually are.

Lane 158b found long hex in seven pastes and none of the decoded blobs matches an artifact the corpus holds.  Before
calling that "new material", each blob needs a name: format, entropy, and -- most usefully -- the prose around it,
because a paste usually says what it is.  Each blob is also tried against the containers the puzzle has actually
shipped in (gzip, zlib, zip, bz2, lzma) and against the JPEG/PNG/PDF magics, at every bit shift, because lane 147
showed the 2014 deliveries were wrapped media.

Usage: python3 lane_pb_blobs.py [paste_id ...]
"""
from __future__ import annotations

import binascii
import bz2
import gzip
import hashlib
import lzma
import math
import os
import re
import sys
import zlib
from collections import Counter

HERE = os.path.dirname(os.path.abspath(__file__))
PB = os.path.join(HERE, "..", "..", "corpus", "C-community", "forums", "pastebin")
HEXRUN = re.compile(r"[0-9a-fA-F\s]{400,}")
MAGICS = {b"\xff\xd8\xff": "JPEG", b"\x89PNG": "PNG", b"%PDF": "PDF", b"PK\x03\x04": "ZIP",
          b"\x1f\x8b": "GZIP", b"ID3": "MP3", b"\x7fELF": "ELF", b"Rar!": "RAR", b"7z\xbc\xaf": "7Z"}


def entropy(b):
    if not b:
        return 0.0
    c = Counter(b)
    n = len(b)
    return -sum((v / n) * math.log2(v / n) for v in c.values())


def try_wrap(b):
    out = []
    for name, fn in (("gzip", gzip.decompress), ("zlib", zlib.decompress), ("bz2", bz2.decompress),
                     ("lzma", lzma.decompress)):
        try:
            d = fn(b)
            out.append("%s->%d B" % (name, len(d)))
        except Exception:
            pass
    return out


def magics_at_shifts(b, max_shift=8):
    hits = []
    for sh in range(max_shift):
        head = bytes(((int.from_bytes(b[:8], "big") << sh) & ((1 << 64) - 1)).to_bytes(8, "big")) if sh else b[:8]
        for m, name in MAGICS.items():
            if head.startswith(m) or b[sh:sh + len(m)] == m:
                hits.append("%s@%d" % (name, sh))
    return hits


def main():
    ids = sys.argv[1:] or ["PyK69UXg", "jg43u3SD", "RCm5ywNF", "HujYhwFJ", "W74yJ2Gd", "b0rEM6mG",
                           "drrnsPqw", "1sz7KL64", "pTTaeKGF"]
    for pid in ids:
        path = os.path.join(PB, pid + ".body")
        if not os.path.exists(path):
            print("%s: not held" % pid)
            continue
        txt = open(path, "rb").read().decode("utf-8", "replace")
        print("\n=== %s (%d B of text)" % (pid, len(txt)))
        for m in HEXRUN.finditer(txt):
            h = "".join(c for c in m.group(0) if c in "0123456789abcdefABCDEF")
            if len(h) % 2:
                h = h[:-1]
            if len(h) < 400:
                continue
            b = binascii.unhexlify(h)
            before = txt[max(0, m.start() - 220):m.start()].replace("\n", " ")
            after = txt[m.end():m.end() + 220].replace("\n", " ")
            print("  blob %6d B  sha %s  entropy %.3f  head %s" % (len(b), hashlib.sha256(b).hexdigest()[:16],
                                                                   entropy(b), b[:8].hex()))
            print("     magic scan: %s   wraps: %s" % (magics_at_shifts(b) or "none", try_wrap(b) or "none"))
            print("     context before: ...%s" % before[-160:].strip())
            print("     context after : %s..." % after[:160].strip())
    return 0


if __name__ == "__main__":
    sys.exit(main())
