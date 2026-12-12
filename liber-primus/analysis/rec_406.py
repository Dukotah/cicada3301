"""Record lane 449: the alphabet-collapse test, and the negative it gives corpus-wide."""
import json
import subprocess
import sys

LED = ["python3", "analysis/map_ledger.py"]
LEDGER = "analysis/map-ledger.jsonl"


def ids():
    return {json.loads(l)["id"] for l in open(LEDGER, encoding="utf-8") if l.strip()}


EXPS = [
    dict(id="EXP-444-ALPHABET-COLLAPSE", lane="449",
         question="Is any unsolved block the ciphertext of a low-entropy plaintext - a list of digits or codes - "
                  "under an additive keystream whose period is short enough to see?  Every screen in this map assumes "
                  "the plaintext is prose in runes, so a ten-symbol plaintext would have been scored as noise by all "
                  "of them.",
         method="Under an additive keystream of period L the runes of one residue class are p_r + key_r, so a class "
                "that uses ten plaintext symbols produces a ciphertext class that also uses ten - whatever the key is. "
                "For every unsolved block and every L from 2 to 14 the distinct runes were summed over classes of at "
                "least 12 runes and compared with the same sum after shuffling the block 60 times, which is the null "
                "of a text with the same rune frequencies and no periodicity.  Power was measured, not assumed: a "
                "synthetic 260-rune page with a ten-symbol plaintext under a six-rune key goes through the same code.",
         result="Power is generous.  On the synthetic page the collapse is unmistakable at the true period (L=6, 59 "
                "distinct against a null of 121, z = -20.76) and at its multiple L=12 (z = -15.04), with partial "
                "collapse at the divisors L=2 and L=3 (-8.99, -13.32).  The real corpus shows nothing of that shape: "
                "the best block reaches z = -3.89 (page 68 at L=7) and the median block -1.67, and no block falls to "
                "the control's level.  The sharper statistic - average z over the multiples of a candidate period, "
                "which is the signature the control actually leaves - puts the control at -17.9 (p=6) and the best "
                "block at -3.33 (page 68, p=7, two multiples).  56 blocks, 13 lengths each.",
         verdict="pass", artifact="analysis/lane_449_collapse.json"),
]

CLAIMS = [
    dict(id="K-INST-66", section="3. Instruments and their limits", lane="449", epistemic="established",
         text="No unsolved block is the ciphertext of a ten-symbol plaintext under an additive keystream of period 2 "
              "to 14, taking the runes in the book's order.  The alphabet-collapse signature - a residue class that "
              "uses ten runes where a rune text would use fourteen or more - is absent from all 56 blocks: best z "
              "-3.89, and -3.33 on the period-consistency statistic, against -20.76 and -17.9 for a synthetic "
              "control that carries it.",
         detail="This closes the objective side of K-OPEN-21 for the periodic additive class: a reading that "
                "collapses to ten or twelve runes, the signature of a number list, cannot be hiding behind a short "
                "repeating key in these blocks, so there is no low-entropy decode for a register-aware objective to "
                "re-rank here.  What it does not touch: a running key, which leaves no period to collapse; any repair "
                "that skips or drops runes, which destroys the alignment the test needs; and plaintexts of more than "
                "ten symbols, which need more runes per class than a 240-rune block provides.  The test costs no key "
                "search at all, which is why it was worth running before another sweep.",
         evidence=["analysis/lane_449_collapse.json"], exp="EXP-444-ALPHABET-COLLAPSE"),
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
