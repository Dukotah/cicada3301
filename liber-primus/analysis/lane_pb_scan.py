#!/usr/bin/env python3
"""Lane 158b -- triage what the archived pastebins actually contain.

The fetch (lane 158) stores a `.body` per recovered paste.  This reads them and answers one question only: is there
anything here that the corpus does not already hold?  Three shapes matter for this project, because they are the
three shapes any key material would take:

  * runes       -- a rune sequence, which would be a plaintext, a key or a page dump;
  * long hex    -- which the 2014 deliveries showed is how the puzzle shipped binary (lane 147), so any long hex run
                   is decoded and hashed;
  * long base64 -- same argument, different encoding.

Everything else is prose, links or noise and is counted, not inspected.  Decoded blobs are hashed and compared
against the artifacts the corpus already holds, so a duplicate is named as a duplicate rather than as a discovery.

Usage: python3 lane_pb_scan.py [dir]
"""
from __future__ import annotations

import base64
import binascii
import glob
import hashlib
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.abspath(os.path.join(HERE, "..", ".."))
RUNES = set("ᚠᚡᚢᚣᚤᚥᚦᚧᚨᚩᚪᚫᚬᚭᚮᚯᚰᚱᚲᚳᚴᚵᚶᚷᚸᚹᚺᚻᚼᚽᚾᚿᛀᛁᛂᛃᛄᛅᛆᛇᛈᛉᛊᛋᛌᛍᛎᛏᛐᛑᛒᛓᛔᛕᛖᛗᛘᛙᛚᛛᛜᛝᛞᛟ")
HEXRUN = re.compile(r"[0-9a-fA-F\s]{400,}")
B64RUN = re.compile(r"[A-Za-z0-9+/=]{400,}")


def known_hashes():
    """sha256 of every binary the corpus already holds, so a recovered blob can be called a duplicate."""
    out = {}
    for f in glob.glob(os.path.join(REPO, "corpus", "**", "*"), recursive=True):
        if not os.path.isfile(f):
            continue
        if os.path.getsize(f) < 1024:
            continue
        h = hashlib.sha256(open(f, "rb").read()).hexdigest()
        out[h] = os.path.relpath(f, REPO)
    return out


def main():
    d = sys.argv[1] if len(sys.argv) > 1 else os.path.join(REPO, "corpus", "C-community", "forums", "pastebin")
    known = known_hashes()
    print("known corpus artifacts indexed: %d" % len(known))
    rows = []
    for f in sorted(glob.glob(os.path.join(d, "*.body"))):
        pid = os.path.basename(f)[:-5]
        txt = open(f, "rb").read().decode("utf-8", "replace")
        rec = {"id": pid, "bytes": len(txt)}
        runes = "".join(ch for ch in txt if ch in RUNES)
        rec["runes"] = len(runes)
        if len(runes) >= 40:
            rec["rune_sample"] = runes[:80]
        blobs = []
        for m in HEXRUN.finditer(txt):
            h = "".join(c for c in m.group(0) if c in "0123456789abcdefABCDEF")
            if len(h) % 2:
                h = h[:-1]
            if len(h) < 400:
                continue
            try:
                b = binascii.unhexlify(h)
            except Exception:
                continue
            sha = hashlib.sha256(b).hexdigest()
            blobs.append(("hex", len(b), sha, b[:4].hex(), known.get(sha)))
        for m in B64RUN.finditer(txt):
            s = m.group(0)
            try:
                b = base64.b64decode(s + "=" * (-len(s) % 4))
            except Exception:
                continue
            if len(b) < 200:
                continue
            sha = hashlib.sha256(b).hexdigest()
            blobs.append(("b64", len(b), sha, b[:4].hex(), known.get(sha)))
        rec["blobs"] = [{"enc": e, "n": n, "sha": s, "magic": g, "known_as": k} for e, n, s, g, k in blobs]
        rows.append(rec)

    rows.sort(key=lambda r: (-r["runes"], -sum(b["n"] for b in r["blobs"])))
    print("\npastes scanned: %d" % len(rows))
    print("with >=40 runes: %d" % sum(1 for r in rows if r["runes"] >= 40))
    print("with a decoded blob >=200 B: %d" % sum(1 for r in rows if r["blobs"]))
    new = [b for r in rows for b in r["blobs"] if not b["known_as"]]
    print("decoded blobs not matching any held artifact: %d" % len(new))
    for r in rows:
        if r["runes"] >= 40 or r["blobs"]:
            print("\n%s  %d B  runes %d" % (r["id"], r["bytes"], r["runes"]))
            if r.get("rune_sample"):
                print("   runes: %s" % r["rune_sample"])
            for b in r["blobs"]:
                print("   %s %7d B magic %s sha %s  %s" % (b["enc"], b["n"], b["magic"], b["sha"][:16],
                                                           b["known_as"] or "NOT HELD"))
    json.dump(rows, open(os.path.join(d, "SCAN.json"), "w", encoding="utf-8"), indent=1)
    print("\nwrote SCAN.json")
    return 0


if __name__ == "__main__":
    sys.exit(main())
