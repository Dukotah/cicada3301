"""Record lane 476: the length candidates read against twenty-four nulls, and the bar that sets."""
import json
import subprocess
import sys

LED = ["python3", "analysis/map_ledger.py"]
LEDGER = "analysis/map-ledger.jsonl"


def ids():
    return {json.loads(l)["id"] for l in open(LEDGER, encoding="utf-8") if l.strip()}


EXPS = [
    dict(id="EXP-471-LENGTH-CANDIDATES", lane="476",
         question="Lane 475 raised three blocks at each of lengths seven, eight and ten, against one shuffle each.  "
                  "Against twenty-four shuffles, do any of those nine stand out?",
         method="Pages 67, 43 and 38 at length seven, 62, 71 and 33 at eight, 49, 57 and 28 at ten, re-climbed on "
                "the eight-window phase path (512 restarts, six sweeps) and against twenty-four shuffles of their "
                "own rune multiset; z against that distribution and the excess over the best of the twenty-four.",
         result="None clears the bar.  The excess over the best null runs +0.388 (page 67 at length seven), "
                "+0.107 (43), -0.055 (38), -0.177 (62), -0.058 (71), +0.070 (33), +0.217 (49), +0.144 (57) and "
                "-0.182 (28).  Every z is large - +1.32 to +4.48 - because the nulls are tight, with standard "
                "deviations of 0.086 to 0.242, so z says nothing here and the maximum does.",
         verdict="negative", artifact="analysis/lane_476_length_candidates.json"),
]

CLAIMS = [
    dict(id="K-INST-91", section="3. Instruments and their limits", lane="476", epistemic="established",
         text="On the eight-window phase path a real block reaches at most +0.39 over the best of twenty-four "
              "shuffles of its own runes - the nine highest blocks across key lengths seven, eight and ten give "
              "+0.39, +0.22, +0.14, +0.11, +0.07, -0.06, -0.18, -0.18 and -0.18 - while a planted key at ten per "
              "cent of runes dropped reaches +1.10 at length ten, +2.25 at eight and +3.32 at seven.  So the "
              "candidate bar for this screen is about half a unit, an order of magnitude below what a real key "
              "produces, and no block reaches it.",
         detail="This is the calibration future screens should be read against, and it settles a trap the "
                "twenty-four-null design walks into: the nulls are so tight (standard deviations 0.086 to 0.242) "
                "that any real page lands three or four standard deviations above its own mean, so a z of +4.5 on "
                "page 49 means nothing while its 0.22 excess means it is not a key.  K-INST-89's page 33 case is "
                "the same lesson at +3.00 and +0.061.  A real page's small positive excess over its own shuffle is "
                "expected, since shuffling destroys the ordering a plaintext leaves in the ciphertext; a key adds "
                "an order of magnitude more.",
         evidence=["analysis/lane_476_length_candidates.json", "analysis/lane_476_length_candidates.py"],
         exp="EXP-471-LENGTH-CANDIDATES"),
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
    subprocess.run(LED + ["attach", "--id", "K-INST-90", "--evidence",
                          "analysis/lane_476_length_candidates.json"], check=True)
    subprocess.run(LED + ["promote", "--id", "K-OPEN-20", "--to", "open",
                          "--reason", "The campaign has closed pages 16 to 48 - thirty-three blocks, each a full "
                                      "594 823 321-key sweep, maxima from -19.93 to -18.57 - and page 49 is in "
                                      "flight; thirty-three of the fifty-six blocks are done."], check=True)
    subprocess.run(LED + ["build"], check=True)
    subprocess.run(["python3", "analysis/hypothesis_register.py"], check=True)
    print(subprocess.run(LED + ["check"], capture_output=True, text=True).stdout.strip() or "(clean)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
