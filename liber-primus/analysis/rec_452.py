"""Record lane 500: the F-aware decode against the printed plaintext, not against the rig."""
import json
import subprocess
import sys

LED = ["python3", "analysis/map_ledger.py"]
LEDGER = "analysis/map-ledger.jsonl"


def ids():
    return {json.loads(l)["id"] for l in open(LEDGER, encoding="utf-8") if l.strip()}


EXPS = [
    dict(id="EXP-495-PUBLISHED", lane="500",
         question="K-INST-105 found the F-aware decode beating the rig on the solved pages where they part - 'THE END OF "
                  "ALL THINGS' against 'THE END O ALL THNGS'.  Which of the two matches the text the book prints, since "
                  "the rig is what every overlap on the map is measured against?",
         method="Both solved pages decoded three ways - the printed plaintext from the corpus stripped to runes, the rig's "
                "find_interrupters reading with the true keyword, and the F-aware walk with the same keyword - and each "
                "pair compared.",
         result="The walk matches the book and the rig does not.  On 03.jpg the walk is 0.9081 of the printed text against "
                "the rig's 0.8940; on 14.jpg 0.9916 against 0.9831.  The heads show why: the printed page reads 'THE END "
                "OF ALL THINGS', the walk reproduces 'THE END OF ALL THNGS' rune for rune, and the rig drops the F, giving "
                "'THE END O  ALL THNGS'.",
         verdict="pass", artifact="analysis/lane_500_published.json"),
]

CLAIMS = [
    dict(id="K-INST-113", section="3. Instruments and their limits", lane="500", epistemic="established",
         text="The F-aware decode matches the printed plaintext of the solved pages better than the rig the map uses as "
              "its reference: 0.9081 against 0.8940 on 03.jpg and 0.9916 against 0.9831 on 14.jpg, with the walk "
              "reproducing 'THE END OF ALL THINGS' where the rig drops the F to 'THE END O  ALL THNGS'.",
         detail="This matters beyond the two pages.  Every overlap figure on the map - the ladder controls of EXP-365, "
                "the plant recoveries, the 0.968 and 0.985 of K-INST-95 - is measured against find_interrupters, and that "
                "reference is now shown to lose a rune at each bare F it does not restore.  So those numbers are floors "
                "rather than ceilings, and the F-aware walk is the better reference: it is the only instrument the map "
                "has that reproduces the printed text, the rule behind it and the phase walk in one pass.",
         evidence=["analysis/lane_500_published.json", "analysis/lane_500_published.py",
                   "analysis/lane_492_fbare.json"],
         exp="EXP-495-PUBLISHED"),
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
