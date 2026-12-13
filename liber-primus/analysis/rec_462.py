"""Record the reach ladder's next rung: seventeen decided, eighteen not at the same small budget."""
import json
import subprocess
import sys

LED = ["python3", "analysis/map_ledger.py"]
LEDGER = "analysis/map-ledger.jsonl"


def ids():
    return {json.loads(l)["id"] for l in open(LEDGER, encoding="utf-8") if l.strip()}


EXPS = [
    dict(id="EXP-504-REACH-17", lane="503",
         question="The cheap search decided twelve and fourteen at two hundred fifty-six restarts and fifteen at a "
                  "thousand (K-INST-119).  Where does its reach actually stop - is seventeen still decidable at the same "
                  "thousand, and how does the price rise with the cube of the key length?",
         method="The same plant as the ladder's, at lengths seventeen and eighteen: mechanism setting, three and a half "
                "per cent of runes dropped, interrupts at 1.8 per cent.  Sixty-four restarts on both, then a thousand on "
                "seventeen.  Hit measured as the best cyclic rotation agreement with the planted key.",
         result="Seventeen comes back whole at a thousand restarts (-2666.44, hit 1.00) in 432 s, having given 0.118 at "
                "sixty-four; eighteen gives 0.056 at sixty-four and was not carried to a thousand.  The price ladder is "
                "now twelve and fourteen at roughly a minute a block, fifteen at four and a half, seventeen at seven.",
         verdict="pass", artifact="analysis/lane_503_em_climb.json"),
]

CLAIMS = [
    dict(id="K-INST-125", section="3. Instruments and their limits", lane="503", epistemic="established",
         text="The cheap search's reach runs past sixteen: a seventeen-rune plant comes back whole at a thousand restarts "
              "(hit 1.00, likelihood -2666.44, 432 s a block) where sixty-four restarts give 0.118, while an eighteen-rune "
              "plant gives only 0.056 at sixty-four and is undecided at any budget tried.  The ladder's price is now twelve "
              "and fourteen at about a minute a block, fifteen at four and a half minutes, seventeen at seven.",
         detail="Why this matters for how the family's negatives are worded: sixteen was previously the last length the "
                "instrument could read (K-INST-102, K-INST-116), so 'the repeating-key family is closed' meant 'closed to "
                "sixteen at the mechanism's rate'.  Seventeen is now inside the instrument, at six or seven hours for the "
                "corpus - affordable once, not for a ladder - and eighteen remains outside it, which is the honest edge.",
         evidence=["analysis/lane_503_em_climb.json", "analysis/lane_503_em_climb.py"],
         exp="EXP-504-REACH-17"),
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
