"""Pre-register the library sweep's hit criterion before the sweep finishes - written with one page read."""
import json
import subprocess
import sys

LED = ["python3", "analysis/map_ledger.py"]
LEDGER = "analysis/map-ledger.jsonl"


def main():
    have = {json.loads(l)["id"] for l in open(LEDGER, encoding="utf-8") if l.strip()}
    cid = "K-INST-164"
    if cid in have:
        print("present", cid)
        return 0
    cmd = LED + ["claim", "--id", cid, "--section", "3. Instruments and their limits", "--lane", "529",
                 "--epistemic", "established",
                 "--text",
                 "The library running-key sweep's hit criterion, fixed with one of 56 pages read: a candidate counts only "
                 "if (i) its stage-1 quadgram score exceeds its own page's median over all 95 texts and both signs by at "
                 "least 1.0 nat per window, (ii) its twelve-rune windows pass the 0.62-power recognizer at 3 % or more, "
                 "and (iii) the exact stream repair decoder confirms it in the plant band rather than the noise band.  "
                 "The plant sets the scale: a genuine running key lands at 1.38 nats above the median and rank 0 of "
                 "275 253 offsets.",
                 "--detail",
                 "Written down before the sweep completes because this map's recurring failure is a criterion chosen after "
                 "seeing the numbers - the corpus medians that looked like a null artefact, the near miss that was a "
                 "mapping artefact.  The three conditions are deliberately conjunctive and each has a measured reference: "
                 "1.0 nat is below the plant's own 1.38; 3 % is the gate's floor with real pages reading 4.4-12.4 % and "
                 "wrong keys 0 % (K-INST-160); and the exact decoder is the same instrument that recovers plants at "
                 "1.0000 (K-INST-147).  Page 45's top candidate, read first, sits 0.42 nats above its median with a 0 % "
                 "screen rate and a -13.67 decode: noise, by all three.",
                 "--evidence", "analysis/lane_529_texts_fast.py",
                 "--evidence", "analysis/lane_529_texts.json"]
    subprocess.run(cmd, check=True)
    print("recorded", cid)
    subprocess.run(LED + ["build"], check=True)
    subprocess.run(["python3", "analysis/hypothesis_register.py"], check=True)
    print(subprocess.run(LED + ["check"], capture_output=True, text=True).stdout.strip() or "(clean)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
