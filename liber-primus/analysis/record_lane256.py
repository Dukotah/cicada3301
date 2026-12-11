#!/usr/bin/env python3
"""Record lane 256: the payload is not a rigid cyclic key.

Run: python3 analysis/record_lane256.py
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
        id="K-EX-28",
        text="The 256 bytes of the code table are not a rigid cyclic key: the coincidence rate at lag 256 "
             "is 0.98897 where the shuffle null gives 0.99396 (z = -0.10), and every multiple of the "
             "payload length is equally flat (512: z -0.69, 1024: +1.82, 2048: -0.33, 4096: -1.64)",
        detail="A periodic key of period L leaves the plaintext's coincidence rate at lag L regardless of "
               "what the key is, so K-OPEN-15's 'the payload is the block's own key' can be tested without "
               "the key, the alignment or a decoder. The profile was computed exactly for all 13 040 lags "
               "by FFT autocorrelation of the 29 symbol indicators over the 12 956-rune enciphered stream, "
               "against 40 global shuffles. Caveat that limits the result: if the anti-repeat filter "
               "consumes keystream on a collision, the key alignment shifts about every 29 runes and the "
               "periodicity is destroyed, so this excludes the rigid version of the hypothesis and has no "
               "power over the drifting one. The route with power remains the known-plaintext alignment on "
               "the totient page.",
        epistemic="bounded",
        evidence="analysis/lane_256_payload_period.py",
        evidence2="analysis/lane_256_period.json",
        section="0. Recorded by experiments",
        lane="256")

    rec("experiment",
        id="EXP-256-PERIOD",
        question="Is there a period of 256 (or a multiple) in the enciphered rune stream, as the "
                 "payload-as-key reading of K-OPEN-15 requires?",
        method="exact coincidence profile for every lag 1..13040 by FFT autocorrelation of the 29 symbol "
               "indicators, normalised to IoC x 29, against 40 global shuffles of the same stream; report "
               "the lags the payload implies (29, 58, 116, 232, 256, 257, 512, 1024, 2048, 4096) and the "
               "whole spectrum",
        result="no period anywhere. Lag 256 gives IoC x 29 = 0.98897 against a null of 0.99396 (z = -0.10); "
               "512 -0.69, 1024 +1.82, 2048 -0.33, 4096 -1.64; lag 29 +0.41 and 58 +1.62. Across all 13 040 "
               "lags 42 exceed z = 3 and 3 exceed z = 4 with none above 5, and the largest values sit at "
               "long lags where the tests are correlated, so nothing stands out. A separate check found "
               "no repeated 8-, 12-, 20- or 30-rune window in the stream at all, so the absence of long "
               "repeats is not an artefact of the profile",
        verdict="negative",
        artifact="analysis/lane_256_payload_period.py",
        artifact2="analysis/lane_256_period.json",
        lane="256")

    print("\nlane 256 recorded")


if __name__ == "__main__":
    main()
