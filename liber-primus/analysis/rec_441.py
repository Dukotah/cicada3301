"""Record lane 487: the thirteen-rune length decided at the restart count it needs."""
import json
import subprocess
import sys

LED = ["python3", "analysis/map_ledger.py"]
LEDGER = "analysis/map-ledger.jsonl"


def ids():
    return {json.loads(l)["id"] for l in open(LEDGER, encoding="utf-8") if l.strip()}


EXPS = [
    dict(id="EXP-483-THIRTEEN-POWERED", lane="487",
         question="Lane 486's thirteen-rune row was underpowered - its plant fails at two hundred fifty-six restarts "
                  "- and lane 486b showed a thousand twenty-four restarts recover the plant.  At that setting, does "
                  "any block carry a thirteen-rune key in the deletion regime?",
         method="All fifty-two blocks of a hundred twenty runes and up, the eight-window phase path at a thousand "
                "twenty-four restarts and seven sweeps, key length thirteen; the six highest blocks against three "
                "shuffles of themselves each; and the plant at the same setting at zero, three and a half and five per "
                "cent of runes dropped, each against a shuffle of its own ciphertext.",
         result="Thirteen is decided and it is empty.  The blocks run -21.751 to -18.775 with a median of -21.395, and "
                "the six highest sit at excesses of +0.390, +0.386, +0.051, -0.232, -0.306 and -0.450 against their own "
                "shuffles.  A planted thirteen-rune key under the identical setting holds +5.831 clean, +3.511 at three "
                "and a half per cent and +1.953 at five, recovering hit 1.00 at all three.  The corpus top is below a "
                "plant even at the deepest drop rate the instrument survives.",
         verdict="negative", artifact="analysis/lane_487_thirteen.json"),
]

CLAIMS = [
    dict(id="K-INST-101", section="3. Instruments and their limits", lane="487", epistemic="established",
         text="No unsolved block carries a thirteen-rune repeating key in the deletion regime: at a thousand "
              "twenty-four restarts, where the plant is recovered whole, the fifty-two blocks give -21.751 to -18.775 "
              "(median -21.395) and the six highest hold excesses of +0.390 to -0.450 over three shuffles of "
              "themselves, where a planted thirteen-rune key holds +3.511 at the mechanism's three and a half per cent "
              "and +1.953 at five.",
         detail="This settles the row lane 486 could not read and K-EX-46 had to leave bounded.  With K-INST-90 "
                "(seven, eight and ten) and K-INST-100 (eleven) the repeating-key family is now excluded at every "
                "length the instrument decides in the deletion regime, and only sixteen - out of reach at any restart "
                "count this screen has (K-INST-99) - is left, which is a limit of the instrument and not of the book.",
         evidence=["analysis/lane_487_thirteen.json", "analysis/lane_487_thirteen.py",
                   "analysis/lane_487b_plant.json"],
         exp="EXP-483-THIRTEEN-POWERED"),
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
    subprocess.run(LED + ["promote", "--id", "K-EX-46", "--to", "bounded",
                          "--reason", "Thirteen is now decided and excluded by K-INST-101 at a thousand restarts; "
                                      "only the sixteen-rune row remains open, and it is open because the screen "
                                      "cannot be powered there (K-INST-99), not because the book has said anything.",
                          "--evidence", "analysis/lane_487_thirteen.json"], check=True)
    subprocess.run(LED + ["build"], check=True)
    subprocess.run(["python3", "analysis/hypothesis_register.py"], check=True)
    print(subprocess.run(LED + ["check"], capture_output=True, text=True).stdout.strip() or "(clean)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
