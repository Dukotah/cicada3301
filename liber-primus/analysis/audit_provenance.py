#!/usr/bin/env python3
"""Provenance audit: does every number the unverified claims quote exist in an artifact?

The recomputation passes handle the claims that are decidable from the corpus. The rest quote
results of expensive sweeps and instruments -- "best -13.0298 against a bar of -12.0602", "power
0.000 on the deletion class" -- which cannot be recomputed in a minute but *can* be traced: if
the number appears nowhere in the artifacts on disk, then the claim is not pinned to anything
and nobody can check it later. That is the failure the ledger's evidence pin exists to prevent,
and this pass finds the cases the migration left unpinned.

It is deliberately not a proof: a number found in a file does not mean the file says what the
claim says. It is a filter that separates "was measured somewhere" from "is only remembered".

Output: per claim, how many of its quotable numbers were located, in which file, and the list of
claims that trace to nothing.

Usage: python3 analysis/audit_provenance.py [--min-digits 3] [--limit 0]
"""
from __future__ import annotations

import argparse
import collections
import glob
import json
import os
import re

HERE = os.path.dirname(os.path.abspath(__file__))
LP = os.path.dirname(HERE)
LEDGER = os.path.join(HERE, "map-ledger.jsonl")

# artifacts that can carry a measured number; generated docs and the ledger itself excluded,
# because a claim citing the map or the register is circular
GLOBS = ["analysis/*.log", "analysis/*.json", "analysis/*.md", "analysis/*.txt",
         "docs/*.md", "data/sources/*.md"]
EXCLUDE = {"LP2-KNOWN-MAP.md", "MAP-STATE.md", "HYPOTHESES.md", "map-ledger.jsonl"}

NUM = re.compile(r"[-−]?\d+\.\d{%d,}")


def build_index(min_digits):
    pat = re.compile(r"[-−]?\d+\.\d{%d,}" % min_digits)
    index = collections.defaultdict(set)   # number -> files
    files = []
    for g in GLOBS:
        files.extend(glob.glob(os.path.join(LP, g)))
    for path in files:
        base = os.path.basename(path)
        if base in EXCLUDE or "audit_" in base or base.startswith("_"):
            continue
        try:
            txt = open(path, encoding="utf-8", errors="ignore").read()
        except OSError:
            continue
        for m in pat.finditer(txt):
            index[m.group(0).replace("−", "-")].add(os.path.relpath(path, LP))
    return index, len(files)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--min-digits", type=int, default=3)
    ap.add_argument("--limit", type=int, default=0)
    args = ap.parse_args()
    pat = re.compile(r"[-−]?\d+\.\d{%d,}" % args.min_digits)

    index, nfiles = build_index(args.min_digits)
    print("indexed %d files, %d distinct numbers of >= %d decimals"
          % (nfiles, len(index), args.min_digits))

    claims = []
    for line in open(LEDGER, encoding="utf-8"):
        r = json.loads(line)
        if r.get("kind") == "claim" and r.get("epistemic") == "unverified":
            claims.append(r)
    claims.sort(key=lambda r: r.get("id", ""))
    if args.limit:
        claims = claims[:args.limit]

    print("\n%-12s %5s %5s  %s" % ("claim", "found", "of", "where / what is missing"))
    orphans, partial, full = [], [], []
    for r in claims:
        blob = " ".join([str(r.get("text", "")), str(r.get("detail", ""))])
        nums = [m.group(0).replace("−", "-") for m in pat.finditer(blob)]
        # percentages quoted as "3.464 %" are decimals too; keep them, they are the point
        if not nums:
            groups = ["(no decimal numbers quoted)"]
            verdict = "n/a"
        else:
            hit = [n for n in nums if n in index]
            miss = [n for n in nums if n not in index]
            where = ""
            if hit:
                where = os.path.basename(sorted(index[hit[0]])[0])
            groups = ["%d/%d in %s" % (len(hit), len(nums), where or "-")]
            if miss:
                groups.append("missing: " + ", ".join(miss[:4]))
            verdict = "full" if not miss else ("partial" if hit else "orphan")
            {"full": full, "partial": partial}.get(verdict, orphans) \
                if verdict != "orphan" else orphans
            if verdict == "full":
                full.append(r["id"])
            elif verdict == "partial":
                partial.append(r["id"])
            else:
                orphans.append(r["id"])
        print("%-12s %5s %5s  %s"
              % (r["id"], verdict if verdict == "n/a" else groups[0].split("/")[0],
                 len(re.findall(pat, blob)), " | ".join(groups)))

    print("\n%d claims checked: %d trace fully, %d partially, %d trace to nothing"
          % (len(claims), len(full), len(partial), len(orphans)))
    print("orphans: %s" % (", ".join(orphans) if orphans else "none"))
    out = os.path.join(HERE, "audit_provenance.json")
    with open(out, "w", encoding="utf-8") as fh:
        json.dump({"full": full, "partial": partial, "orphans": orphans}, fh, indent=1)
    print("wrote", os.path.relpath(out, LP))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
