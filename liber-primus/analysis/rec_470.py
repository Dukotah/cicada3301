"""Record lane 512/512b: the payload is not the AN END keystream, and the one four-run was a grid artefact."""
import json
import subprocess
import sys

LED = ["python3", "analysis/map_ledger.py"]
LEDGER = "analysis/map-ledger.jsonl"


def ids():
    return {json.loads(l)["id"] for l in open(LEDGER, encoding="utf-8") if l.strip()}


EXPS = [
    dict(id="EXP-511-PAYLOAD-CRIB", lane="512",
         question="The book carries a 256-byte blob in its own code pages - 253 of 256 bytes, every delta 26.  AN END is "
                  "the one place inside the unsolved block where the plaintext is known, so it hands over the true key over "
                  "48 positions.  Is the blob that keystream, used cyclically?",
         method="The key over the stanza from lane 260's verified prime rule (c_i - p_i there, since the rule reproduces the "
                "plaintext), laid against the payload's 256 bytes at all 256 cyclic offsets and both signs under four "
                "byte-to-rune mappings, with the longest run of consecutive matches as the statistic and the grid's own "
                "family-wise rate as the bar.",
         result="No, and the one candidate died under scrutiny.  Under b %% 29 there is a run of four at offset 153, sign -1 "
                "(6 matches of 48) - but a run of four appears in 3.5 per cent of such grids by chance, and the other three "
                "mappings put their best runs at different offsets and at length 3, 2 and 3.  A signal that moves when the "
                "mapping moves is noise.",
         verdict="negative", artifact="analysis/lane_512b_payload_stability.py"),
]

CLAIMS = [
    dict(id="K-INST-135", section="3. Instruments and their limits", lane="512", epistemic="established",
         text="The payload carried in the book's own code pages is not the AN END page's keystream: laid against the true key "
              "over that stanza at all 256 cyclic offsets, both signs and four byte-to-rune mappings, the best run of "
              "consecutive matches is four, and that one exists only under b %% 29 at offset 153 while the other three "
              "mappings give runs of 3, 2 and 3 at different offsets - a grid artefact, since a run of four arises in 3.5 "
              "per cent of grids this size by chance.",
         detail="Recorded with the near-miss visible on purpose.  The four-run is exactly the kind of thing that has been "
                "announced as a solution in this puzzle's history, and the reason it is not one is the mapping test: a "
                "keystream hypothesis has to survive the way the bytes are labelled, and this one does not.  The same "
                "test - run under every plausible mapping before anything is called - should be the gate for the other "
                "payload hypotheses the map still lists as open.",
         evidence=["analysis/lane_512_payload_crib.py", "analysis/lane_512b_payload_stability.py"],
         exp="EXP-511-PAYLOAD-CRIB"),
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
