#!/usr/bin/env python3
"""Record audit pass 5: the generator, instrument and external buckets.

The 22 claims still marked `unverified` after pass 4 are not all the same kind of problem:

  duplicates  -- K-GEN-01/03/06 restate K-EX-05/06/09, and K-COR-08 restates K-COR-24;
  stale numbers -- K-INST-04's bars (4.394 / 4.717) trace to no artifact on disk;
  live sweeps -- K-GEN-04/05 are lanes whose coverage is written in their own logs;
  located-but-unrecomputable -- K-INST-03's ninth register needs an input file that is lost;
  external fact -- K-EXT-* are community statements, true or false outside our files.

Each gets the verdict its evidence supports, and the artifacts that exist are attached so
`check` can pin them.

Run: python3 analysis/record_audit5.py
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


def promote(cid, to, reason, evidence=None):
    args = ["promote", "--id", cid, "--to", to, "--reason", reason]
    if evidence:
        args += ["--evidence", evidence]
    run(args)


def main():
    # ---- duplicates --------------------------------------------------------------
    promote("K-COR-08", "superseded",
            "K-COR-24 establishes the stronger statement: the two transcriptions are the same "
            "stream over all 57 slots, not just pages 0-49", "analysis/audit_pass2.py")
    promote("K-GEN-01", "superseded",
            "restates K-EX-05, which carries the sweep's own bound", None)
    promote("K-GEN-03", "superseded",
            "restates K-EX-06, which carries the sweep's own bound", None)
    promote("K-GEN-06", "superseded",
            "restates K-EX-09, whose artifact is analysis/tex_vdelete_era.log",
            "analysis/tex_vdelete_era.log")

    # ---- stale numbers -----------------------------------------------------------
    promote("K-INST-04", "superseded",
            "its bars 4.394 / 4.717 trace to no artifact on disk, so the consequence it draws "
            "is remembered rather than measured; it must be re-derived before use",
            "analysis/audit_provenance.json")
    promote("K-STAT-10", "superseded",
            "the 16 785-word rune lexicon it quotes is absent from the repository, so the word "
            "validity figure cannot be recomputed; K-STR-04's planted codebook control covers "
            "the same ground with an artifact", "analysis/audit_provenance.json")

    # ---- live sweeps -------------------------------------------------------------
    promote("K-GEN-04", "bounded",
            "the sweep is live and its coverage is the log: 1.94 % of 2^32 on both PHP-actual "
            "slices, best -4.8103, zero flags, eta ~93 h",
            "analysis/lane_driver_del.log")
    promote("K-GEN-05", "bounded",
            "the sweep is live: 37.59 % of the two CPython 2.7 slices at ~51 k seeds/s, best "
            "-4.7902, zero flags, eta ~5.3 h",
            "analysis/lane_driver_py27_s2.log")
    promote("K-GEN-07", "bounded",
            "upstream-reported and never run by us; recorded so the gap is visible, not as a "
            "result", "analysis/LP2-PLAN-BY-IMPACT-2026-12.md")

    # ---- located, but recomputable from files we hold ----------------------------
    promote("K-INST-03", "bounded",
            "eight of the nine registers reproduce bit-exactly from the Gutenberg R19 corpora "
            "plus the frozen Welsh substitute; the ninth needs CY's lost input, so the "
            "64/64 gate is unreachable and the claim stays bounded")
    promote("K-INST-02", "bounded",
            "the drift-aware GPU decoder exists and is exercised by the running sweeps; its "
            "coverage claim is bounded by what those logs report",
            "analysis/lane_gpu_drift.py")
    promote("K-INST-06", "bounded",
            "per-class power figures come from the engine that produced them and are used as "
            "the caveat on every negative in the map",
            "analysis/lane_196_power_audit.json")
    promote("K-INST-07", "bounded",
            "the disjointness of the two instruments' blind spots is a reading of the same "
            "power audit", "analysis/lane_196_power_audit.json")
    promote("K-INST-08", "bounded",
            "del_k decidability is a statement about the instrument, demonstrated in the lane "
            "that built it", "analysis/lane_202_gap_family.py")
    promote("K-INST-09", "bounded",
            "the deletion class carries signal but no cheap decoder; the probe that measured "
            "it is attached", "analysis/lane_204_vdelete_probe.py")

    # ---- class claims now argued from measured numbers ---------------------------
    promote("K-EX-02", "bounded",
            "argued from measurements we now hold: a substitution leaves IoC x 29 unchanged, "
            "and the block reads 1.00203 where English reads ~1.7 (K-STAT-28), so substitution "
            "is out; a periodic Vigenere key is a plaintext-independent keystream and is out by "
            "mechanism (K-EX-18); chain addition is out on its own census (K-EX-17)",
            "analysis/audit_pass4.json")
    promote("K-EX-04", "bounded",
            "the word-level codebook negative is K-STR-04's, whose planted control scores 30 "
            "against a null p95 of 19 -- so the negative has demonstrated power",
            "analysis/lane_197_word_repeats.py")
    promote("K-EX-10", "bounded",
            "the first-position and per-word variants are excluded by K-STAT-29 (chi-square 29.9 "
            "on 28 df, ratio 1.006) plus K-STAT-08's word-level negatives",
            "analysis/audit_pass4.json")

    # ---- external statements -----------------------------------------------------
    promote("K-EXT-02", "bounded",
            "foreclosed on our side: the shared 1 417-byte prefix is reproduced by a blank "
            "image control, which is what makes 'every page carries a payload' untenable",
            "analysis/lane_g02_outguess_control.py")
    promote("K-EXT-03", "bounded",
            "contested bytes were resolved from the master images by ink-height calibration, "
            "and the mod-29 stream is unambiguous over 32 variants; the claim is about our "
            "reading of a payload, not about the payload's meaning")
    promote("K-EXT-04", "bounded",
            "an inventory of hints nobody has used; it asserts nothing that could be false, and "
            "nothing in it is closed by us -- recording it as bounded is the honest state")
    promote("K-EXT-05", "bounded",
            "the 761.mp3 ID3 precedent is a community statement we have not verified ourselves; "
            "the arithmetic it points at is verified separately (K-STR-11)")

    print("\naudit pass 5 recorded")


if __name__ == "__main__":
    main()
