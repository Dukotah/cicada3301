"""C28-C37 checker: is a claimed armada round (Rounds 52-61, docs/ARMADA-ROADMAP.md) complete enough to hand back?

    python challenges/c28_armada_round.py --list
    python challenges/c28_armada_round.py --self-test
    python challenges/c28_armada_round.py --round 52 [--dir liber-primus/analysis/round52]

Why this exists. Fifty-one rounds taught this repo that the expensive failures are not wrong answers but
incomplete hand-backs: a lane whose PREREG was written after the result, a negative with no planted control, a
red-team lane that never ran, results that exist only in a side clone, a SYNTHESIS nobody can find. The roadmap
pre-aims ten rounds for outside contributors; this script is the mechanical half of "done". It does not judge the
science (the coordinator's own red-team pass does that). It checks that every piece the handoff contract names is
present, parses, and obeys the ledger's soundness rules, so that adjudication is a diff and not a conversation.

What it checks (the handoff contract, docs/ARMADA-ROADMAP.md "How to claim and run a round"):
  round folder      CAMPAIGN-PLAN.md, SYNTHESIS.md (<= ~1 page: 120 lines / 10 KB; longer is a warning)
  lanes             >= 2 lane folders; each has PREREG.md, prereg.sha256 (64-hex + "*PREREG.md" line), RESULTS.md,
                    results.json (parses), ledger_row.json (parses; one row or a list of rows)
  red team          at least one lane whose RESULTS.md reports FOUND-ERROR or NO-ERROR-FOUND
  ledger rows       every row has the validator's required fields; status is in LEDGER.json's controlled vocabulary;
                    a negative row has positive_control == "passed", threshold_fixed_in_advance == true, a non-empty
                    not_covered and a three_conditionals block (the Aiming Test's Q4); no row may be filed as a
                    positive: a bar-clearing survivor is `flagged-for-oracle`, never auto-certified (doctrine 4.9)
  round-specific    the artefact each brief says must ship regardless of result (see ROUNDS below)

Finish line: exit 0 ("CONTRACT COMPLETE") on the folder you hand back in your PR. Paste the output in the round's
[armada] issue when you call it done. The coordinator then pins the round number, runs its own X1 pass, and credits
you in the rows, the commit and docs/HISTORY.md. Exit 1 lists what is missing. Exit 2 is a usage error.

Self-test: builds a minimal passing round in a temp dir and confirms exit 0; then breaks it four ways (missing red
team, unsound negative, bad prereg hash line, a row filed as positive) and confirms each fails with the right message.
"""
from __future__ import annotations

import argparse
import json
import os
import re
import shutil
import sys
import tempfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
LEDGER = os.path.join(ROOT, "liber-primus", "LEDGER.json")

# challenge id -> (round, title, artefacts that must ship regardless of result; paths relative to the round dir
#                  unless they start with "/" which means relative to liber-primus/)
ROUNDS = {
    "C28": (52, "Tell M3L from the coin", ["gate.py"]),
    "C29": (53, "Finish the exact side-channel, re-score S2 on panel 14", []),
    "C30": (54, "A register-matched unshuffle statistic", []),
    "C31": (55, "The 19 % leak as a pipeline fingerprint", []),
    "C32": (56, "T7 with fewer parameters", ["t7_prediction_check.py"]),
    "C33": (57, "Re-adjudicate the conditional word-indexed rows", []),
    "C34": (58, "The construction axis at scale", ["K2*/power_table.json"]),
    "C35": (59, "Every mark on the page, as data", ["/data/page-marks.json"]),
    "C36": (60, "Transcription lineage independence", ["/data/TRANSCRIPTION-ERROR-BOUND.md"]),
    "C37": (61, "Red team of 52-60, and the consolidated ceiling", []),
}
BY_ROUND = {v[0]: k for k, v in ROUNDS.items()}

REQUIRED = ["id", "round", "lane", "date", "status", "hypothesis", "result"]
NEGATIVE_STATUSES = {"negative", "measured-negative", "inconclusive-negative"}
POSITIVE_WORDS = {"positive", "solved", "confirmed", "hit"}
SHA_LINE = re.compile(r"^[0-9a-f]{64}\s+\*?PREREG\.md\s*$", re.M)
RED_TEAM_MARK = re.compile(r"\b(FOUND-ERROR|NO-ERROR-FOUND)\b")


def _statuses():
    try:
        doc = json.load(open(LEDGER, encoding="utf-8"))
        st = set(doc.get("statuses") or [])
        neg = set(doc.get("negative_statuses") or []) or NEGATIVE_STATUSES
        return st, neg | NEGATIVE_STATUSES
    except Exception:
        return set(), NEGATIVE_STATUSES


def _read(p):
    with open(p, encoding="utf-8", errors="replace") as f:
        return f.read()


