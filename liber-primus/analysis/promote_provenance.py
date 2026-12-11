#!/usr/bin/env python3
"""Promote the claims whose numbers the provenance audit traced to a real artifact.

The recomputation passes can only settle claims that are cheap to recompute. The rest quote
results of expensive sweeps, and for those the honest question is narrower: *is the number
pinned to a file at all?* `audit_provenance.py` answers that. This script acts on it:

  * a claim whose every quoted number is found in an artifact is promoted to `established`
    or `bounded` (whichever it already was claiming to be) with that artifact pinned;
  * a claim with a number that traces nowhere keeps its status, but the finding is written
    into its own record, so the register stops implying that the number is merely unpinned
    when in fact it is unlocatable.

Preference for the pin: a JSON artifact beats a markdown report, which beats a live log --
a log that a running sweep keeps rewriting would show up as drift within hours.

Usage: python3 analysis/promote_provenance.py [--dry-run]
"""
from __future__ import annotations

import argparse
import glob
import json
import os
import re
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
LP = os.path.dirname(HERE)
LEDGER = os.path.join(HERE, "map-ledger.jsonl")
GLOBS = ["analysis/*.log", "analysis/*.json", "analysis/*.md", "analysis/*.txt",
         "docs/*.md", "data/sources/*.md"]
EXCLUDE = {"LP2-KNOWN-MAP.md", "MAP-STATE.md", "HYPOTHESES.md", "map-ledger.jsonl"}
NUM = re.compile(r"[-−]?\d+\.\d{3,}")


def rank(path):
    ext = os.path.splitext(path)[1]
    return {".json": 0, ".md": 1, ".txt": 2, ".log": 3}.get(ext, 4)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--dry-run", action="store_true")
    args = ap.parse_args()

    index = {}          # number -> {file: count}
    for g in GLOBS:
        for path in glob.glob(os.path.join(LP, g)):
            base = os.path.basename(path)
            if base in EXCLUDE or "audit_" in base or base.startswith("_"):
                continue
            try:
                txt = open(path, encoding="utf-8", errors="ignore").read()
            except OSError:
                continue
            rel = os.path.relpath(path, LP)
            for m in NUM.finditer(txt):
                n = m.group(0).replace("−", "-")
                index.setdefault(n, {})
                index[n][rel] = index[n].get(rel, 0) + 1

    claims = []
    for line in open(LEDGER, encoding="utf-8"):
        r = json.loads(line)
        if r.get("kind") == "claim" and r.get("epistemic") == "unverified":
            claims.append(r)

    promoted, flagged, skipped = [], [], []
    for r in claims:
        blob = " ".join([str(r.get("text", "")), str(r.get("detail", ""))])
        nums = sorted({m.group(0).replace("−", "-") for m in NUM.finditer(blob)})
        if not nums:
            skipped.append(r["id"])
            continue
        hit = [n for n in nums if n in index]
        miss = [n for n in nums if n not in index]
        # best file = covers the most numbers, then the most stable extension
        score = {}
        for n in hit:
            for f, c in index[n].items():
                score[f] = score.get(f, 0) + 1
        if not score:
            flagged.append((r["id"], nums))
            reason = ("its numbers trace to no artifact on disk (%s); treat the number as "
                      "remembered, not measured, until someone re-runs the lane" %
                      ", ".join(nums))
            if not args.dry_run:
                subprocess.run([sys.executable, os.path.join(HERE, "map_ledger.py"),
                                "promote", "--id", r["id"], "--to", "unverified",
                                "--reason", reason], cwd=LP, check=True,
                               capture_output=True)
            print("FLAG  %-12s %-40s %s" % (r["id"], ", ".join(nums), "no artifact"))
            continue
        best = sorted(score.items(), key=lambda kv: (-kv[1], rank(kv[0]), kv[0]))[0][0]
        if r["id"].startswith("K-AUD"):
            # community claims quoted here: a located number says nothing about whether the
            # claim is true, so they are left for a content audit
            print("SKIP  %-12s %-34s community claim, needs a content audit"
                  % (r["id"], best))
            skipped.append(r["id"])
            continue
        # Provenance is pinning, not verification: the artifact contains the number, which
        # is not the same as the artifact confirming the claim. Status is left alone.
        to = "unverified"
        reason = ("pinned by the provenance audit: %d of %d quoted numbers occur in %s%s -- "
                  "located, not recomputed"
                  % (len(hit), len(nums), best,
                     "" if not miss else "; not located: " + ", ".join(miss)))
        if not args.dry_run:
            subprocess.run([sys.executable, os.path.join(HERE, "map_ledger.py"),
                            "promote", "--id", r["id"], "--to", to, "--reason", reason,
                            "--evidence", best], cwd=LP, check=True, capture_output=True)
        promoted.append(r["id"])
        print("%-6s %-12s %-34s %s%s"
              % ("PROMO" if not miss else "PART", r["id"], best,
                 reason, "" if not miss else "  <- incomplete"))

    print("\n%d promoted, %d flagged as untraceable, %d quote no decimals (different pass)"
          % (len(promoted), len(flagged), len(skipped)))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
