"""Record the corpus climb: six runes across the whole book in minutes, with each page's own shuffled control."""
import subprocess
import sys

LED = ["python3", "analysis/map_ledger.py"]


def has(tok):
    return tok in subprocess.run(LED + ["search", tok], capture_output=True, text=True).stdout


EXPS = [
    dict(id="EXP-438-CORPUSCLIMB", lane="438",
         question="Can the whole corpus be decided at six runes in minutes rather than in an overnight sweep, and does any "
                  "block exceed its own shuffled control?",
         method="The thousand-restart climb of lane 437 is run over every unsolved block beside a control made by shuffling "
                "that block's own runes - the same runes, no structure a key could read.  The excess of the page over its "
                "control is the signal measure, and the sweep's own exhaustive maximum is quoted wherever the sweep has "
                "reached the page, so the cheap screen is audited against the expensive one as it goes "
                "(analysis/lane_438_climb_corpus.py, resumable).",
         result="It agrees with the sweep and it says no.  On the nine blocks both screens have now covered the climb "
                "returns the exhaustive maximum exactly on eight -19.315, -19.392, -19.304, -19.874, -18.767, -19.466, -19.480, "
                "-19.931 - and comes 0.134 short on the ninth (page 22), never long.  Against its own shuffled control the "
                "excesses are +0.073, +0.059, +0.598, -0.400, +0.631, +0.112, -0.416, +0.139 and -0.843, i.e. scatter "
                "about zero with no page standing out: a block that carried a key would beat its control by several units.  "
                "The run continues over the remaining blocks at about half a minute each, so the corpus-wide negative at "
                "length six no longer depends on the sweep finishing.",
         verdict="pass", artifact="analysis/lane_438_climb_corpus.json"),
]

CLAIMS = [
    dict(id="K-EX-40", section="4. What the cipher is not", lane="438", epistemic="bounded",
         text="On the nine blocks decided so far by the cheap climb, none carries a six-rune key: the climb returns the "
              "sweep's exhaustive maximum to three decimals on eight and 0.134 short on the ninth, and no block exceeds its "
              "own rune-shuffled control by more than 0.63 units.",
         detail="Climb: a thousand restarts, six sweeps, the sweep's own statistic; control: the same block with its runes "
                "shuffled, which keeps the frequency and destroys the structure.  Excesses +0.073, +0.059, +0.598, -0.400, "
                "+0.631, +0.112, -0.416, +0.139, -0.843.  Because the climb under-reports and never over-reports on the "
                "nine pages where both screens ran, it can serve as the cheap instrument for the rest of the corpus - half a "
                "minute a block against eight - and the claim is bounded only because the remaining blocks are still being "
                "walked; K-EX-38 carries the sweep's own record as it grows.",
         evidence=["analysis/lane_438_climb_corpus.json", "analysis/lane_438_climb_corpus.py"], exp="EXP-438-CORPUSCLIMB"),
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
