"""Record that the F rate is not a counter for interrupters, so the body's density stays unknown."""
import subprocess
import sys

LED = ["python3", "analysis/map_ledger.py"]


def has(tok):
    return tok in subprocess.run(LED + ["search", tok], capture_output=True, text=True).stdout


EXPS = [
    dict(id="EXP-395-FRATE", lane="395",
         question="Do the unsolved blocks carry interrupters at all, and can the F rate count them?",
         method="An interrupter is written as a bare F, so on the account of K-COR-76 a page whose plaintext is F with "
                "probability q - q = 0.021, measured on the cleartext blocks - should show an F rate of q + (1 - q)/29 = "
                "0.0548 instead of the uniform 0.0345. Count F runes per master block, split the blocks into the corpus's "
                "cleartext and the unsolved rest, test each group against uniform, and calibrate on the two pages whose "
                "interrupter counts are known from reading (analysis/lane_395_frate.py).",
         result="The counter does not work, so the density stays unknown. Unsolved: 493 of 13 875, rate 0.0355 against "
                "uniform 0.0345, z +0.68 - no excess. Cleartext: 44 of 2 058, rate 0.0214, z -3.26, which is what "
                "plaintext rather than ciphertext looks like. But the calibration pages fail the prediction in both "
                "directions: 03.jpg is 16 of 394 = 0.0406 (predicted 21.6 F runes, so -1.3 sd) and 14.jpg is 5 of 319 = "
                "0.0157 (predicted 17.5, -3.2 sd). Since the two pages that certainly carry interrupters do not show the "
                "excess the rule predicts, the F count is not a usable counter and the unsolved blocks' flat rate cannot "
                "be read as 'no interrupters'. The practical question is bounded elsewhere: K-INST-33 shows a page with "
                "seven of them still gives its key up at rank 1 of 2 001 on a hundred-rune prefix.",
         verdict="inconclusive", artifact="analysis/lane_395_frate.py"),
]

CLAIMS = [
    dict(id="K-COR-84", section="3. Structural conclusions about the mechanism", lane="395", epistemic="bounded",
         text="The F rate cannot count interrupters: the unsolved body sits exactly at the uniform rate, and the two pages "
              "whose interrupter counts are known deviate from the rule's prediction in both directions.",
         detail="Unsolved blocks: 493 of 13 875 runes are F, rate 0.0355 against uniform 0.0345, z +0.68. Cleartext blocks: "
                "0.0214, z -3.26. Under K-COR-76 an interrupter is the plaintext F written bare, so a page should read "
                "q + (1 - q)/29 = 0.0548 with q = 0.021; 03.jpg reads 0.0406 (-1.3 sd against that) and 14.jpg 0.0157 "
                "(-3.2 sd), although their seven and two interrupters are established by reading. So either the rule "
                "applies unevenly across pages or the transcriptions treat those positions differently, and in any case "
                "the body's flat rate is not evidence that it carries none. What is established is the negative: this "
                "route to a body-wide interrupter density is closed.",
         evidence=["analysis/lane_395_frate.json"], exp="EXP-395-FRATE"),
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
