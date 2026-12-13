"""Record lanes 481 and 482: the new stage four on real solved pages, and which channel they carry."""
import json
import subprocess
import sys

LED = ["python3", "analysis/map_ledger.py"]
LEDGER = "analysis/map-ledger.jsonl"


def ids():
    return {json.loads(l)["id"] for l in open(LEDGER, encoding="utf-8") if l.strip()}


EXPS = [
    dict(id="EXP-477-REAL-CONTROL", lane="481",
         question="Every claim about the drift decoder rests on fixtures this map built.  The book has two solved "
                  "pages with known keywords - 03.jpg under DIVINITY and 14.jpg under FIRFUMFERENFE - and EXP-365 "
                  "already put an older decoder to them.  Does the decoder that is meant to replace stage four read "
                  "them, and by how much does the freedom help?",
         method="Both pages' ciphertext with their true keys, decoded by the phase-walk Viterbi at two deletion "
                "priors, against the rig's own plaintext of the same page, with two controls: the best single fixed "
                "phase over all rotations of the key, and a wrong key of the same length.",
         result="It reads them.  On 03.jpg the drift decode returns 0.907 of the rig's plaintext at a prior of half a "
                "per cent and 0.956 at three and a half, where the best fixed phase manages 0.494 and a wrong key "
                "0.191; on 14.jpg 0.976 and 0.976 against 0.867 fixed and 0.175 wrong.  The Viterbi emits 18 to 28 "
                "forward steps on 03.jpg and 10 on 14.jpg, where the rig's interrupter search found 7 and 2 "
                "no-advance positions.",
         verdict="pass", artifact="analysis/lane_481_real_control.json"),
    dict(id="EXP-478-CHANNEL-SPLIT", lane="482",
         question="A forward step (a dropped rune) and a zero step (an interrupter) are different channels, and a "
                  "cyclic key makes a shift of -1 equal to a shift of L-1, so a forward-only model can mimic an "
                  "interrupter by accumulating compensation.  Which channel do the solved pages actually carry, and "
                  "can the objective tell them apart?",
         method="The same Viterbi with three step sets - forward {1,2,3}, zero {0,1,2} and the union {0,1,2,3}, each "
                "step carrying its log prior at p of five per cent - run on both solved pages and on a fixture whose "
                "deletions are known (twelve drops at five per cent), with the step counts reported item by item.",
         result="The channels come apart cleanly, and the pages carry both.  On 03.jpg the zero set reads 0.968 "
                "against the forward set's 0.956 (thirteen zeros, six twos against twenty-five forward extras); on "
                "14.jpg 0.985 against 0.976 (six zeros, four twos); and on the deletion fixture the order reverses - "
                "forward 0.969 exact against zero 0.956, with the zero model inventing three zeros it was not given.  "
                "The union scores best on likelihood everywhere (-4306.85, -3335.55, -2597.47) and reads worse than "
                "the right constraint on two of the three cases (0.956, 0.982, 0.939).",
         verdict="pass", artifact="analysis/lane_482_zero_step.json"),
]

CLAIMS = [
    dict(id="K-INST-95", section="3. Instruments and their limits", lane="481", epistemic="established",
         text="The phase-walk decoder reads the book's two solved pages, not only this map's fixtures: given 03.jpg's "
              "true key it returns 0.907 of the rig's plaintext at a deletion prior of half a per cent and 0.956 at "
              "three and a half, and on 14.jpg 0.976 at both, where the best single fixed phase reaches 0.494 and "
              "0.867 and a wrong key of the same length 0.191 and 0.175.",
         detail="EXP-365 gave the older decoder the same control, so the pipeline's new last stage has the same "
                "real-page support its predecessor was made to earn.  What the control does not license is reading "
                "the emitted step count as a deletion count: the decoder emits 18 to 28 forward steps on 03.jpg where "
                "the rig's interrupter search found seven no-advance positions, and K-INST-96 shows what those steps "
                "are.",
         evidence=["analysis/lane_481_real_control.json", "analysis/lane_481_real_control.py"],
         exp="EXP-477-REAL-CONTROL"),
    dict(id="K-INST-96", section="3. Instruments and their limits", lane="482", epistemic="established",
         text="The two phase channels are separable and the solved pages carry both: a step set that allows a "
              "no-advance step reads 03.jpg to 0.968 and 14.jpg to 0.985, against 0.956 and 0.976 for a "
              "forward-only walk, while on a fixture whose fault is twelve dropped runes the order reverses - "
              "forward 0.969 exact against 0.956, with the zero model inventing three zeros it was never given.  The "
              "union of both channels scores best on likelihood on all three cases and reads worse than the correct "
              "constraint on two, so likelihood cannot be used to choose the model.",
         detail="This is the caveat the forward-only results needed.  With a cyclic key a shift of minus one equals a "
                "shift of L minus one, so a forward-only walk can imitate a no-advance step by accumulating "
                "compensating steps - which is what the 18 to 28 steps emitted on 03.jpg in K-INST-95 are, since the "
                "zero-step model finds thirteen zeros and six twos and reads better.  The practical consequence for "
                "stage four is that the step set has to come from the channel the map believes in for the page, "
                "calibrated on the two solved pages, not from whichever model maximises the score.",
         evidence=["analysis/lane_482_zero_step.json", "analysis/lane_482_zero_step.py",
                   "analysis/lane_482b_both.json"],
         exp="EXP-478-CHANNEL-SPLIT"),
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
