"""Record lanes 491 and 492: the step structure of the solved pages, and the F channel inside the walk."""
import json
import subprocess
import sys

LED = ["python3", "analysis/map_ledger.py"]
LEDGER = "analysis/map-ledger.jsonl"


def ids():
    return {json.loads(l)["id"] for l in open(LEDGER, encoding="utf-8") if l.strip()}


EXPS = [
    dict(id="EXP-486-SKIP-STRUCTURE", lane="491",
         question="K-INST-96 found the solved pages read better when the walk may take a no-advance step, which is the "
                  "interrupter channel.  Checked position by position against the rig's plaintext, are those steps at "
                  "the F runes the map calls interrupters?",
         method="Both solved pages decoded by the zero-inclusive walk with their true keys, the chosen step at every "
                "position read out, and the runes at the zero steps and at the double steps listed.",
         result="No.  The walk reads 03.jpg to 0.968 and 14.jpg to 0.985 of the rig's plaintext with thirteen and six "
                "zero steps, and not one of them falls on an F - the decode emits no F at all, and the zeros sit on "
                "ordinary runes (O, I, P, S, T, M, NG, A on 03.jpg; U, TH, R, N, S, E on 14.jpg).  So the phase channel "
                "is real but it is not the F channel: the walk is absorbing the shift the interrupters cause without "
                "explaining the runes that cause it.",
         verdict="pass", artifact="analysis/lane_491_skip_structure.json"),
    dict(id="EXP-487-FBARE", lane="492",
         question="If an interrupter is a ciphertext F written bare with no key step (K-COR-76), a walk that carries "
                  "that option explicitly should give a complete account of a solved page - the F runes included - "
                  "where the walk without it reaches only 0.968 and 0.985.",
         method="The same exact Viterbi with three options a position: a bare F written as F with no advance where the "
                "ciphertext is F, an ordinary rune with one advance, and an ordinary rune with a double advance for a "
                "dropped rune, each with its log prior at three and a half and three and a half per cent.  Run on both "
                "solved pages with their true keys against the rig's plaintext.",
         result="It does.  On 03.jpg the walk reads 0.9951 of the rig's plaintext writing eight bare F's of the sixteen "
                "F runes in the ciphertext with one double step; on 14.jpg 0.9970 writing two bare F's of five and no "
                "double step.  And where the two texts part, the walk's is the better reading: 'THE END OF ALL THINGS' "
                "where the rig gives 'THE END O ALL THNGS', and 'THE VOICE OF THE CIRCUMFERENCE' where the rig gives "
                "'THE VOICE O THE CIRCUMFERENCE' - so the exact model restores the letter the rig drops.",
         verdict="pass", artifact="analysis/lane_492_fbare.json"),
]

CLAIMS = [
    dict(id="K-INST-105", section="3. Instruments and their limits", lane="492", epistemic="established",
         text="The interrupter channel belongs inside the phase walk and, once it is there, the walk gives a complete "
              "account of the two solved pages: with the option of writing a bare F and not turning the key at a "
              "ciphertext F, the exact Viterbi reads 03.jpg to 0.9951 and 14.jpg to 0.9970 of the rig's plaintext, "
              "writing eight and two bare F's, where the walk without that option reaches 0.968 and 0.985 and emits no "
              "F at all.",
         detail="Two things this settles.  K-COR-76's rule is confirmed by a decoder rather than by reading: an "
                "interrupter is a ciphertext F written bare with no key step, and the model now derives ten such "
                "positions on the two pages where the map counted nine by hand.  And the walk beats the rig where they "
                "part - 'THE END OF ALL THINGS' against 'THE END O ALL THNGS', 'THE VOICE OF THE CIRCUMFERENCE' against "
                "'THE VOICE O THE CIRCUMFERENCE' - so the reference text the map's controls are measured against is "
                "itself missing a rune at a bare F, which is worth knowing before any overlap is taken as a ceiling.",
         evidence=["analysis/lane_492_fbare.json", "analysis/lane_492_fbare.py",
                   "analysis/lane_491_skip_structure.json"],
         exp="EXP-487-FBARE"),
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
    subprocess.run(LED + ["attach", "--id", "K-COR-76", "--evidence",
                          "analysis/lane_492_fbare.json"], check=True)
    subprocess.run(LED + ["promote", "--id", "K-COR-76", "--to", "established",
                          "--reason", "Confirmed by an exact decoder rather than by reading: the phase walk given the "
                                      "bare-F option derives ten interrupter positions on the two solved pages "
                                      "(K-INST-105)."], check=True)
    subprocess.run(LED + ["build"], check=True)
    subprocess.run(["python3", "analysis/hypothesis_register.py"], check=True)
    print(subprocess.run(LED + ["check"], capture_output=True, text=True).stdout.strip() or "(clean)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
