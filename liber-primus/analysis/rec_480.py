"""Record the two bugs that kept the stream decoder near-exact, and the cross-check that the periodic decoder is clean."""
import json
import subprocess
import sys

LED = ["python3", "analysis/map_ledger.py"]
LEDGER = "analysis/map-ledger.jsonl"


def ids():
    return {json.loads(l)["id"] for l in open(LEDGER, encoding="utf-8") if l.strip()}


EXPERIMENTS = [
    dict(id="EXP-521-STREAM-ORDER", lane="519c",
         question="Which ordering does pscreen's quadgram table use - oldest rune or newest in the N**3 slot?",
         method="Score the same 240-rune cleartext under both index orders with pscreen.mixture(), and a shuffled "
                "control, instead of reading the table's construction and trusting it.",
         result="oldest-first: cleartext mean -11.2191, shuffle -13.3030; newest-first: cleartext -13.0051, shuffle "
                "-13.3528. The table is oldest-first, and it separates cleartext from shuffle by 2.08 nats under that "
                "ordering against 0.35 under the reverse - the reverse ordering was the stream decoder's first bug.",
         verdict="pass", artifact="analysis/lane_519c_diag.json"),
    dict(id="EXP-522-STREAM-EXACT", lane="519b",
         question="Is the stream repair decoder exact now that the quadgram order and the repaired position's own "
                  "key step are both right?",
         method="Four fixtures: MT19937 stream, the book's cleartext, the repair encoder at reps 0.8 and 1.0, seeds 0 "
                "and 3301.  Decode with the same stream and compare rune for rune, and separately compare the found "
                "repair positions with the encoder's own list.",
         result="recovery 1.0000 on all four (repairs 2/2, 13/13, 5/5, 8/8 found, positions equal on the two "
                "reps-0.8 fixtures).  Before the fix: 0.9917, 0.9292, 0.9792, 0.9708, with the mismatched positions "
                "exactly the repair list - the defect was local, not a phase drift.",
         verdict="pass", artifact="analysis/lane_519b_stream.json"),
    dict(id="EXP-523-PERIODIC-CLEAN", lane="519e",
         question="Does the periodic repair decoder (lane 514) have the same off-by-one at repaired positions that the "
                  "stream decoder had?",
         method="Encipher the book's cleartext with lane 513's encode_repair at key lengths 6 and 8, reps 0.8 and 1.0, "
                "decode with lane 514's decode_repair with the true key, and list the wrong positions beside the "
                "repair list.",
         result="recovery 1.0000 on all four, zero wrong positions, repair counts 1, 7, 2, 5.  Its bookkeeping differs "
                "from the stream lane's - the step is applied to the current rune as a destination phase - but it is "
                "consistent with the encoder, so lane 514 needs no correction and the K-INST-138 result stands.",
         verdict="pass", artifact="analysis/lane_519e_diag.json"),
]

CLAIMS = [
    dict(id="K-INST-147", section="3. Instruments and their limits", lane="519b", epistemic="established",
         text="The stream repair decoder is now exact: recovery 1.0000 on four fixtures (MT19937 stream, the book's "
              "cleartext, repair encoder at reps 0.8 and 1.0, seeds 0 and 3301), with the encoder's repair positions "
              "recovered exactly.  Two defects stood between it and exactness, both local and both invisible in the "
              "aggregate recovery: the pscreen quadgram table is indexed with the OLDEST rune in the N**3 slot, and the "
              "decoder had it reversed; and a repaired position takes the stream rune ADVANCED by its own repair, which "
              "the decoder left out, so exactly the repaired positions decoded wrong (0.9917/0.9292/0.9792/0.9708, the "
              "wrong positions being the repair list).",
         detail="This is the instrument the reopened generator branch (K-EX-18, withdrawn by K-OPEN-18) needs: the "
                "periodic decoder is cubic in the key length, while a generator's stream makes the hidden state the "
                "repair count alone, so the DP is (position x repairs) and a family costs tens of operations per rune "
                "instead of thousands.  The quadgram-order test is worth keeping as a standing check: it is two lines, it "
                "measures 2.08 nats of cleartext-versus-shuffle separation in the right order against 0.35 in the wrong "
                "one, and a reversed table degrades every decoder in the lane quietly rather than loudly.  Both bugs are "
                "the same species as the transposed mask axis of K-INST-138: a near-exact number that hides a mechanical "
                "error in one axis, which is why the fixtures list positions and not just the aggregate.",
         evidence=["analysis/lane_519b_stream.py", "analysis/lane_519b_stream.json",
                   "analysis/lane_519c_diag.py", "analysis/lane_519c_diag.json",
                   "analysis/lane_519d_diag.py", "analysis/lane_519d_diag.json"],
         exp="EXP-522-STREAM-EXACT"),
    dict(id="K-INST-148", section="3. Instruments and their limits", lane="519e", epistemic="established",
         text="The periodic repair decoder of lane 514 does not share the stream decoder's off-by-one: enciphering with "
              "lane 513's encoder at key lengths 6 and 8 and decoding with the true key returns recovery 1.0000 with zero "
              "wrong positions, so K-INST-138's exactness stands and the corpus decoders need no correction.",
         detail="Asked because the two lanes bookkeep the repair differently - 514 applies the step to the current rune "
                "as a destination phase, while 519b carries the repair count - and a lane that is exact on its own "
                "fixture is not evidence that it encodes the same cipher unless the encoders are the same one.  Here they "
                "are: both lanes import lane 513's encode_repair, so the agreement is a test and not a coincidence.  "
                "Recorded as a negative so that a future reader does not 'fix' a decoder that is already right, which is "
                "the mirror of the K-INST-132 hazard.",
         evidence=["analysis/lane_519e_check.py", "analysis/lane_519e_diag.json"],
         exp="EXP-523-PERIODIC-CLEAN"),
]


def main():
    have = ids()
    for e in EXPERIMENTS:
        if e["id"] in have:
            print("present", e["id"])
            continue
        cmd = LED + ["experiment", "--id", e["id"], "--question", e["question"], "--method", e["method"],
                     "--result", e["result"], "--verdict", e["verdict"], "--artifact", e["artifact"],
                     "--lane", str(e["lane"])]
        subprocess.run(cmd, check=True)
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
