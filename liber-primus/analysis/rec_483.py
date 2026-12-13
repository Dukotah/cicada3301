"""Record the three upstream crossings and what each one changes here - the floor under our screens, the limit on
K-OPEN-08, and the null-insertion reader that our own gates failed on."""
import json
import subprocess
import sys

LED = ["python3", "analysis/map_ledger.py"]
LEDGER = "analysis/map-ledger.jsonl"


def ids():
    return {json.loads(l)["id"] for l in open(LEDGER, encoding="utf-8") if l.strip()}


EXPERIMENTS = [
    dict(id="EXP-527-C2-REPRODUCED", lane="523",
         question="Does the upstream C2 recognizer reproduce its adjudicated power inside this tree?",
         method="Vendored challenges/examples/c2_llr_luxia.py and the panel it loads (panel-r36.npz) from upstream "
                "d2d930e, then ran our own copy of the checker: challenges/c2_short_recognizer.py with --seed 1337042, "
                "2000 windows per class, lengths 6/8/10/12.",
         result="headline 0.621 (mean TPR at 1% FPR, vs both nulls): L6 0.439, L8 0.644, L10 0.693, L12 0.708, "
                "against the 0.408 quadgram baseline. Identical to the number upstream adjudicated for that seed, so "
                "the claim holds here and the instrument is now available locally.",
         verdict="pass", artifact="docs/UPSTREAM-SYNC-2026-12-13.md"),
]

CLAIMS = [
    dict(id="K-INST-152", section="3. Instruments and their limits", lane="523", epistemic="established",
         text="Our own short-window screens are the weaker instrument by a measured margin: the upstream C2 recognizer "
              "reads 0.621 mean TPR at 1% false-positive rate over windows of 6-12 runes (L6 0.439, L8 0.644, L10 "
              "0.693, L12 0.708 with both nulls), against the 0.408 of the quadgram score our lanes have used for "
              "twelve-rune reads, the near-miss screen and the candidate re-reads.  The recognizer reproduces its "
              "upstream adjudicated number in this tree on seed 1337042 and is now local.",
         detail="This does not void those negatives, and it is recorded in the bounded sense rather than the "
                "established one on purpose: 'nothing in the space looks like plaintext to a 0.41-power screen' is what "
                "K-INST-127 and K-INST-128's corpus row actually say, and the space deserves a re-screen at 0.62 before "
                "it is called empty.  It is also a correction to habits rather than to facts: this map has spent many "
                "lanes sharpening decoders while screening them with an instrument a third weaker than one that was "
                "public on the same day.",
         evidence=["docs/UPSTREAM-SYNC-2026-12-13.md", "challenges/examples/c2_llr_luxia.py"],
         exp="EXP-527-C2-REPRODUCED"),
    dict(id="K-OPEN-20", section="5. Constructions still open", lane="523", epistemic="open",
         text="A two-layer read of a single page cannot carry the two-layer hypothesis: upstream's C13 crossing shows "
              "V-TWOLAYER is non-identifiable at L=240 in the COLLIDE direction - a rival independent English plaintext "
              "with a legal shift trajectory reproduces the ciphertext rune for rune at 0.88 and 0.95 of plants on "
              "fresh seeds, with the gate rejecting an echo of the true reading and any over-budget free shift.  So "
              "K-OPEN-08 stays open only against independent support, and 'it scores as English' is not that support.",
         detail="What would count: the same shift trajectory reading a second page, a jump-count distribution matching "
                "the published second-layer rate of ~0.186, or a RECOVER-direction result rather than a COLLIDE one.  "
                "The result is deliberately narrow - L=240, that one rate, that one construction - and upstream says so "
                "itself; it is recorded here because a lane that read a two-layer page at 0.819 was announced in this "
                "campaign's commit history as a reading, and this is the reason it must not be treated as one.",
         evidence=["docs/UPSTREAM-SYNC-2026-12-13.md", "challenges/examples/c13_collide_luxia.py"]),
    dict(id="K-INST-153", section="3. Instruments and their limits", lane="523", epistemic="established",
         text="The null-insertion family now has a reader in this tree that our own gates never produced: upstream's C9 "
              "crossing recovers 0.88 and 0.95 of V-NULL plants on two fresh seeds with wrong-key false-positive 0.00 "
              "and C3 7/7, with KEYSKIP as a 1.000 control, where the C3 reference beam reads V-NULL 0/40.  It is the "
              "complementary construction to our exact repair decoder: ours inverts the encoder advancing on a "
              "would-be repeat (K-INST-147), theirs inverts null insertion - the skip family that our deterministic "
              "gates failed on (K-INST-131, K-INST-133, K-INST-136).",
         detail="Recorded because the stopped V-DELETE GPU sweep (K-INST-134) was circling precisely this construction "
                "with no wrong-key false-positive rate to calibrate against, and because it makes the next family "
                "campaign concrete: run the null-insertion reader over the corpus with generator streams, rather than "
                "re-running a deletion sweep that was already rejected.  Untested here so far - nothing in this lane has "
                "executed the submission against the book, only reproduced the C2 recognizer's number; the C9 reader is "
                "vendored and its own adjudicated numbers are upstream's.",
         evidence=["docs/UPSTREAM-SYNC-2026-12-13.md", "challenges/examples/c9_vnull_luxia.py"]),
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
