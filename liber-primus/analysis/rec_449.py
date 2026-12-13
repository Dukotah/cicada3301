"""Record lanes 496 and 496c: key lengths seven and eight read with the complete mechanism."""
import json
import subprocess
import sys

LED = ["python3", "analysis/map_ledger.py"]
LEDGER = "analysis/map-ledger.jsonl"


def ids():
    return {json.loads(l)["id"] for l in open(LEDGER, encoding="utf-8") if l.strip()}


EXPS = [
    dict(id="EXP-492-FBARE-LENGTHS", lane="496",
         question="Six-rune keys have now been searched with the complete mechanism and found absent (K-INST-107), but "
                  "the longer lengths were read only with screens.  Does the F-aware objective, which separates a key "
                  "better than any screen, see a seven or an eight-rune key where the screens did not?",
         method="All fifty-six blocks at key lengths seven and eight, coordinate ascent on the F-aware likelihood with "
                "eight restarts and three sweeps, the path screen shortlisting five candidates a position; plants at the "
                "mechanism's own setting validated at the same restart count, and the three highest blocks at each "
                "length re-read against one shuffle of themselves.",
         result="Nothing, and the instrument is powered.  At length seven the per-window likelihoods run -13.413 to "
                "-12.741 with a median of -13.331; at eight, -13.394 to -12.723 with a median of -13.293.  The plants "
                "come back whole at both lengths (hit 1.00, likelihood -2678.26 and -2698.15 against shuffles at "
                "-3052.54 and -3030.42, excesses +374.28 and +332.27).  The highest blocks are the short pages 71, 65, "
                "72 and 67, and against a shuffle of themselves their excesses are +0.112, +0.008, -0.034 at seven and "
                "-0.024, +0.066, +0.039 at eight.",
         verdict="negative", artifact="analysis/lane_496_fbare_lengths.json"),
]

CLAIMS = [
    dict(id="K-INST-110", section="3. Instruments and their limits", lane="496", epistemic="established",
         text="No unsolved block carries a seven or an eight-rune repeating key read with the complete mechanism: per "
              "window the likelihoods run -13.413 to -12.741 at seven (median -13.331) and -13.394 to -12.723 at eight "
              "(median -13.293), the highest blocks at each length are the short pages 71, 65, 72 and 67 with excesses "
              "of +0.112 to -0.034 over a shuffle of themselves, and a planted key at the mechanism's setting comes back "
              "whole at both lengths (hit 1.00, excesses +374.28 and +332.27).",
         detail="This is K-INST-90's negative re-run on the objective that replaced the screen, and it agrees.  It "
                "matters because the screen and the model fail differently: the screen aggregates windows, the model "
                "carries both channels, and the model's margin per window is a fifth of a unit larger (K-INST-106).  "
                "Two instruments of different construction now say the same thing at seven and eight, as they already did "
                "at six.",
         evidence=["analysis/lane_496_fbare_lengths.json", "analysis/lane_496c_nulls.json",
                   "analysis/lane_496b_plants.json"],
         exp="EXP-492-FBARE-LENGTHS"),
]


def main():
    have = ids()
    for e in EXPS:
        if e["id"] in have:
            print("present", e["id"])
            continue
        subprocess.run(LED + ["experiment", "--id", e["id"], "--lane", e["lane"], "--question", e["question"],
                              "--method", e["method"], "--result", e["result"], "--verdict", e["verdict"],
                              "--artifact", e["artifact"]], check=True)
        print("recorded", e["id"])
    for c in CLAIMS:
        if c["id"] in have:
            print("present", c["id"])
            continue
        cmd = LED + ["claim", "--id", c["id"], "--section", c["section"], "--lane", str(c["lane"]),
                     "--epistemic", c["epistemic"], "--text", c["text"], "--detail", c["detail"]]
        if c.get("exp"):
            cmd += ["--experiment", c["exp"]]
        for ev in c["evidence"]:
            cmd += ["--evidence", ev]
        subprocess.run(cmd, check=True)
        print("recorded", c["id"])
    subprocess.run(LED + ["build"], check=True)
    subprocess.run(["python3", "analysis/hypothesis_register.py"], check=True)
    print(subprocess.run(LED + ["check"], capture_output=True, text=True).stdout.strip() or "(clean)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
