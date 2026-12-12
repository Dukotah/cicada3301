"""Record the drift-tolerant screen measurement, and correct the alarm K-INST-32 raised about the running sweeps."""
import json
import os
import subprocess
import sys

LED = ["python3", "analysis/map_ledger.py"]
HERE = os.path.dirname(os.path.abspath(__file__))
LEDGER = os.path.join(HERE, "map-ledger.jsonl")

DETAIL_32 = ("Block 2 of the master text decodes correctly for sixty-five runes with a fixed phase and then garbles at "
             "position 65, where its first interrupter has already cost the phase a step. But EXP-394-DRIFT measures what "
             "that costs a screen, and the answer is less than it looks: on both solved pages the true key still ranks 1 of "
             "2 001 under the rigid screen at a hundred-rune prefix, z 16.8 and 16.5, because the opening through the first "
             "interrupter is intact. What the drift costs is the tail: over a whole page the same key falls to z 8.4 and "
             "9.0 rigid, against 36.2 and 45.5 when each window picks its own phase. So the sweeps' power figures hold for "
             "their hundred-rune prefix, and it is the fine stage and any whole-page confirmation that should switch to the "
             "phase-free screen (K-INST-33). Whether the unsolved body carries interrupters at the same density is still "
             "not established and is the next experiment.")


def has(tok):
    return tok in subprocess.run(LED + ["search", tok], capture_output=True, text=True).stdout


EXPS = [
    dict(id="EXP-394-DRIFT", lane="394",
         question="Does the phase drift cost a screen the key, and how much does a phase-free screen buy?",
         method="On both solved pages, score the page's own key against 2 000 random keys of the same length under three "
                "screens: rigid at shift 0, rigid allowing the two shifts the sweeps use, and free - each twenty-five-rune "
                "window choosing its own phase from all rotations of the key - over a hundred-rune prefix and over the "
                "whole page. Report the true key's z and rank against the random null in each cell "
                "(analysis/lane_394_drift_screen.py).",
         result="The drift does not cost the key at prefix scale. 03.jpg: rigid z 16.8, two-shift 14.7, phase-free 21.2, "
                "true key rank 1 of 2 001 in all three. 14.jpg: 16.5, 14.9, 22.8, again rank 1. Over the whole page the "
                "rigid screen collapses (z 8.4 and 9.0) while the phase-free one climbs to 36.2 and 45.5, so what the "
                "interrupters destroy is the tail of the page, not the opening the sweeps actually score. The phase-free "
                "screen is worth about a third more margin at prefix scale and four times more over a page.",
         verdict="pass", artifact="analysis/lane_394_drift_screen.py"),
]

CLAIMS = [
    dict(id="K-INST-33", section="5. Instruments and their limits", lane="394", epistemic="established",
         text="A screen that lets each window pick its own key phase beats the rigid one by about a third at a "
              "hundred-rune prefix and fourfold over a whole page, and it is the right instrument wherever a page carries "
              "interrupters.",
         detail="Both solved pages, true key against 2 000 random keys of the same length: prefix 100 gives z 16.8 (rigid, "
                "shift 0) against 21.2 (phase free over all eight rotations) on 03.jpg, and 16.5 against 22.8 on 14.jpg; "
                "the whole page gives 8.4 against 36.2 and 9.0 against 45.5. The true key is rank 1 of 2 001 in every "
                "cell, so the rigid screen is not broken - the opening before a page's first interrupter carries the "
                "signal - but the margin it wastes is most of the page. Where the phase-free screen costs something is the "
                "null: it is looser too, its mean rising with the number of phases offered, so the gain is in the ratio and "
                "not in the absolute score.",
         evidence=["analysis/lane_394_drift_screen.json"], exp="EXP-394-DRIFT"),
]


def main():
    for e in EXPS:
        if has(e["id"]):
            print("present", e["id"])
            continue
        subprocess.run(LED + ["experiment", "--id", e["id"], "--lane", e["lane"], "--question", e["question"],
                              "--method", e["method"], "--result", e["result"], "--verdict", e["verdict"],
                              "--artifact", e["artifact"]], check=True)
    for c in CLAIMS:
        if has(c["id"]):
            print("present", c["id"])
            continue
        cmd = LED + ["claim", "--id", c["id"], "--section", c["section"], "--lane", str(c["lane"]),
                     "--epistemic", c["epistemic"], "--text", c["text"], "--detail", c["detail"]]
        if c.get("exp"):
            cmd += ["--experiment", c["exp"]]
        for ev in c["evidence"]:
            cmd += ["--evidence", ev]
        subprocess.run(cmd, check=True)
    rows = [json.loads(ln) for ln in open(LEDGER, encoding="utf-8")]
    for r in rows:
        if r.get("id") == "K-INST-32":
            r["detail"] = DETAIL_32
    with open(LEDGER, "w", encoding="utf-8") as fh:
        for r in rows:
            fh.write(json.dumps(r, ensure_ascii=False) + "\n")
    subprocess.run(LED + ["build"], check=True)
    subprocess.run(["python3", "analysis/hypothesis_register.py"], check=True)
    return 0


if __name__ == "__main__":
    sys.exit(main())
