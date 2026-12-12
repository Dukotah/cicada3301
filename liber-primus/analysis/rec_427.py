"""Record lane 468: the order-free segment statistic, and why it cannot do the job K-EX-45 asked of it."""
import json
import subprocess
import sys

LED = ["python3", "analysis/map_ledger.py"]
LEDGER = "analysis/map-ledger.jsonl"


def ids():
    return {json.loads(l)["id"] for l in open(LEDGER, encoding="utf-8") if l.strip()}


EXPS = [
    dict(id="EXP-463-SEGMENT-IOC", lane="468",
         question="K-EX-45 ends with a request: a shortlist that ranks column orders without needing a good key, so "
                  "that widths six and seven with long periods become testable.  Lane 463's invariance says the "
                  "per-class index of coincidence is the same for every order - but that statistic is a function of "
                  "the *natural* segments of the ciphertext, so perhaps it can detect a two-layer construction without "
                  "any order at all.",
         method="For every block and every width from two to twelve the ciphertext was cut into contiguous segments and "
                "the index of coincidence of each segment averaged, using the unbiased estimator N(n sum p^2 - 1)/(n - "
                "1), whose plug-in form is inflated by (N-1)/n and reaches 2.5 at twenty-rune segments.  Power: "
                "Vigenere texts at period equal to the width, transposed at width four and at width seven - the only "
                "case in which a segment *is* a key class.",
         result="The idea is right and the instrument is not sharp enough.  A transposed period-four text reads 1.282 "
                "at width four and a period-seven one 1.244 at width seven, against 1.06 in the curve elsewhere; but "
                "real ciphertext, maximised over the eleven widths, already reaches 1.243 (page 59 at width nine) with "
                "a median of 1.012, and shuffles of the same blocks span 0.98 to 1.17.  So the plant and the corpus "
                "overlap and nothing can be concluded per block.  A second and more basic point came out of the "
                "attempt: when the key period does not divide the width, a segment is a *mixture* of key classes and "
                "its histogram is flat, so the statistic is blind in exactly the regime where a key-free test would be "
                "worth having.",
         verdict="negative", artifact="analysis/lane_468_segment_ioc.json"),
]

CLAIMS = [
    dict(id="K-INST-82", section="3. Instruments and their limits", lane="468", epistemic="established",
         text="No key-free test for a transposition outside an additive layer exists at this block size.  The "
              "natural-segment frequency statistic is blind whenever the key period does not divide the transposition "
              "width, because each segment is then a mixture of key classes; and when the period does divide the "
              "width, a planted transposed text reaches only 1.24 to 1.28 against real ciphertext's 1.24, so the "
              "plant and the corpus overlap and no per-block conclusion is available.",
         detail="This is the third idea K-EX-45 asked for, and its failure is what makes that claim's boundary a "
                "boundary rather than a gap in effort: the order-free route is closed by the mixture structure, not by "
                "compute.  The correct estimator mattered here - the plug-in index of coincidence is inflated by "
                "(N-1)/n and reports 2.5 on twenty-rune segments, which is what made the first version of this lane "
                "look like a discovery.  What survives: the segment statistic is a valid but weak screen, and at "
                "240-rune blocks it cannot carry a decision.",
         evidence=["analysis/lane_468_segment_ioc.json"], exp="EXP-463-SEGMENT-IOC"),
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
