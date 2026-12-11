#!/usr/bin/env python3
"""Record lane 238: three cheap provenance eliminations for the payload.

Run: python3 analysis/record_lane238.py
"""
from __future__ import annotations

import json
import os
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
LP = os.path.dirname(HERE)
CLI = [sys.executable, os.path.join(HERE, "map_ledger.py")]


def run(args):
    r = subprocess.run(CLI + args, capture_output=True, text=True, cwd=LP)
    if r.returncode:
        print("FAILED:", " ".join(args))
        print(r.stdout, r.stderr)
        raise SystemExit(1)
    print(r.stdout.strip())


def existing():
    out = set()
    with open(os.path.join(LP, "analysis", "map-ledger.jsonl"), encoding="utf-8") as f:
        for line in f:
            if line.strip():
                out.add(json.loads(line)["id"])
    return out


def rec(kind, **kw):
    if kw["id"] in existing():
        print("already recorded %s" % kw["id"])
        return
    args = [kind, "--id", kw.pop("id")]
    extra = kw.pop("evidence2", None)
    a2 = kw.pop("artifact2", None)
    for k, v in kw.items():
        if v:
            args += ["--" + k.replace("_", "-"), v]
    if extra:
        args += ["--evidence", extra]
    if a2:
        args += ["--artifact", a2]
    run(args)


def main():
    rec("claim",
        id="K-EX-27",
        text="The payload is not an RSA modulus and not any of the three 2048-bit onion objects: "
             "as a big integer it is 2048 bits with the top bit set but its low byte is 0x50, so "
             "it is even and cannot be a modulus, and it agrees with rsahex_avowy_3301, "
             "rsahex_cu343_761 and rsahex_fv7ly_1033 at 3, 1 and 1 bytes of 256 in either "
             "direction",
        detail="The width is the reason this needed doing: 2048 bits is exactly the RSA material "
               "the operators published, and three 256-byte files in "
               "analysis/armada_osint/onions_ibotpeaches are named for it. Both readings are dead "
               "by arithmetic rather than by taste -- a modulus must be odd, and this is even in "
               "big-endian and would drop to 2047 bits in little-endian. The same search shows "
               "where the blob already lived in this repository: analysis/round18/L5-payload/"
               "payload_resolved.bin is byte-identical, so the object has been in hand since round "
               "18 under a different name.",
        epistemic="bounded",
        evidence="analysis/lane_238.json",
        section="0. Recorded by experiments",
        lane="238")

    rec("experiment",
        id="EXP-238-PROVENANCE",
        question="Is the 256-byte payload one of the 2048-bit objects the operators published, or "
                 "any repeated artifact in the tree?",
        method="compare against the three rsahex objects as-is and reversed; read the blob as a "
               "big integer in both endiannesses; scan the whole repository for the bytes and for "
               "the hex prefix",
        result="3, 1 and 1 bytes of 256 agree with the rsahex objects (chance); 2048 bits with the "
               "top bit set but an even low byte, so no modulus; the only in-tree hit is "
               "analysis/round18/L5-payload/payload_resolved.bin, byte-identical",
        verdict="negative",
        artifact="analysis/lane_238.json",
        lane="238")

    print("\nlane 238 recorded")


if __name__ == "__main__":
    main()
