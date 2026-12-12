"""Record the sharper margin on the six-rune gate: the true key's expected rank is about 1, not merely under 297."""
import json
import os
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
LEDGER = os.path.join(HERE, "map-ledger.jsonl")
LED = ["python3", "analysis/map_ledger.py"]


def has(tok):
    return tok in subprocess.run(LED + ["search", tok], capture_output=True, text=True).stdout


EXPS = [
    dict(id="EXP-343-SHIFTMARGIN", lane="343",
         question="How far is a known six-rune key above the screen's noise really, and does the two-shift restriction "
                  "cost the sweep anything?",
         method="The known key was scored on its control page under the screen's own two shifts and again with four, "
                "with 400 000 random keys scored under each so the mean, spread and maximum come from the same "
                "instrument; the Gaussian extrapolation then gives how many of the full 594 823 381 keys would beat the "
                "true key's score (analysis/probe_340_shifts.py).",
         result="The true key scores -8.4554 either way - the extra shifts do not help it, so two are enough for this "
                "page. Against 400 000 random keys the two-shift screen gives mean -14.6952, sd 0.8124, maximum -10.2670, "
                "and the true key sits at z 7.68, which extrapolates to 4.7 x 10^-6 expected beaters in the full space. "
                "With four shifts the noise rises to -13.9375 with sd 0.6823 and the true key sits at z 8.03, or 2.8 x "
                "10^-7 expected beaters. So the true key's rank is about 1, and the rule-of-three bound of 297 quoted in "
                "EXP-341 is a bound on a sample, not a description of the sweep.",
         verdict="pass", artifact="analysis/probe_340_shifts.py"),
]

AMEND = (" Margin sharpened in EXP-343-SHIFTMARGIN: the true key sits at z 7.68 against 400 000 random keys scored by "
         "the same two-shift screen, which extrapolates to 4.7 x 10^-6 expected beaters in the full 594 823 381, so its "
         "rank is about 1 rather than the 297 the rule-of-three sample bound allowed; allowing four shifts instead of "
         "two lifts z to 8.03 without changing the true key's own score at all.")


def main():
    for e in EXPS:
        if has(e["id"]):
            print("present", e["id"])
            continue
        subprocess.run(LED + ["experiment", "--id", e["id"], "--lane", e["lane"], "--question", e["question"],
                              "--method", e["method"], "--result", e["result"], "--verdict", e["verdict"],
                              "--artifact", e["artifact"]], check=True)
    with open(LEDGER, encoding="utf-8") as fh:
        lines = fh.readlines()
    out, hit = [], 0
    for line in lines:
        rec = json.loads(line) if line.strip() else None
        if rec and rec.get("id") in ("K-INST-17", "K-INST-18"):
            rec["detail"] = rec.get("detail", "").split(" Margin sharpened")[0] + AMEND
            line = json.dumps(rec, ensure_ascii=False) + "\n"
            hit += 1
        out.append(line)
    with open(LEDGER + ".tmp", "w", encoding="utf-8") as fh:
        fh.writelines(out)
    os.replace(LEDGER + ".tmp", LEDGER)
    print("amended", hit)
    subprocess.run(LED + ["build"], check=True)
    subprocess.run(["python3", "analysis/hypothesis_register.py"], check=True)
    return 0


if __name__ == "__main__":
    sys.exit(main())
