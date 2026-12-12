"""Record lane 458: page 65's edge was an artefact of the wrong null, and the wrong null is a general trap."""
import json
import subprocess
import sys

LED = ["python3", "analysis/map_ledger.py"]
LEDGER = "analysis/map-ledger.jsonl"


def ids():
    return {json.loads(l)["id"] for l in open(LEDGER, encoding="utf-8") if l.strip()}


EXPS = [
    dict(id="EXP-453-PAGE65-NULL", lane="458",
         question="K-OPEN-23: does page 65's 0.49-unit edge over its five shuffles mean anything, or is shuffling "
                  "simply the wrong null for a maximum taken over 48 778 filters on 66 runes?",
         method="A hundred real windows of exactly 66 runes were cut at random offsets from the other unsolved blocks "
                "and the full mixed-recurrence search was run on each, so length, alphabet and maximisation all match "
                "page 65 and nothing is shuffled.  Page 65's position in that distribution is then read off, and a "
                "split-half test asks whether the filter chosen on one half of the page still beats the null on the "
                "other half - with six control windows given the same treatment.",
         result="The edge is noise.  The hundred real windows give a maximum of -22.07, a mean of -23.00, a spread of "
                "0.25 and a median of -23.03; page 65 at -22.68 sits above 89 % of them, inside the distribution "
                "rather than outside it.  The shuffle null of lane 457 had a spread of 0.09 because a shuffle "
                "preserves the rune multiset and leaves almost every filter behaving the same way, which made a "
                "perfectly ordinary value look like five standard deviations.  Split-half confirms the same thing: "
                "page 65's chosen filter scores -25.69 on the other half, where six control windows score -24.95 to "
                "-25.80, so nothing about the page transfers.",
         verdict="negative", artifact="analysis/lane_458_page65_null.json"),
]

CLAIMS = [
    dict(id="K-INST-75", section="3. Instruments and their limits", lane="458", epistemic="established",
         text="Page 65's 0.49-unit edge under the mixed-recurrence search is noise: against a hundred real 66-rune "
              "windows from the rest of the corpus, which give a maximum of -22.07 and a spread of 0.25, the page at "
              "-22.68 sits at the 89th percentile inside the distribution, and the filter it chooses does not "
              "transfer to its other half any better than a control window's does.",
         detail="The fault was the null, not the page.  A shuffle of a block preserves its rune multiset, so at a "
                "length of 66 runes almost every one of the 48 778 filters behaves identically on the shuffle, the "
                "spread of the maximum collapses to 0.09, and an ordinary value looks like five standard deviations.  "
                "The general lesson, which applies to every maximal statistic in this map: a null for a maximum over "
                "many candidates has to be built from other real material of the same length, not from reshuffles of "
                "the same block.  The same trap is why the sweep's page maxima are calibrated against planted keys "
                "and other pages (K-EX-41) rather than against shuffles of the page being tested.",
         evidence=["analysis/lane_458_page65_null.json"], exp="EXP-453-PAGE65-NULL"),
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
    subprocess.run(LED + ["promote", "--id", "K-OPEN-23", "--to", "superseded",
                          "--reason", "Answered by K-INST-75: against a hundred real 66-rune windows the page sits "
                                      "at the 89th percentile of the maximum, and its chosen filter transfers no "
                                      "better than a control's.  The edge was an artefact of a shuffle-based null."],
                   check=True)
    subprocess.run(LED + ["build"], check=True)
    subprocess.run(["python3", "analysis/hypothesis_register.py"], check=True)
    print(subprocess.run(LED + ["check"], capture_output=True, text=True).stdout.strip() or "(clean)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