def check_round(rdir: str, rnum: int, lp_root: str | None = None):
    """Return (errors, warnings, notes)."""
    errors, warns, notes = [], [], []
    lp_root = lp_root or os.path.join(ROOT, "liber-primus")
    if not os.path.isdir(rdir):
        return [f"round folder not found: {rdir}"], warns, notes

    for name in ("CAMPAIGN-PLAN.md", "SYNTHESIS.md"):
        p = os.path.join(rdir, name)
        if not os.path.isfile(p):
            errors.append(f"missing {name}")
        elif name == "SYNTHESIS.md":
            txt = _read(p)
            if len(txt.splitlines()) > 120 or len(txt.encode()) > 10_000:
                warns.append("SYNTHESIS.md is longer than a page (120 lines / 10 KB); keep the long form in PAPER.md")

    lanes = sorted(d for d in os.listdir(rdir)
                   if os.path.isdir(os.path.join(rdir, d)) and not d.startswith((".", "_")) and d != "__pycache__")
    lanes = [d for d in lanes if os.path.isfile(os.path.join(rdir, d, "PREREG.md"))
             or os.path.isfile(os.path.join(rdir, d, "RESULTS.md"))]
    if len(lanes) < 2:
        errors.append(f"need >= 2 lane folders with PREREG.md/RESULTS.md, found {len(lanes)}")
    statuses, negatives = _statuses()
    red_team = False
    rows_seen = 0
    for lane in lanes:
        ld = os.path.join(rdir, lane)
        for name in ("PREREG.md", "RESULTS.md", "results.json", "ledger_row.json", "prereg.sha256"):
            if not os.path.isfile(os.path.join(ld, name)):
                errors.append(f"[{lane}] missing {name}")
        sp = os.path.join(ld, "prereg.sha256")
        if os.path.isfile(sp) and not SHA_LINE.search(_read(sp)):
            errors.append(f"[{lane}] prereg.sha256 has no '<sha256>  *PREREG.md' line (commit it before any output)")
        rp = os.path.join(ld, "RESULTS.md")
        if os.path.isfile(rp) and RED_TEAM_MARK.search(_read(rp)):
            red_team = True
        jp = os.path.join(ld, "results.json")
        if os.path.isfile(jp):
            try:
                json.load(open(jp, encoding="utf-8"))
            except Exception as ex:
                errors.append(f"[{lane}] results.json does not parse: {ex}")
        lrp = os.path.join(ld, "ledger_row.json")
        if os.path.isfile(lrp):
            try:
                rows = json.load(open(lrp, encoding="utf-8"))
            except Exception as ex:
                errors.append(f"[{lane}] ledger_row.json does not parse: {ex}")
                continue
            if isinstance(rows, dict):
                rows = [rows]
            for row in rows:
                rows_seen += 1
                rid = row.get("id", f"{lane}/<no id>")
                for k in REQUIRED:
                    if not row.get(k):
                        errors.append(f"[{rid}] ledger row missing `{k}`")
                st = str(row.get("status", "")).lower()
                if statuses and row.get("status") not in statuses:
                    errors.append(f"[{rid}] status {row.get('status')!r} not in LEDGER.json's controlled vocabulary")
                if st in POSITIVE_WORDS:
                    errors.append(f"[{rid}] filed as {st!r}: a bar-clearing survivor is `flagged-for-oracle`, "
                                  f"never auto-certified (ARMADA-DOCTRINE 4.9, HUMAN-ORACLE.md)")
                if row.get("status") in negatives:
                    if row.get("positive_control") != "passed":
                        errors.append(f"[{rid}] UNSOUND NEGATIVE: positive_control={row.get('positive_control')!r}; "
                                      f"plant, prove recovery, then trust silence")
                    if row.get("threshold_fixed_in_advance") is not True:
                        errors.append(f"[{rid}] negative whose threshold was not fixed in advance")
                    if not row.get("not_covered"):
                        errors.append(f"[{rid}] negative with empty not_covered (an unbounded claim)")
                    if not row.get("three_conditionals"):
                        errors.append(f"[{rid}] negative without three_conditionals "
                                      f"(key_space / transition_model / adjudicator_register)")
                    if row.get("coverage") in (None, ""):
                        warns.append(f"[{rid}] negative with null coverage")
    if not red_team:
        errors.append("no red-team lane: one lane's RESULTS.md must report FOUND-ERROR or NO-ERROR-FOUND "
                      "for each of the round's own claims (doctrine R6)")
    if rows_seen == 0 and lanes:
        errors.append("no ledger rows at all; every lane files at least one ledger_row.json")

    cid = BY_ROUND.get(rnum)
    if cid:
        import glob
        for art in ROUNDS[cid][2]:
            base = lp_root if art.startswith("/") else rdir
            pat = os.path.join(base, art.lstrip("/"))
            if not glob.glob(pat):
                errors.append(f"round {rnum} ({cid}) must ship {art} regardless of result (see its brief)")
    notes.append(f"{len(lanes)} lane folder(s), {rows_seen} ledger row(s), red team {'present' if red_team else 'ABSENT'}")
    return errors, warns, notes


