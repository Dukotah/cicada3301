"""Record lanes 477 and 477b: the stage the pipeline needed, a decoder that lets the phase jump."""
import json
import subprocess
import sys

LED = ["python3", "analysis/map_ledger.py"]
LEDGER = "analysis/map-ledger.jsonl"


def ids():
    return {json.loads(l)["id"] for l in open(LEDGER, encoding="utf-8") if l.strip()}


EXPS = [
    dict(id="EXP-472-DRIFT-DECODE", lane="477",
         question="Lane 470 showed the sweep's stage four breaking on the fault the body actually has: with runes "
                  "dropped, the key comes back but best_repair cannot place it, because one global rotation cannot "
                  "follow a phase that moves by one at every dropped rune.  Does an exact dynamic program over the "
                  "phase walk read the page the way the mechanism wrote it?",
         method="A Viterbi over the last three key phases, 29^3 states with three transitions each, maximising the "
                "quadgram of the decode plus the log prior of each phase step; fixtures built by this lane itself "
                "(cleartext page, known six-rune key, deletions chosen here) so the text the deletions must leave is "
                "known exactly, at six drop rates, decoded with the true key and with the key lane 475's climb "
                "returns, and compared rune for rune with best_repair on the same key.",
         result="The decoder reads what the encipherer wrote.  Exact recovery is 1.000, 0.969, 0.944, 0.838, 0.646 "
                "and 0.702 at drop rates zero to thirty per cent, and identical with the climbed key, against "
                "1.000, 0.618, 0.380, 0.529, 0.380 and 0.327 for best_repair.  The number of phase jumps comes back "
                "exactly at five per cent (12 of 12) and nearly at ten (23 of 24), and the decoding is exact on a "
                "clean page only once a jump carries its prior cost: without it the walk invented seventy-seven "
                "deletions on a clean fixture and lost a quarter of a perfect reading.",
         verdict="pass", artifact="analysis/lane_477_drift_decode.json"),
    dict(id="EXP-473-DRIFT-PRIOR", lane="477b",
         question="The decoder's one free parameter is the deletion prior, which on a real page is the number the "
                  "map does not know.  Does profiling it over a grid recover the rate that was planted?",
         method="The same fixtures decoded with priors from half a per cent to thirty per cent, the prior whose "
                "decode scores best taken as the estimate, and the exact recovery recorded at each.",
         result="Partly.  Up to ten per cent the profile is flat - every prior from half a per cent to ten gives the "
                "same decode, exact to 0.944 at ten per cent - so the rate is not identified there and does not need "
                "to be.  Above it the profile moves the right way: at fifteen per cent the best prior is 0.15 with "
                "exact 0.877 against 0.838 at 0.034, and at twenty per cent a prior of 0.20 gives 0.911 against "
                "0.646.  The estimate itself is not reliable - at thirty per cent the best prior reads 0.30 with "
                "exact 0.643, worse than 0.702 at 0.034.",
         verdict="inconclusive", artifact="analysis/lane_477b_drift_prior.json"),
]

CLAIMS = [
    dict(id="K-INST-92", section="3. Instruments and their limits", lane="477", epistemic="established",
         text="The sweep's stage four is replaceable by an exact dynamic program over the key phase: allowing the "
              "phase to step by one or two at any position, with each step carrying its log prior, recovers 1.000, "
              "0.969, 0.944, 0.838, 0.646 and 0.702 of the runes exactly at drop rates zero to thirty per cent, "
              "against 1.000, 0.618, 0.380, 0.529, 0.380 and 0.327 for repair.best_repair on the same key, and it "
              "returns the number of drops exactly at five per cent (12 of 12) and to one at ten (23 of 24).",
         detail="This closes the gap lane 470 found: the chain now returns both the key and the page at the rate "
                "the body's own mechanism implies, and it means a page whose key the sweep finds would be readable.  "
                "The jump prior matters and is not an artefact: without it the same Viterbi invents seventy-seven "
                "deletions on a clean page and loses a quarter of a perfect reading, because a free walk buys "
                "quadgrams by substituting runes.  The prior cannot be estimated from the decode alone - the profile "
                "is flat to ten per cent and unreliable above (EXP-473) - so on a real page it should be held at the "
                "mechanism's three and a half per cent unless the doublet count says otherwise.",
         evidence=["analysis/lane_477_drift_decode.json", "analysis/lane_477_drift_decode.py",
                   "analysis/lane_477b_drift_prior.json"],
         exp="EXP-472-DRIFT-DECODE"),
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
