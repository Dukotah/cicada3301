"""Record the self-crib drag: every 16-rune window of the book's own plaintext tried against every unsolved block."""
import subprocess
import sys

LED = ["python3", "analysis/map_ledger.py"]


def has(tok):
    return tok in subprocess.run(LED + ["search", tok], capture_output=True, text=True).stdout


EXPS = [
    dict(id="EXP-416-SELFCRIBS", lane="416",
         question="If the book quotes itself, does any sentence of its known plaintext stand inside an unsolved block, "
                  "and can the key be read straight off it?",
         method="The crib drag of lane 415 is turned on the book's own deciphered text: its four thousand two hundred "
                "and seventeen runes of known plaintext cut into every sixteen-rune window, three thousand three hundred "
                "and twenty-three distinct, two thousand three hundred and fifteen of them free of F and so admissible "
                "under the interrupter rule. Each crib is slid along every offset of all fifty-six unsolved blocks, the "
                "drag is vectorised over cribs instead of keys, so cost is only offsets times blocks and no key space "
                "is entered; a candidate survives only if the stream it derives is periodic with period eight or less, "
                "and is then scored on the tail that follows the crib, never on the crib itself "
                "(analysis/lane_416_selfcribs.py).",
         result="Nothing survives. Three thousand three hundred and twenty-three cribs, all offsets, fifty-six blocks: "
                "zero rows pass the periodicity test, best tail coverage 0.000, the per-page table reading off None, "
                "period None, key none throughout. Lane 415's control stands beside it - the same machinery recovers "
                "DIUINITY on 03.jpg exactly - so the instrument is live and the book does not repeat itself: no sixteen "
                "rune stretch of the pages already read appears in any page not yet read, at any offset, at any period "
                "the solved pages use.",
         verdict="negative", artifact="analysis/lane_416_selfcribs.py"),
]

CLAIMS = [
    dict(id="K-EX-36", section="4. What the cipher is not", lane="416", epistemic="established",
         text="The book does not quote itself: none of the three thousand three hundred and twenty-three distinct "
              "sixteen-rune windows of its known plaintext stands anywhere in the fifty-six unsolved blocks, and no "
              "period of eight or less survives the drag.",
         detail="Same instrument as the external-crib drag, aimed inward: every sixteen-rune window of the four thousand "
                "two hundred and seventeen runes already deciphered (two thousand three hundred and fifteen without F, "
                "which the interrupter rule admits) is slid along all offsets of every unsolved block; a candidate must "
                "derive a stream periodic with period eight or less and is scored on the text after the crib. Zero "
                "survivors, best coverage 0.000, against the control that recovers DIUINITY from the crib on 03.jpg. "
                "Two consequences for the map: the repeating key of the unsolved pages cannot be a phrase lifted from the "
                "solved ones, and a page's wording cannot be guessed by borrowing the book's own voice - both were worth "
                "ruling out because the register analysis showed the model's English must be book-like to work at all.",
         evidence=["analysis/lane_416_selfcribs.json"], exp="EXP-416-SELFCRIBS"),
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
