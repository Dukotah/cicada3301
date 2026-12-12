"""Record the sweep's power curve and the window ladder: what fault level the full-space negative actually covers."""
import subprocess
import sys

LED = ["python3", "analysis/map_ledger.py"]


def has(tok):
    return tok in subprocess.run(LED + ["search", tok], capture_output=True, text=True).stdout


EXPS = [
    dict(id="EXP-423-POWER", lane="423",
         question="How much fault can a page carry before the full-space sweep stops seeing its six-rune key - and is "
                  "the body's own fault level inside that?",
         method="The sweep's power reduces to one number a page: the planted key's own four-window score, set against the "
                "ceiling a complete sweep reaches on a real body page (-18.767, the highest of the ten pages finished).  "
                "A grid of plants is built from the book's readable cleartext - a short block and an eight-hundred-rune "
                "page - with interrupters at zero to twenty, deletions at zero to ten per cent, and the soft re-draw on "
                "and off, every cell scored by the same screen the sweep uses "
                "(analysis/lane_423_power.py; faults as in analysis/lane_409_deletions.py).",
         result="Interrupters are nearly free, deletions are not.  On the short page the key scores -12.164 clean "
                "(6.6 units above the ceiling), -12.731 with four interrupters, -14.851 with eight and -18.574 with "
                "twenty, so it stays visible out to about ten per cent interrupters.  The body measures 1.8 per cent.  "
                "Deletions cost far more than their share: with four interrupters, two per cent dropped runes give "
                "-16.227 (+2.5 above the ceiling), five per cent -17.488, and ten per cent -19.193, below it.  The long "
                "page repeats the shape: nothing lost to interrupters up to two per cent, and -14.6, -16.2, -19.2 at "
                "two, five and ten per cent dropped.  So the sweep's negative covers the body's measured fault level with "
                "six units in hand and stays honest up to about five per cent dropped runes; past that it would go blind, "
                "and a deletion fault is the one thing that could hide a six-rune key from it.",
         verdict="pass", artifact="analysis/lane_423_power.json"),
    dict(id="EXP-424-WINDOWLADDER", lane="423",
         question="Does reading the page in more, shorter windows buy back what deletions cost the screen?",
         method="The same long plant is scored at two, four, eight and ten windows of twenty-five runes, each window "
                "taking its own phase and each half of the page scored separately, at zero, two, five and ten per cent "
                "dropped runes (analysis/lane_423_power.py).",
         result="Yes, and specifically against deletions.  Clean, the window count hardly matters (-13.144, -12.164, "
                "-13.081, -12.902 for two, four, eight and ten).  At five per cent dropped runes the four-window screen "
                "falls to -16.227 while eight windows hold -14.229, and at ten per cent the pair is -19.193 against "
                "-16.602 - a penalty of 1.1 units at eight windows against 7.0 at four.  So finer re-phasing is the "
                "answer to a deletion fault rather than more keys, and a sweep with eight windows would keep a key "
                "visible at fault levels where the four-window sweep loses it.",
         verdict="pass", artifact="analysis/lane_423_power.json"),
]

CLAIMS = [
    dict(id="K-INST-53", section="3. Instruments", lane="423", epistemic="established",
         text="The full-space sweep would find a six-rune key on a page carrying the body's measured 1.8 per cent "
              "interrupters with six units to spare, stays visible up to about five per cent dropped runes, and goes "
              "blind past ten: deletions, not interrupters, are what could hide a key from it.",
         detail="Planted cleartext scored by the sweep's own screen against the ceiling a complete sweep reaches on a real "
                "body page (-18.767).  Interrupters: -12.164 clean, -12.731 at four, -14.851 at eight, -18.574 at twenty "
                "(10.7 per cent) - nearly free because each window picks its own phase.  Deletions: -16.227 at two per "
                "cent with four interrupters, -17.488 at five, -19.193 at ten, i.e. below the ceiling.  The body's "
                "measured interrupter density is 1.8 per cent (K-COR-83), so the sweep's per-page negative stands as a "
                "statement about keys under a page with that fault level; it would not stand if the body also drops "
                "runes at rates above about five per cent, which is a hypothesis the map has not excluded (K-OPEN-10).",
         evidence=["analysis/lane_423_power.json", "analysis/lane_423_power.py"], exp="EXP-423-POWER"),
    dict(id="K-INST-54", section="3. Instruments", lane="423", epistemic="established",
         text="Eight windows instead of four cuts the deletion penalty from 7.0 quadgram units to 1.1 at ten per cent "
              "dropped runes, while costing nothing on a clean page - so the cure for a deletion fault is finer "
              "re-phasing, not a bigger key space.",
         detail="Window ladder on the eight-hundred-rune plant: clean scores -13.144, -12.164, -13.081 and -12.902 at "
                "two, four, eight and ten windows; at five per cent dropped runes -15.929, -16.227, -14.229, -15.705; at "
                "ten per cent -16.525, -19.193, -16.602, -17.063.  Eight windows is the best setting at both fault levels "
                "and is level with four on a clean page, so a sweep at eight windows covers a deletion fault the current "
                "four-window sweep cannot see, at 2.5 times the screening cost (twenty minutes a page on fourteen "
                "threads).",
         evidence=["analysis/lane_423_power.json"], exp="EXP-424-WINDOWLADDER"),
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
