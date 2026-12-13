"""Record lane 494: the corpus searched on the complete mechanism."""
import json
import subprocess
import sys

LED = ["python3", "analysis/map_ledger.py"]
LEDGER = "analysis/map-ledger.jsonl"


def ids():
    return {json.loads(l)["id"] for l in open(LEDGER, encoding="utf-8") if l.strip()}


EXPS = [
    dict(id="EXP-489-FBARE-CORPUS", lane="494",
         question="K-INST-106 made the F-aware likelihood the sharpest objective on the map - both channels, a margin "
                  "a fifth to a third of a unit per window better than any partial model.  Searched with it, does any "
                  "block carry a six-rune key at the mechanism's own setting?",
         method="All fifty-six blocks: coordinate ascent on the F-aware likelihood at key length six, eight restarts and "
                "three sweeps, the path screen shortlisting five candidates a position; per-window likelihood, the "
                "number of bare F's written and the number of double steps recorded; the eight highest blocks re-read "
                "against three shuffles of themselves each.",
         result="Nothing.  Per-window likelihoods run -13.452 to -12.768 with a median of -13.351, and the eight "
                "highest blocks sit at excesses of +0.163, +0.070, +0.058, +0.022, +0.005, -0.060, -0.084 and -0.132 "
                "against their own shuffles (page 65 highest at -12.768).  A planted six-rune key at the mechanism's "
                "setting scores -11.662 per window, about a unit above the best block.  The step profile says the same: "
                "on real blocks the fitted walk writes 0.86 bare F's on average (range 0 to 4) and takes 27 double steps "
                "(range 9 to 47) over a page of 240 to 270 runes, where the two solved pages need 8 and 2 bare F's and "
                "1 and 0 double steps.",
         verdict="negative", artifact="analysis/lane_494_fbare_corpus.json"),
]

CLAIMS = [
    dict(id="K-INST-107", section="3. Instruments and their limits", lane="494", epistemic="established",
         text="Searched with the complete mechanism - bare F with no key step, single advance, double advance for a "
              "dropped rune, all in one exact Viterbi - no unsolved block carries a six-rune key: over fifty-six blocks "
              "the per-window likelihood runs -13.452 to -12.768 (median -13.351) and the eight highest sit at "
              "excesses of +0.163 to -0.132 over three shuffles of themselves, where a planted key at the mechanism's "
              "setting reaches -11.662.  The fitted walks write 0.86 bare F's and 27 double steps a page where the "
              "solved pages need 8 or 2 and 1 or 0.",
         detail="This is the negative the whole instrument line was built for: the first search of the corpus under a "
                "model that carries both of the channels the map says the book uses, on the objective that separates a "
                "true key better than any other (K-INST-106).  It agrees with the exhaustive sweep over 594 823 321 keys "
                "on six-rune keys (K-OPEN-20), with the path screen in the deletion regime (K-INST-87), and with the "
                "cross-instrument consensus that found no block rising anywhere (K-INST-104) - four instruments of "
                "different kinds, one answer.  The step profile is the cheapest tell for any future candidate and it is "
                "recorded here for that reason: bare F's near the book's own F count and a handful of double steps, not "
                "a handful of F's and dozens of doubles.",
         evidence=["analysis/lane_494_fbare_corpus.json", "analysis/lane_494_fbare_corpus.py"],
         exp="EXP-489-FBARE-CORPUS"),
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
