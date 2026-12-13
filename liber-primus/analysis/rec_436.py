"""Record lane 478: does drift help a real block more than it helps a shuffle of it?"""
import json
import subprocess
import sys

LED = ["python3", "analysis/map_ledger.py"]
LEDGER = "analysis/map-ledger.jsonl"


def ids():
    return {json.loads(l)["id"] for l in open(LEDGER, encoding="utf-8") if l.strip()}


EXPS = [
    dict(id="EXP-474-DRIFT-GAIN", lane="478",
         question="Lane 477's decoder prices a statistic that needs no key: how much a page's best reading improves "
                  "when the key phase is allowed to step, over the best single rotation of the same key.  If the "
                  "unsolved pages carry a drifting phase, a real block should gain more than a shuffle of itself, "
                  "since a shuffle has the same runes and no order for the drift to find.",
         method="For every block, the eight-window path climb returns a key; the page is decoded at all six "
                "rotations and the best mean quadgram is the base, then the phase-walk Viterbi decodes the same page "
                "and the difference is the gain.  The same is done for a shuffle of the block with its own climbed "
                "key, and a planted fixture at the mechanism's three and a half per cent is the positive control.",
         result="No block distinguishes itself.  Over fifty-six blocks the gain is +0.747 on average on the page and "
                "+0.739 on its shuffle, the difference averaging +0.008 with a standard deviation of 0.238; the "
                "largest difference is +0.874 on page 72 (85 runes) and the smallest -0.426 on page 70.  The planted "
                "fixture gains +1.934 from a base of -13.158 to a reading of -11.242, which is the cleartext's own "
                "score exactly.",
         verdict="negative", artifact="analysis/lane_478_drift_gain.json"),
]

CLAIMS = [
    dict(id="K-INST-93", section="3. Instruments and their limits", lane="478", epistemic="established",
         text="The phase-walk decoder gives a statistic that needs no key, and it finds nothing on the body: over "
              "fifty-six blocks a page's reading improves by +0.747 quadgram units on average when the phase may "
              "step, against +0.739 for a shuffle of the same runes with its own climbed key, a difference of "
              "+0.008 with a standard deviation of 0.238 and a range of -0.426 to +0.874.  A planted fixture at "
              "three and a half per cent of runes dropped gains +1.934, from -13.158 to the cleartext's own -11.242.",
         detail="This is the deletion hypothesis tested without a key, which the map has not had before: the "
                "screen-based negatives all ask whether one particular key stands out, while this asks whether any "
                "drifting phase is readable in the page at all.  The answer is that a real page's drift gain is "
                "indistinguishable from its own shuffle's, so there is no reading for a drift to find.  The two "
                "highest differences are on the shortest blocks (page 72 at 85 runes, page 31 at 159), which is "
                "K-INST-76's length effect again rather than a signal.",
         evidence=["analysis/lane_478_drift_gain.json", "analysis/lane_478_drift_gain.py"],
         exp="EXP-474-DRIFT-GAIN"),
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
