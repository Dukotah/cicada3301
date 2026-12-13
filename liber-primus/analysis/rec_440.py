"""Record lanes 486 and 486b: the long key lengths, and how far the screen can be powered."""
import json
import subprocess
import sys

LED = ["python3", "analysis/map_ledger.py"]
LEDGER = "analysis/map-ledger.jsonl"


def ids():
    return {json.loads(l)["id"] for l in open(LEDGER, encoding="utf-8") if l.strip()}


EXPS = [
    dict(id="EXP-481-LONG-KEYS", lane="486",
         question="The deletion-aware screen has covered key lengths seven, eight and ten (K-INST-90) and thirteen "
                  "was climbed only with the four-window mean, which is blind past eleven per cent of runes dropped.  "
                  "What do eleven, thirteen and sixteen say when read with the path screen against a shuffle of each "
                  "block?",
         method="All fifty-two blocks of a hundred twenty runes and up, the eight-window phase path with two hundred "
                "fifty-six restarts and six sweeps at key lengths eleven, thirteen and sixteen, each block against one "
                "shuffle of itself; plants at five per cent of runes dropped validated at the same setting.",
         result="At eleven, nothing: excesses run -0.403 to +0.476 with a median of -0.016, best page 19, where the "
                "plant under the same setting holds +1.909.  At thirteen, -0.334 to +0.512 (median -0.011); at "
                "sixteen, -0.577 to +0.573 (median -0.033).  The plants are the caveat: length eleven comes back "
                "whole (hit 1.00, excess +1.909) and thirteen and sixteen do not (hit 0.231 and 0.25, excess -0.261 "
                "and -0.011), so only the eleven-rune row is a powered negative.",
         verdict="inconclusive", artifact="analysis/lane_486_long_keys.json"),
    dict(id="EXP-482-CLIMB-POWER", lane="486b",
         question="Is the thirteen and sixteen-rune silence a property of the book or of the instrument?  Lane 486's "
                  "plants failed there at two hundred fifty-six restarts.",
         method="The same plants at five per cent of runes dropped with four times the restarts and one more sweep "
                "(1024, seven), at two source lengths, so runes per phase is not the limiting factor.",
         result="Thirteen is reachable and sixteen is not.  At length thirteen a thousand twenty-four restarts return "
                "the plant whole on 229 runes and again on 453 (hit 1.00, score -19.016 both times); at length sixteen "
                "the hit stays at 0.12 on 226 and on 459 runes.  So the eleven-rune row of lane 486 is powered, the "
                "thirteen-rune row needs a thousand restarts and is not yet read that way, and sixteen is beyond this "
                "screen at the corpus's page length whatever the restarts.",
         verdict="pass", artifact="analysis/lane_486b_power.json"),
]

CLAIMS = [
    dict(id="K-INST-99", section="3. Instruments and their limits", lane="486b", epistemic="established",
         text="The eight-window path screen's reach in the deletion regime is now measured at the long lengths: at five "
              "per cent of runes dropped it recovers a planted key of eleven runes with two hundred fifty-six restarts "
              "(hit 1.00, excess +1.909), of thirteen runes with a thousand twenty-four restarts (hit 1.00 at both 229 "
              "and 453 runes), and of sixteen not at all - the hit stays at 0.12 on 226 and on 459 runes.",
         detail="This is the bound any long-key negative has to be read against, and it is why lane 486's thirteen and "
                "sixteen-rune rows cannot be called negatives: the instrument that produced them was underpowered at "
                "the setting used.  It also fixes what a decided run looks like - a thousand restarts for thirteen - "
                "and what is out of reach without a different instrument altogether.",
         evidence=["analysis/lane_486b_power.json", "analysis/lane_486b_power.py"],
         exp="EXP-482-CLIMB-POWER"),
    dict(id="K-INST-100", section="3. Instruments and their limits", lane="486", epistemic="established",
         text="No unsolved block carries an eleven-rune repeating key in the deletion regime: over fifty-two blocks "
              "the eight-window phase path gives excesses of -0.403 to +0.476 with a median of -0.016 (best page 19), "
              "where a planted eleven-rune key at five per cent of runes dropped holds +1.909 under the same setting "
              "and is recovered whole.",
         detail="Together with K-INST-90 (lengths seven, eight and ten) and K-INST-83 (transpositions), this leaves the "
                "short-key family excluded at every length the screen can actually decide in the deletion regime, and "
                "the lengths it cannot - thirteen at two hundred fifty-six restarts, sixteen at any restart count - "
                "named as bounds rather than turned into silence.",
         evidence=["analysis/lane_486_long_keys.json", "analysis/lane_486_long_keys.py"],
         exp="EXP-481-LONG-KEYS"),
    dict(id="K-EX-46", section="2. Excluded families", lane="486", epistemic="bounded",
         text="Repeating keys of thirteen and sixteen runes in the deletion regime are undecided, not excluded: the "
              "corpus reads give -0.334 to +0.512 at thirteen and -0.577 to +0.573 at sixteen, but the plants behind "
              "those settings come back at hit 0.231 and 0.25, so the rows say more about the instrument than about the "
              "book.  Thirteen is decidable at a thousand restarts (K-INST-99) and sixteen is not reachable with this "
              "screen at the corpus's page length.",
         detail="What would lift it: a thousand-restart run at thirteen, which is affordable at about a minute a climb, "
                "and a screen with finer re-phasing than eight windows for sixteen, where the phase count per key "
                "symbol is what fails rather than the runes available - the plant fails on 459 runes as surely as on "
                "226.",
         evidence=["analysis/lane_486_long_keys.json", "analysis/lane_486b_power.json"],
         exp="EXP-481-LONG-KEYS"),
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