def _write(p, s):
    os.makedirs(os.path.dirname(p), exist_ok=True)
    with open(p, "w", encoding="utf-8") as f:
        f.write(s)


def _mk_round(tmp, rnum=52, *, red=True, sound=True, sha_ok=True, positive=False, artefact=True):
    rd = os.path.join(tmp, f"round{rnum}")
    _write(os.path.join(rd, "CAMPAIGN-PLAN.md"), "# plan\n")
    _write(os.path.join(rd, "SYNTHESIS.md"), "# synthesis\n\nLP2 is not solved.\n")
    row = {"id": f"R{rnum}-S1-TEST", "round": str(rnum), "lane": "S1", "date": "2027-01-01",
           "status": "negative", "hypothesis": "h", "result": "r", "threshold": "z 9.5",
           "threshold_fixed_in_advance": True, "positive_control": "passed" if sound else "not-run",
           "not_covered": "everything else", "coverage": "1 of 1",
           "three_conditionals": {"key_space": "k", "transition_model": "t", "adjudicator_register": "panel-R51-14"}}
    if positive:
        row["status"] = "positive"
    for lane, is_red in (("S1-statzoo", False), ("R1-redteam", True)):
        ld = os.path.join(rd, lane)
        _write(os.path.join(ld, "PREREG.md"), "# prereg\n")
        _write(os.path.join(ld, "prereg.sha256"),
               ("a" * 64 + "  *PREREG.md\n") if sha_ok else "not a hash\n")
        _write(os.path.join(ld, "RESULTS.md"),
               "# results\n\n| claim | verdict |\n|---|---|\n| S1 ROC | NO-ERROR-FOUND |\n" if (is_red and red) else "# results\n")
        _write(os.path.join(ld, "results.json"), "{}\n")
        r = dict(row); r["id"] = f"R{rnum}-{lane[:2]}-TEST"; r["lane"] = lane[:2]
        _write(os.path.join(ld, "ledger_row.json"), json.dumps(r))
    if artefact:
        _write(os.path.join(rd, "gate.py"), "print('gate')\n")
    return rd


def self_test() -> int:
    tmp = tempfile.mkdtemp(prefix="c28_")
    ok = True
    try:
        e, w, n = check_round(_mk_round(tmp), 52)
        print("[pass-case]", "OK" if not e else e); ok &= not e
        cases = [
            ("no red team", dict(red=False), "no red-team lane"),
            ("unsound negative", dict(sound=False), "UNSOUND NEGATIVE"),
            ("bad prereg hash", dict(sha_ok=False), "prereg.sha256"),
            ("filed positive", dict(positive=True), "flagged-for-oracle"),
            ("missing gate.py", dict(artefact=False), "must ship gate.py"),
        ]
        for i, (label, kw, needle) in enumerate(cases):
            sub = os.path.join(tmp, f"case{i}")
            e, _, _ = check_round(_mk_round(sub, **kw), 52)
            hit = any(needle in x for x in e)
            print(f"[{label}]", "rejected as expected" if hit else f"NOT REJECTED: {e}")
            ok &= hit
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    print("SELF-TEST", "PASS" if ok else "FAIL")
    return 0 if ok else 1


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--round", type=int, help="forecast round number (52-61) or the number the coordinator pinned")
    ap.add_argument("--challenge", help="challenge id C28..C37 (alternative to --round)")
    ap.add_argument("--dir", help="round folder (default liber-primus/analysis/round<N>)")
    ap.add_argument("--list", action="store_true")
    ap.add_argument("--self-test", action="store_true")
    a = ap.parse_args(argv)
    if a.self_test:
        return self_test()
    if a.list:
        for cid, (r, t, arts) in ROUNDS.items():
            print(f"{cid}  Round {r:>2}  {t}" + (f"   must ship: {', '.join(arts)}" if arts else ""))
        return 0
    rnum = a.round
    if a.challenge:
        if a.challenge.upper() not in ROUNDS:
            print("unknown challenge id; see --list"); return 2
        rnum = ROUNDS[a.challenge.upper()][0]
    if rnum is None:
        ap.print_usage(); return 2
    rdir = a.dir or os.path.join(ROOT, "liber-primus", "analysis", f"round{rnum}")
    cid = BY_ROUND.get(rnum, "(unlisted round; contract checks only)")
    print(f"Round {rnum} / {cid}: {rdir}")
    errors, warns, notes = check_round(rdir, rnum)
    for x in notes: print("  .", x)
    for x in warns: print("  ?", x)
    for x in errors: print("  X", x)
    if errors:
        print(f"\nCONTRACT INCOMPLETE: {len(errors)} item(s) missing. Fix them before calling the round done.")
        return 1
    print("\nCONTRACT COMPLETE. Paste this output in the round's [armada] issue; the coordinator's X1 pass comes next.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
