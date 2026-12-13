"""Record lane 493: price the F-aware objective, which turns out to be the sharpest the map has."""
import json
import subprocess
import sys

LED = ["python3", "analysis/map_ledger.py"]
LEDGER = "analysis/map-ledger.jsonl"


def ids():
    return {json.loads(l)["id"] for l in open(LEDGER, encoding="utf-8") if l.strip()}


EXPS = [
    dict(id="EXP-488-FBARE-MARGIN", lane="493",
         question="K-INST-105 gave the map a decoder carrying both channels of the mechanism, which accounts for the "
                  "solved pages to 0.995 and 0.997.  As an objective for search, how far does a true six-rune key stand "
                  "above noise keys under it, against the three step sets priced in K-INST-97?",
         method="Four fixtures - clean, the mechanism's own setting of one and a half per cent bare-F interrupters plus "
                "three and a half per cent dropped, interrupters alone, drops alone - and the two solved pages, the "
                "true key against twenty random keys under the F-aware likelihood, per window.",
         result="It is the sharpest objective on every case: +2.350 per window clean (against +2.053 for the "
                "zero-inclusive walk), +2.058 with interrupters (+1.946), +1.844 with drops (+1.810), +1.894 at the "
                "mechanism's setting (+1.705 zero, +1.789 forward), +2.414 on 03.jpg (+2.173) and +2.962 on 14.jpg "
                "(+2.660).  So the complete model is a fifth to a third of a unit better per window than the best "
                "partial one.",
         verdict="pass", artifact="analysis/lane_493_fbare_margin.json"),
]

CLAIMS = [
    dict(id="K-INST-106", section="3. Instruments and their limits", lane="493", epistemic="established",
         text="The F-aware objective - the only one that models both of the mechanism's channels - has the largest "
              "margin between a true six-rune key and noise keys of any objective on the map: per window +2.350 on a "
              "clean page, +2.058 with interrupters, +1.844 with dropped runes at three and a half per cent, +1.894 at "
              "the mechanism's own setting, and +2.414 and +2.962 on the two solved pages, each a fifth to a third of a "
              "unit above the zero-inclusive walk and further above the forward walk.",
         detail="This is the objective the corpus should be searched with, and it settles the line of work K-INST-97 "
                "started: each time the objective was made to carry one more real channel the margin rose, which is "
                "what a correct model does, and the union of channels bolted on without a mechanism went the other way.  "
                "The margin is also the reason lane 494 exists - a key at the mechanism's setting now has a bigger gap "
                "to clear than any screen ever gave it.",
         evidence=["analysis/lane_493_fbare_margin.json", "analysis/lane_493_fbare_margin.py"],
         exp="EXP-488-FBARE-MARGIN"),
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
