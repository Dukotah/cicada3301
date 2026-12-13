"""Record the search's reach at twelve, and the rotation caveat that makes its text recovery 0.84 while its key is exact."""
import json
import subprocess
import sys

LED = ["python3", "analysis/map_ledger.py"]
LEDGER = "analysis/map-ledger.jsonl"


def ids():
    return {json.loads(l)["id"] for l in open(LEDGER, encoding="utf-8") if l.strip()}


CLAIMS = [
    dict(id="K-INST-143", section="3. Instruments and their limits", lane="515", epistemic="established",
         text="The repair-aware search reaches key length twelve: with the key withheld, a twelve-rune repair plant comes back "
              "exactly (hit 1.00, score -2803.5) at eight restarts and 447 s, after six (95 s) and eight (178 s).  Its text "
              "recovery at twelve is 0.842 rather than 1.0000 - the key is found up to a cyclic rotation, and the reported "
              "recovery is the unrotated decode, so the text number at that length is a floor, not the decoder's accuracy.",
         detail="Three lengths now measured at the same eight restarts: six, eight and twelve, with the price rising 95 s, 178 s, "
                "447 s - roughly linear in the key length at this block size, which is what the Viterbi's L-cubed state would "
                "not predict and is worth knowing before sizing a corpus run.  The rotation caveat matters for any sweep built "
                "on this: a block recovered with hit 1.00 must have its rotation fixed against the phase before its text is "
                "scored or believed, or a correct key will read as an 84 per cent decode and be thrown away.",
         evidence=["analysis/lane_515_repair_search.json", "analysis/lane_515_repair_search.py"],
         exp="EXP-515-REPAIR-SEARCH"),
]


def main():
    have = ids()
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
