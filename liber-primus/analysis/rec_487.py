"""Record the external replications and the power hole in the key-independent exclusion of periodic keys."""
import json
import subprocess
import sys

LED = ["python3", "analysis/map_ledger.py"]
LEDGER = "analysis/map-ledger.jsonl"


def ids():
    return {json.loads(l)["id"] for l in open(LEDGER, encoding="utf-8") if l.strip()}


EXPERIMENTS = [
    dict(id="EXP-529-KAPPA-POWER", lane="524",
         question="Does the lag-kappa signature of a periodic key survive the repair mechanism - and at which periods "
                  "does that key-independent test still have power?",
         method="Encode the book's own cleartext under a periodic key with lane 513's repair encoder, then measure the "
                "external toolkit's statistic exactly as it defines it (coincidence at distance, z against 1/29), at "
                "periods 7, 13 and 20, repair probabilities 0.8 and 1.0, and lengths 729 and 3000. Null: the best-lag z "
                "over 200 random streams of 729 runes, which is their own null.",
         result="null mean 3.03 sd 0.45. Period 13: z at the period 3.75 (reps 0.8, n=729), 3.94 (0.8, 3000), 4.36 "
                "(1.0, 729), 4.44 (1.0, 3000), best-lag 5.45-6.70 - visible. Period 7: 3.69, 4.23, 2.88, 3.56 - visible "
                "only at n=3000 and then marginally. Period 20: 0.94, 1.99, 0.73, 1.49 with best-lag 3.59-6.34 - not "
                "visible at the period in any cell. Four of twelve cells clear the null band.",
         verdict="pass", artifact="analysis/lane_524_repair_kappa.json"),
]

CLAIMS = [
    dict(id="K-INST-156", section="3. Instruments and their limits", lane="524", epistemic="established",
         text="The key-independent exclusion of a periodic key under the repair rule has power only up to about period "
              "15 and none beyond it: measuring the external toolkit's lag-kappa statistic on a repair encipherment of "
              "the book's own cleartext gives z 3.75-4.44 at period 13 (null 3.03 +- 0.45 over 200 random streams), "
              "2.88-4.23 at period 7, and 0.73-1.99 at period 20 - invisible at the period in every cell, at 729 and "
              "3000 runes, at repair probabilities 0.8 and 1.0.  So partial-period statistics close short periods under "
              "the repair rule and say nothing about long ones.",
         detail="This matters because the map has been reading two closures as if they covered the whole range: "
                "upstream's K-COR-69 excludes every rigid period to 300, and the external toolkit excludes periods to "
                "300 by coincidence-at-lag, both on statistics that a repair destroys - the toolkit says so itself for "
                "periodic IoC.  Against a repairing stream, coincidence at lag is diluted by the alignment shift and by "
                "English coincidence decaying with lag, so by period 20 the leak is below the null band.  What is left "
                "is exact search: periods 12, 14 and 15 are closed that way here (K-INST-128) and the cheap search's "
                "reach measured at 17 (K-INST-125), so 16 to 300 has no instrument with power - and 16-20 is reachable "
                "in principle, which is where the next corpus run should go.",
         evidence=["analysis/lane_524_repair_kappa.py", "analysis/lane_524_repair_kappa.json"],
         exp="EXP-529-KAPPA-POWER"),
    dict(id="K-EXT-16", section="1. Corpus and transcription", lane="524", epistemic="established",
         text="Three results of an independent toolkit (Leo-Y-Zhang/LiberPrimusAnalysis, one session, September 2026) "
              "replicate what this map measured: the doublet statistic on a separate transcription source is 86 of "
              "12 955 pairs = 0.66 %, z -17.4, against our 88 of 12 985 = 0.678 %, z -17.3; key-skip-on-collision is, "
              "in their words, the only ciphertext-independent-key construction matching the fingerprint, which is our "
              "K-INST-132 reached independently; and their crops of the surviving doublet sites from the page images "
              "show both runes normal and identical, so the transcription did not merge them.",
         detail="Their overall conclusion is narrower than their headline - they say only a chain cipher reproduces the "
                "fingerprint while their own fingerprint run says key-skip-on-collision reproduces it too - but the "
                "measurements are careful and independently sourced, which is what makes them worth recording: the "
                "doublet statistic is the single number this whole campaign's mechanism rests on, and it now has a "
                "second transcription behind it.  The crop result also bears on K-OPEN-14: the doublets that survive "
                "are genuine in the images, so the transcription's retention of 0.1965 is a measurement of the cipher "
                "and not an artefact of glyph merging.",
         evidence=["docs/UPSTREAM-SYNC-2026-12-13.md"]),
]


def main():
    have = ids()
    for e in EXPERIMENTS:
        if e["id"] in have:
            print("present", e["id"])
            continue
        cmd = LED + ["experiment", "--id", e["id"], "--question", e["question"], "--method", e["method"],
                     "--result", e["result"], "--verdict", e["verdict"], "--artifact", e["artifact"],
                     "--lane", str(e["lane"])]
        subprocess.run(cmd, check=True)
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
