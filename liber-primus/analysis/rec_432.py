"""Record lane 474: the candidates lane 473 raised, judged against twenty-four shuffles each."""
import json
import subprocess
import sys

LED = ["python3", "analysis/map_ledger.py"]
LEDGER = "analysis/map-ledger.jsonl"


def ids():
    return {json.loads(l)["id"] for l in open(LEDGER, encoding="utf-8") if l.strip()}


EXPS = [
    dict(id="EXP-469-CANDIDATE-NULLS", lane="474",
         question="Lane 473 raised its five highest blocks on each screen against a single shuffle each, and this "
                  "map has already been caught once by a maximum taken over too few nulls (K-INST-75).  Against a "
                  "real null distribution, does any of those ten stand out?",
         method="The ten candidates - pages 71, 69, 65, 20, 28 on the eight-window path and pages 30, 38, 46, 20, "
                "33 on the eight-window mean - re-climbed (512 restarts, six sweeps, key length six) against "
                "twenty-four shuffles of their own rune multiset; the statistics are z against that distribution "
                "and the excess over the best of the twenty-four.",
         result="None.  On the path screen the z values are +0.10 (page 71), +0.49 (69), +0.31 (65), +0.78 (20) "
                "and +1.20 (28), and every one of them is *below* the best of its twenty-four shuffles, by 0.11 to "
                "0.75 units.  On the eight-window mean the z values run +0.37 to +3.00 with only page 33 above its "
                "nulls, by 0.061 units, on a null whose standard deviation is 0.104.  The short pages are the "
                "clearest: page 30's own shuffle reaches -14.075 against the page's -16.079.",
         verdict="negative", artifact="analysis/lane_474_candidate_nulls.json"),
]

CLAIMS = [
    dict(id="K-INST-89", section="3. Instruments and their limits", lane="474", epistemic="established",
         text="Against twenty-four shuffles of its own rune multiset, none of the ten blocks lane 473 raised "
              "stands out: on the eight-window path pages 71, 69, 65, 20 and 28 give z +0.10 to +1.20 and all sit "
              "below the best of their own nulls, and on the eight-window mean pages 30, 38, 46, 20 and 33 give "
              "z +0.37 to +3.00 with only page 33 above its null distribution, by 0.061 units on a null whose "
              "standard deviation is 0.104.  The page 33 case is the reason the bar is the best null and not z: "
              "a tight null turns a 0.06-unit excess into three standard deviations.",
         detail="This is the map's second correction of the same mistake, after K-INST-75's page 65 artefact: a "
                "maximum is only as good as the nulls it is read against, and one shuffle per block (lane 473) is "
                "one draw.  With twenty-four the short blocks fall furthest - page 30's own shuffle beats the page "
                "by 1.6 units - which is K-INST-76's point that a short page's maximum is set by its length, not "
                "by a key.",
         evidence=["analysis/lane_474_candidate_nulls.json", "analysis/lane_474_candidate_nulls.py"],
         exp="EXP-469-CANDIDATE-NULLS"),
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
    subprocess.run(LED + ["attach", "--id", "K-INST-87", "--evidence",
                          "analysis/lane_474_candidate_nulls.json"], check=True)
    subprocess.run(LED + ["build"], check=True)
    subprocess.run(["python3", "analysis/hypothesis_register.py"], check=True)
    print(subprocess.run(LED + ["check"], capture_output=True, text=True).stdout.strip() or "(clean)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
