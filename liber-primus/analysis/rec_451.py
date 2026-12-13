"""Record lane 498: which of the untested lengths the F-aware search can decide."""
import json
import subprocess
import sys

LED = ["python3", "analysis/map_ledger.py"]
LEDGER = "analysis/map-ledger.jsonl"


def ids():
    return {json.loads(l)["id"] for l in open(LEDGER, encoding="utf-8") if l.strip()}


EXPS = [
    dict(id="EXP-494-POWER-GAPS", lane="498",
         question="The repeating-key family is excluded at six, seven, eight, ten, eleven and thirteen, and sixteen is "
                  "being read.  Nine, twelve, fourteen and fifteen have never been tested at all.  Before any of them is "
                  "run over the corpus, at which of those lengths does the F-aware search actually recover a planted key?",
         method="A fixture at the mechanism's own setting - bare-F interrupters at one and eight tenths per cent plus "
                "three and four tenths per cent dropped - with a key of nine, twelve, fourteen and fifteen runes, the "
                "same eight restarts and three sweeps the corpus runs use, the path screen shortlisting five candidates "
                "a position.",
         result="Nine only.  At nine the plant comes back whole (hit 1.00, likelihood -2662.65); at twelve the hit is "
                "0.33, at fourteen 0.14 and at fifteen 0.40, so those three are not decidable at this setting and would "
                "need a costlier search - the dynamic program's state count grows with the cube of the key length and "
                "the restarts multiply it.",
         verdict="pass", artifact="analysis/lane_498_power_gaps.json"),
]

CLAIMS = [
    dict(id="K-INST-112", section="3. Instruments and their limits", lane="498", epistemic="established",
         text="Of the four key lengths never tested - nine, twelve, fourteen and fifteen - the F-aware search at eight "
              "restarts and three sweeps decides only nine, where the plant comes back whole (hit 1.00, likelihood "
              "-2662.65); at twelve, fourteen and fifteen the hit is 0.33, 0.14 and 0.40, so those lengths are open "
              "questions about the instrument rather than about the book.",
         detail="The family's ninths were not left out on purpose: the surveys that closed six to thirteen took the "
                "lengths they took, and nine fell between eight and ten.  Naming the three undecidable lengths matters as "
                "much as deciding nine - a map that says a family is closed should say where its instruments stop, and "
                "the stopping point here is a cost, not a wall: twelve and fourteen were reached by the screen at other "
                "lengths and may be reachable here with more restarts.",
         evidence=["analysis/lane_498_power_gaps.json", "analysis/lane_498_power_gaps.py"],
         exp="EXP-494-POWER-GAPS"),
    dict(id="K-EX-47", section="2. Excluded families", lane="498", epistemic="bounded",
         text="Repeating keys of twelve, fourteen and fifteen runes are not excluded: the corpus has not been read at "
              "those lengths with an instrument shown to work there, because the F-aware search at eight restarts "
              "recovers only 0.33, 0.14 and 0.40 of a planted key at those lengths, and the path screen's reach ends at "
              "eleven without a thousand restarts and never reaches sixteen.",
         detail="What would lift it: the same climb with four to eight times the restarts, which the dynamic program "
                "allows at about three to eight minutes a block - affordable for one length in a background run but not "
                "for three at once.  Recording it bounded is the honest alternative to calling the family closed on the "
                "strength of the lengths that happened to be surveyed.",
         evidence=["analysis/lane_498_power_gaps.json", "analysis/lane_486b_power.json"],
         exp="EXP-494-POWER-GAPS"),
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
