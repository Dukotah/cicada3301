"""Record the enumeration ladder's last rung: seven is four days, eight is out of reach."""
import subprocess
import sys

LED = ["python3", "analysis/map_ledger.py"]


def has(tok):
    return tok in subprocess.run(LED + ["search", tok], capture_output=True, text=True).stdout


EXPS = [
    dict(id="EXP-348-SEVENCOST", lane="348",
         question="What does a seven-rune enumeration cost at the screen widths that would make it affordable, and is "
                  "there a rung after it?",
         method="The screen of lane 340 was timed at prefix 60 (two windows) and prefix 100 (four windows) on a real "
                "page, and the rate extrapolated to 29^7 keys per page and to the corpus under seven shards "
                "(analysis/probe_348_seven_cost.py).",
         result="Seven runes is days, not hours: 385 751 keys a second at prefix 60 means 12.4 hours for one page's "
                "17 249 352 509 keys and 106 hours - about four and a half days - for sixty pages under seven shards; at "
                "prefix 100 it is 20.9 hours a page and 179 hours. The rung above that does not exist: eight runes is "
                "twenty-nine times seven, i.e. 127 days at the coarse prefix, and no shorter prefix would leave a screen "
                "with any power left.",
         verdict="inconclusive", artifact="analysis/probe_348_seven_cost.py"),
]

CLAIMS = [
    dict(id="K-OPEN-22", section="what is still alive", lane="348", epistemic="open",
         text="Seven-rune keys are reachable and eight are not: 17 249 352 509 keys cost 12.4 hours a page at a "
              "sixty-rune prefix, so the corpus is about four and a half days on seven shards, while eight runes is 127 "
              "days and no shorter screen would keep its power. The enumeration ladder therefore ends at seven, and "
              "seven itself is not being run in this session.",
         detail="EXP-348-SEVENCOST, measured at two prefixes (385 751 and 229 260 keys/s). The reason it is not being "
                "run is not only cost: the book's own solved keys are eight and thirteen runes (K-COR-46, and DIVINITY "
                "at period 8), K-COR-69 closed every rigid period to 300, and it is the repair that makes short "
                "enumeration worth doing at all - the repair has no reason to hide seven runes specifically rather than "
                "six or eight. So after the six-rune sweep the honest next step is not seven but structure: a crib, an "
                "external pad, or the images (K-OPEN-01, K-OPEN-03, K-OPEN-07, K-OPEN-09).",
         evidence=["analysis/probe_348_seven_cost.py"],
         exp="EXP-348-SEVENCOST"),
]


def main():
    for e in EXPS:
        if has(e["id"]):
            print("present", e["id"])
            continue
        subprocess.run(LED + ["experiment", "--id", e["id"], "--lane", e["lane"], "--question", e["question"],
                              "--method", e["method"], "--result", e["result"], "--verdict", e["verdict"],
                              "--artifact", e["artifact"]], check=True)
    for c in CLAIMS:
        if has(c["id"]):
            print("present", c["id"])
            continue
        cmd = LED + ["claim", "--id", c["id"], "--section", c["section"], "--lane", str(c["lane"]),
                     "--epistemic", c["epistemic"], "--text", c["text"], "--detail", c["detail"]]
        if c.get("exp"):
            cmd += ["--experiment", c["exp"]]
        for ev in c["evidence"]:
            cmd += ["--evidence", ev]
        subprocess.run(cmd, check=True)
    subprocess.run(LED + ["build"], check=True)
    subprocess.run(["python3", "analysis/hypothesis_register.py"], check=True)
    return 0


if __name__ == "__main__":
    sys.exit(main())
