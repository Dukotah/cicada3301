#!/usr/bin/env python3
"""Record lane 253: the sweeps stop silently, and what restarting them restores.

Run: python3 analysis/record_lane253.py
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


def main():
    if "EXP-253-STALL" in existing():
        print("already recorded EXP-253-STALL")
        return
    run(["experiment",
         "--id", "EXP-253-STALL",
         "--question",
         "How do the GPU sweeps fail, and how much does a checkpointed restart recover?",
         "--method",
         "compare the three running sweeps' log and checkpoint mtimes against the clock, their reported "
         "cumulative rate and nvidia-smi, then restart each from its checkpoint with setsid nohup and "
         "measure the new rate on the same slice",
         "--result",
         "all three lanes froze at 22:46 while their processes kept 82-92 % CPU and nvidia-smi read 0 %: "
         "no log line and no checkpoint for 34 minutes. A checkpointed restart on the identical slice runs "
         "at 100 % GPU and 3 362 911 seeds/s where the frozen process reported 4 135/s, and the driver "
         "lane resumed exactly from its stored offsets (367 058 944 -> 367 558 656 and 1 082 886 826 -> "
         "1 083 386 538) at 44-46 k/s. The failure is silent: a live process, a healthy-looking CPU number "
         "and a stale file. The tell is the pair (log mtime, nvidia-smi)",
         "--verdict", "pass",
         "--artifact", "analysis/gl_vdelete_hi.log",
         "--artifact", "analysis/gl_vdelete_hi.json",
         "--lane", "253"])

    run(["claim",
         "--id", "K-INST-14",
         "--text",
         "A GPU lane can die silently: the process stays alive and busy while it makes no progress, so a "
         "lane's health has to be read from its log mtime and nvidia-smi, never from the process list",
         "--detail",
         "Observed on 2026-12-11 at 22:46 on this machine: three sweeps froze together, 34 minutes without "
         "a log line or a checkpoint, CPU 82-92 %, GPU 0 %, while a fresh cupy matmul completed in 0.72 s "
         "and a restart on the same slice ran at 100 % GPU. A restart from the checkpoint costs at most one "
         "chunk. The glibc two-offset space is now covered by two checkpoints, gl_vdelete.json for "
         "0..2^31 and gl_vdelete_hi.json for 2^31..2^32, so killing and restarting a lane does not redo "
         "work.",
         "--epistemic", "established",
         "--evidence", "analysis/gl_vdelete_hi.log",
         "--section", "0. Recorded by experiments",
         "--lane", "253"])

    print("\nlane 253 recorded")


if __name__ == "__main__":
    main()
