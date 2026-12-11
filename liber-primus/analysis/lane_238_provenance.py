#!/usr/bin/env python3
"""Lane 238 -- provenance probes on the payload: 2048-bit objects, and anything in the tree.

The payload is 2048 bits, which is exactly the width of the RSA material the puzzle's operators
published: three 256-byte files in `analysis/armada_osint/onions_ibotpeaches/` are named
`rsahex_*` and are the same length. The code pages also sit right before the pages that carry the
`HASHESTO` line, so a reader naturally asks whether the blob is one of those objects, a signature,
or a modulus.

Four probes, all cheap and all decided rather than argued:

  1. the three 256-byte `rsahex_*` objects, byte for byte and byte-reversed;
  2. the blob as a big integer: bit length, top and low bytes, oddness, and whether it could be a
     modulus at all (a modulus is odd and its top bit is set; a random 2048-bit string is odd half
     the time);
  3. the blob as a hash preimage rather than a digest -- no 2048-bit digest exists, so if it is
     hash material it is input, not output;
  4. whether these 256 bytes occur anywhere else in the repository, as bytes or as hex.

Usage: python3 analysis/lane_238_provenance.py
"""
from __future__ import annotations

import glob
import hashlib
import json
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
LP = os.path.dirname(HERE)
PAY = os.path.join(HERE, "payload_codepages_256.bin")


def main():
    b = open(PAY, "rb").read()
    print("payload %d bytes, sha256 %s" % (len(b), hashlib.sha256(b).hexdigest()))

    print("\n== 1. the 256-byte rsahex objects ==")
    hits = []
    for p in sorted(glob.glob(os.path.join(HERE, "armada_osint", "onions_ibotpeaches", "*.bin"))):
        o = open(p, "rb").read()
        for name, cand in (("as-is", o), ("reversed", o[::-1])):
            same = sum(1 for x, y in zip(b, cand) if x == y)
            print("  %-28s %-9s %3d of %d bytes agree" % (os.path.basename(p), name, same,
                                                           min(len(b), len(cand))))
            if same >= 200:
                hits.append((p, name, same))
    print("  -> %s" % ("no relation to any of them" if not hits else hits))

    print("\n== 2. as a big integer ==")
    n = int.from_bytes(b, "big")
    print("  bit length %d (2048 would mean the top bit is set)" % n.bit_length())
    print("  top byte 0x%02x, low byte 0x%02x, odd %s" % (b[0], b[-1], bool(b[-1] & 1)))
    print("  a modulus is odd with the top bit set; this one is odd=%s, top-set=%s"
          % (bool(b[-1] & 1), bool(b[0] & 0x80)))
    small = int.from_bytes(b, "little")
    print("  little-endian reading: bit length %d, top byte 0x%02x" % (small.bit_length(), b[-1]))

    print("\n== 3. as hash material ==")
    print("  no standard digest is 2048 bits, so if this is hash-derived it is the *input*.")
    for h in ("md5", "sha1", "sha256"):
        print("  %-6s of the blob: %s" % (h, hashlib.new(h, b).hexdigest()[:32]))

    print("\n== 4. does the blob occur anywhere else in the tree? ==")
    hexed = b.hex()
    found = []
    for root, dirs, files in os.walk(LP):
        dirs[:] = [d for d in dirs if d not in (".git", "__pycache__", "node_modules")]
        for fn in files:
            if fn == "payload_codepages_256.bin":
                continue
            p = os.path.join(root, fn)
            try:
                if os.path.getsize(p) > 40_000_000:
                    continue
                raw = open(p, "rb").read()
            except OSError:
                continue
            if b in raw:
                found.append((p, "bytes"))
            elif hexed[:64].encode() in raw or hexed[:64].upper().encode() in raw:
                found.append((p, "hex prefix"))
    print("  %s" % ("nothing" if not found else found[:10]))

    out = {"bytes": len(b), "sha256": hashlib.sha256(b).hexdigest(),
           "bit_length": n.bit_length(), "top": b[0], "low": b[-1],
           "rsahex_hits": hits, "tree_hits": [list(x) for x in found[:10]]}
    with open(os.path.join(HERE, "lane_238.json"), "w") as f:
        json.dump(out, f, indent=1)
    print("\nwrote analysis/lane_238.json")


if __name__ == "__main__":
    main()
