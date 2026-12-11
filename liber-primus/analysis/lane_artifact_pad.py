#!/usr/bin/env python3
"""Lane 124 -- the Tier-1 artifacts that were never held: the 2014 mp3 pair and the 2013 twitter stream.

`round10b/PA-3/ARTIFACT-INVENTORY.md` Tier 1 lists, as the most "key-shaped" material the author ever
published: `twitter.txt` (the 2013 hex tweet stream, "the other half of the published XOR pair" with 761.mp3),
`Interconnectedness.mp3` (the 2014 OpenPuff carrier) and the derived stego file. All three were marked as not
held here, so none had ever been run as a key stream.

Two of them are held by the community mirror `iBotPeaches/cicada_3301` and were fetched today:
`tool/storage/interconnected.mp3` (6 651 873 B), `tool/storage/mp3stego.mp3` (1 795 542 B) and
`other/Twitter_1231507051321_Chars.md` (a hexdump of the tweet stream). This lane runs them.

Streams: a file's raw bytes mod 29 at the start and at the ID3 payload start; the tweet hexdump parsed back to
bytes; the hex digits themselves as values; the raw text of the dump. Scored at n = 3000 with the drift-aware
instrument (drift ~85, five times the old window) against 8 random streams of the same kind of length.

Usage: py -3 lane_artifact_pad.py [n]
"""
from __future__ import annotations

import os
import re
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

N = 29
SUPP = 0.812884
SRC = {
    "interconnected.mp3": "/tmp/interconnected.mp3",
    "mp3stego.mp3": "/tmp/mp3stego.mp3",
    "twitter_chars.md": "/tmp/Twitter_1231507051321_Chars.md",
}


def _path(name):
    for p in (SRC[name],
              "/mnt/c/Users/Admin/AppData/Local/Temp/" + os.path.basename(SRC[name])):
        if os.path.exists(p):
            return p
    raise SystemExit("missing artifact %s" % name)


def id3_end(b):
    if b[:3] != b"ID3":
        return 0
    sz = b[6:10]
    size = (sz[0] << 21) | (sz[1] << 14) | (sz[2] << 7) | sz[3]
    return 10 + size


def tweet_bytes(path):
    """The hexdump in the community dump, parsed back to the stream it printed."""
    txt = open(path, encoding="utf-8", errors="ignore").read()
    hexs = []
    for m in re.finditer(r"^[0-9a-f]{7}:\s*([0-9a-f ]+)$", txt, re.M):
        hexs.append(re.sub(r"\s+", "", m.group(1)))
    return bytes.fromhex("".join(hexs)), txt


def streams(need):
    out = {}
    for name in ("interconnected.mp3", "mp3stego.mp3"):
        b = open(_path(name), "rb").read()
        for label, off in (("start", 0), ("id3", id3_end(b))):
            if off + need <= len(b):
                out["%s@%s" % (name, label)] = np.frombuffer(b[off:off + need], dtype=np.uint8).astype(np.int64) % N
    tw, txt = tweet_bytes(_path("twitter_chars.md"))
    print("tweet stream parsed: %d bytes" % len(tw))
    if len(tw) >= need:
        out["tweet@start"] = np.frombuffer(tw[:need], dtype=np.uint8).astype(np.int64) % N
    hx = np.frombuffer(txt.encode("utf-8"), dtype=np.uint8).astype(np.int64)
    if hx.size >= need:
        out["tweet_text_ascii"] = hx[:need] % N
    digs = np.array([int(c, 16) for c in re.sub(r"[^0-9a-fA-F]", "", txt)], dtype=np.int64)
    if digs.size >= need:
        out["tweet_hexdigits"] = digs[:need] % N
    return out


def main():
    n = int(sys.argv[1]) if len(sys.argv) > 1 else 3000
    reps = 8
    from lane_drift_dp import score_drift
    import lane_keyspace_batch as KB
    import lane_continuous2 as lc
    L2 = KB.model()
    C = [r for pg in lc.pages_unsolved() for r in pg][:n]
    need = n + 1400
    cands = streams(need)
    rng = np.random.default_rng(761)
    null = [score_drift(C, rng.integers(0, 256, need, dtype=np.uint8).astype(np.int64) % N, L2, supp=SUPP)
            for _ in range(reps)]
    mu, sd = float(np.mean(null)), float(np.std(null))
    print("null (%d random streams, n=%d): %.4f +- %.4f" % (reps, n, mu, sd))
    print("%24s %10s %8s" % ("stream", "score", "z"))
    best = (-1e18, None)
    for name, K in cands.items():
        sc = score_drift(C, K, L2, supp=SUPP)
        z = (sc - mu) / max(sd, 1e-9)
        print("%24s %10.4f %8.2f" % (name, sc, z))
        if z > best[0]:
            best = (z, name)
    print("best: %s z %+.2f -> %s" % (best[1], best[0],
                                      "CANDIDATE" if best[0] > 5 else "nothing above the bar"))
    return 0


if __name__ == "__main__":
    sys.exit(main())
