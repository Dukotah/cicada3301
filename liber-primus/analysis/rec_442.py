"""Record lane 488: the likelihood at length sixteen, and the repeating-key family summarised."""
import json
import subprocess
import sys

LED = ["python3", "analysis/map_ledger.py"]
LEDGER = "analysis/map-ledger.jsonl"


def ids():
    return {json.loads(l)["id"] for l in open(LEDGER, encoding="utf-8") if l.strip()}


EXPS = [
    dict(id="EXP-484-SIXTEEN", lane="488",
         question="Length sixteen is the one row the path screen cannot reach at any restart count (K-INST-99).  The "
                  "likelihood objective scores the whole page as one model rather than eight windows, and it reached "
                  "length ten with eight restarts where the screen needed five hundred twelve.  Can it reach sixteen?",
         method="A sixteen-rune plant on the cleartext fixture at five and at three and a half per cent of runes "
                "dropped, coordinate ascent on the zero-inclusive likelihood with eight restarts and three sweeps, the "
                "path screen shortlisting five candidates a position.",
         result="At the mechanism's rate, yes.  At three and a half per cent the climb returns the plant whole (hit "
                "1.00, likelihood -2620.80); at five per cent it does not (hit 0.12, likelihood -2829.80).  So the "
                "likelihood decides sixteen where the screen cannot, but only up to the deletion rate the map's own "
                "mechanism implies, and it costs about six minutes a block.",
         verdict="pass", artifact="analysis/lane_488_sixteen.json"),
]

CLAIMS = [
    dict(id="K-INST-102", section="3. Instruments and their limits", lane="488", epistemic="established",
         text="The model likelihood reaches key length sixteen, where the eight-window path screen never does: a "
              "sixteen-rune plant at the mechanism's three and a half per cent of runes dropped comes back whole (hit "
              "1.00, likelihood -2620.80) at eight restarts, while at five per cent it does not (hit 0.12).  The reach "
              "is therefore rate-dependent as well as length-dependent, and at six minutes a block it is affordable "
              "for one length but not for a sweep.",
         detail="This changes what the sixteen-rune row means: it is not out of reach, it is out of reach *for the "
                "screen*.  The corpus has not been read at sixteen with the likelihood yet - that is the run this claim "
                "opens, and K-EX-46 stays bounded until it is done.  What would make it affordable is a cheaper inner "
                "loop: the shortlist is what costs, since every shortlisted candidate costs a full dynamic program.",
         evidence=["analysis/lane_488_sixteen.json", "analysis/lane_488_sixteen.py"],
         exp="EXP-484-SIXTEEN"),
    dict(id="K-INST-103", section="3. Instruments and their limits", lane="488", epistemic="established",
         text="The repeating-key family now stands excluded across the range the instruments decide: length six by the "
              "exhaustive sweep over 594 823 321 keys on pages 16 to 60, lengths seven, eight and ten by the "
              "eight-window path in the deletion regime (K-INST-90), eleven at two hundred fifty-six restarts "
              "(K-INST-100), thirteen at a thousand (K-INST-101), and transpositions of width three to five separately "
              "(K-INST-83).  Sixteen is the single length still open, and only because the corpus has not yet been "
              "read there with the likelihood that can decide it (K-INST-102).",
         detail="Written down because the family's map had grown a claim per length and no place that says what the "
                "whole range amounts to, which is the state a reader needs before proposing another sweep.  Every "
                "exclusion here is matched to the instrument that made it and to the plant that proves the instrument "
                "works at that setting - that pairing is what distinguishes these negatives from the ones the map "
                "retired earlier.",
         evidence=["analysis/lane_486b_power.json", "analysis/lane_487b_plant.json",
                   "analysis/lane_488_sixteen.json"],
         exp="EXP-484-SIXTEEN"),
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
    subprocess.run(LED + ["promote", "--id", "K-EX-46", "--to", "bounded",
                          "--reason", "Sixteen is decidable with the model likelihood at the mechanism's three and a "
                                      "half per cent (K-INST-102), so it is now a run rather than a wall: the corpus "
                                      "has not been read there yet, at about six minutes a block.",
                          "--evidence", "analysis/lane_488_sixteen.json"], check=True)
    subprocess.run(LED + ["promote", "--id", "K-OPEN-20", "--to", "open",
                          "--reason", "The campaign has closed pages 16 to 60 - forty-five blocks, each a full "
                                      "594 823 321-key sweep, maxima from -20.00 to -18.48 - and page 61 is in "
                                      "flight; forty-five of the fifty-six blocks are done."], check=True)
    subprocess.run(LED + ["build"], check=True)
    subprocess.run(["python3", "analysis/hypothesis_register.py"], check=True)
    print(subprocess.run(LED + ["check"], capture_output=True, text=True).stdout.strip() or "(clean)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
