"""Record the crib-drag: a new instrument, and the negative it returns on the book's stock openings."""
import subprocess
import sys

LED = ["python3", "analysis/map_ledger.py"]


def has(tok):
    return tok in subprocess.run(LED + ["search", tok], capture_output=True, text=True).stdout


EXPS = [
    dict(id="EXP-415-CRIBS", lane="415",
         question="Does any stretch of book-style English stand anywhere in the unsolved blocks, and does deriving the key "
                  "from it instead of searching find it?",
         method="With c = p - k a crib fixes the key stream at its positions, so no key space is needed and any period up to "
                "the crib's length is in reach - including the eight and thirteen runes the solved pages use. Thirty cribs "
                "(the book's stock openings, its documented first runes, and the thematic lines) are slid along each of the "
                "fifty-six unsolved blocks; the interrupter rule is honoured in the derivation, in that a crib rune F must sit "
                "on a bare F in the ciphertext and must not advance the key; the period is read off the derived stream's own "
                "repeats; the best twenty candidates a page are re-decoded with the resync beam, and what is scored is only "
                "the text that follows the crib, since the crib itself is English by construction "
                "(analysis/lane_415_cribdrag.py).",
         result="The instrument works and the cribs are not there. Control on 03.jpg: the crib WELCOMEWELCOMEPILGRIMTOTHEGREAT "
                "yields the stream DIUINITYDIUINITYDIUINITYDIUIN, periods 8, 16 and 24, and the key DIUINITY - recovered, not "
                "searched - which decodes the page to WELCOME, PILGRIM TO THE GREAT JOURNEY TOWARD.... On the fifty-six "
                "unsolved blocks every best candidate leaves a tail that a dictionary cannot read: tail coverage 0.000 to "
                "0.154, no phrase longer than a chance pair, and the periods found are the length of the crib itself, the "
                "signature of a coincidence rather than a key. So none of the book's stock openings - AN INSTRUCTION, A KOAN, "
                "SOME WISDOM, THE PRIMES ARE SACRED, COMMAND YOUR OWN SELF and the rest - opens any unsolved page at any "
                "offset.",
         verdict="negative", artifact="analysis/lane_415_cribdrag.py"),
]

CLAIMS = [
    dict(id="K-EX-35", section="4. What the cipher is not", lane="415", epistemic="established",
         text="No stretch of the book's stock English stands anywhere in the unsolved blocks: thirty cribs slid along all "
              "fifty-six of them leave tails no dictionary can read (coverage 0.000 to 0.154), while the same machinery "
              "recovers 03.jpg's key exactly as a control.",
         detail="The crib drag derives the key instead of searching it - c = p - k fixes the stream at the crib's positions, "
                "and its period is read off that stream's own repeats - so it reaches any period up to the crib's length, "
                "which no exhaustive sweep can. Control: WELCOMEWELCOMEPILGRIMTOTHEGREAT on block 2 gives DIUINITY with "
                "periods 8, 16, 24 and the page's plaintext; honours the interrupter rule, since a crib rune F must sit on a "
                "bare F and must not advance the key. Attack: thirty cribs, all offsets, best twenty candidates a page "
                "re-decoded with the resync beam, tail scored alone - every block fails, with the periods found equal to the "
                "crib lengths, which is what a coincidence looks like. One instrument note for the map: this drag is generic, "
                "so any future guess at a page's wording can be tested at no search cost.",
         evidence=["analysis/lane_415_cribdrag.json"], exp="EXP-415-CRIBS"),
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
