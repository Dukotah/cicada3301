"""Record the lexical re-reading of the pools: the quadgram pool is not hiding a readable page."""
import subprocess
import sys

LED = ["python3", "analysis/map_ledger.py"]


def has(tok):
    return tok in subprocess.run(LED + ["search", tok], capture_output=True, text=True).stdout


EXPS = [
    dict(id="EXP-429-POOLLEXICAL", lane="429",
         question="Could a page's key be sitting in the sweep's pool while the quadgram screen simply underrated it - i.e."
                  " does any pool key produce readable text?",
         method="The lexicon is the orthogonal test: decode and count how much of the result the book's own six-hundred-"
                "word vocabulary covers.  For each finished block the top eight hundred pool keys are decoded at all six "
                "rotations - four thousand eight hundred readings a page, since the screen reports a key stream and not a "
                "phase - and the best coverage is set against two references: two hundred random keys on the same page, "
                "and the plant, where a real reading is known (analysis/lane_429_pool_lexical.py).",
         result="Nothing readable is in the pools.  Random keys cover 0.003 to 0.004 of the text (worst case 0.05); the "
                "best of four thousand eight hundred readings a page covers 0.039 to 0.065 - four times below the 0.253 "
                "the plant's true key reaches and only a whisker above the random maximum.  The fragments that do appear "
                "are the partial fits K-INST-55 described: page 23's best reading contains THAT and THNG and nothing "
                "else.  So the sweep's negative is not an artefact of quadgram scoring: a page that read as words anywhere "
                "in the pool would have shown up here, and none of the nine does.",
         verdict="pass", artifact="analysis/lane_429_pool_lexical.json"),
]

CLAIMS = [
    dict(id="K-INST-58", section="3. Instruments", lane="429", epistemic="established",
         text="The sweep's pools contain no readable candidate: the best lexicon coverage over four thousand eight hundred "
              "decodings of a block is 0.039 to 0.065, against 0.253 for a page that really carries its key and 0.004 for "
              "random keys - so the quadgram screen is not underrating a page that would read.",
         detail="Orthogonal re-reading of nine finished blocks: top eight hundred pool keys times six rotations, scored by "
                "the book's own lexicon rather than by quadgrams.  Baseline 0.003-0.004 a page; every page's best is "
                "between 0.039 and 0.065, a factor of four below the planted key's 0.253.  The residual fragments are "
                "partial fits (page 23 yields THAT and THNG and no sentence).  What it settles for the map: the "
                "six-rune negatives are confirmed by an instrument that shares nothing with the one that produced the "
                "pools, which is the check a single scorer can never make for itself.",
         evidence=["analysis/lane_429_pool_lexical.json", "analysis/lane_429_pool_lexical.py"], exp="EXP-429-POOLLEXICAL"),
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
