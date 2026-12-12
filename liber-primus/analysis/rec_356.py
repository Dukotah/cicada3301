"""Record the screen measurement, the re-base, and the pipeline's control result."""
import subprocess
import sys

LED = ["python3", "analysis/map_ledger.py"]


def has(tok):
    return tok in subprocess.run(LED + ["search", tok], capture_output=True, text=True).stdout


EXPS = [
    dict(id="EXP-371-QUADSCREEN", lane="371",
         question="Would the repo's four-register quadgram model find keys that the ladder's KJV-bigram screen misses?",
         method="On the two pages whose key is known (03.jpg / DIVINITY, 14.jpg / FIRFUMFERENFE), score the hundred-rune "
                "prefix decode of 20 000 random keys of the true key's length with both instruments and measure how far "
                "the true key stands above the random mean under each (analysis/lane_371_quadgram_screen.py).",
         result="The true key stands at z = 4.40 (03.jpg) and 4.49 (14.jpg) under bigrams and z = 5.23 and 5.24 under the "
                "quadgram model, and the two instruments are only 0.48-correlated, so they measure partly different "
                "things. Both put the true key above all 20 000 sampled keys. The gain is real but the decisive step is "
                "the one lane 373 takes: summing the score over the prefix's windows and using a quadgram over runes.",
         verdict="pass", artifact="analysis/lane_371_quadgram_screen.py"),
    dict(id="EXP-373-SCREENPOWER", lane="373",
         question="Measured as the search actually uses it - score summed over the prefix's windows - how much power does "
                  "each channel give the L = 6 pool, and does the pool of 300 hold a true key?",
         method="Rebuild the screen as a 29^4 rune-quadgram table plus the existing KJV bigram table, score the "
                "hundred-rune prefix in three windows with the best of shifts 0/1 per window, and measure the true key "
                "of each solved page against 20 000 random keys of the same length (analysis/qscreen.py, "
                "analysis/lane_373_screen_power.py). The bar a keep of 300 out of 29^6 = 5.9e8 imposes is the 300th "
                "largest of that many draws, i.e. z = 4.89.",
         result="03.jpg: bigram z 5.95, quadgram z 18.2, standardised sum 11.8. 14.jpg: 5.40, 25.4, 13.7. Correlations "
                "0.44 and 0.36, so the channels are not redundant; but the sum is dominated by the weaker channel's "
                "scale, which is why the quadgram channel alone is the right screen. Against the 4.89 bar the bigram "
                "channel clears by about one standard deviation and the quadgram channel by thirteen, and the observed "
                "null maxima stay below the Gaussian bar, so the tail is lighter than the bar assumes.",
         verdict="pass", artifact="analysis/lane_373_screen_power.py"),
    dict(id="EXP-375-REBASE", lane="375",
         question="Does the re-based pipeline still recover a six-rune key, at usable speed, before seven shards are "
                  "pointed at it?",
         method="Smoke-test lane 340's new two-stage search_page - a bigram pre-screen keeping 200 000 keys per page, "
                "then a quadgram re-rank to 300 and the two-draw decode - over a slice of the control page's key space "
                "chosen to contain the batch holding the planted key (analysis/lane_374_screen_sanity.py, "
                "analysis/lane_375_pipeline_smoke.py).",
         result="The planted key comes back at rank 1 with score -3.0214 and the decode reads SOMEWISDOMTHEPRIMESARE..."
                " and on its own the quadgram screen puts that key at z = 22.9 against 200 000 random six-rune keys and "
                "above all of them. Stage one runs at 250 000 keys/s per shard, so a page costs about 39 minutes, which "
                "is the cost it already had. The seven pages completed under the bigram-only screen were cleared and "
                "backed up as non-evidence.",
         verdict="pass", artifact="analysis/lane_375_pipeline_smoke.py"),
]

CLAIMS = [
    dict(id="K-INST-26", section="instruments, bars and calibration", lane="373", epistemic="established",
         text="A keep of 300 at L = 6 needs a screen whose true-key margin beats z = 4.89; the KJV-bigram screen gives "
              "5.4-6.0 and a rune-quadgram screen gives 18-25, so the six-rune campaign is now a 200 000-key bigram pool "
              "re-ranked by quadgrams, at unchanged cost.",
         detail="The bar is the 300th largest of 5.9e8 draws (p = 5.1e-7, z = 4.89). Measured on the solved pages with "
                "the score summed over the prefix's three windows: bigram 5.95 and 5.40, quadgram 18.2 and 25.4, their "
                "standardised sum 11.8 and 13.7, channels correlated 0.44 and 0.36. The bigram margin is about one "
                "standard deviation - marginal, and a body page carrying repairs would spend part of it - while the "
                "quadgram margin is thirteen. The two-stage design keeps stage one at 250 000 keys/s per shard, so "
                "nothing is lost in wall-clock: this is the seventh instance of the pattern K-INST-19 and K-INST-22 "
                "established, that the ceiling of these campaigns is the instrument and not the enumeration.",
         evidence=["analysis/qscreen.py", "analysis/lane_373_screen_power.py", "analysis/lane_375_pipeline_smoke.py"],
         exp="EXP-373-SCREENPOWER"),
    dict(id="K-INST-27", section="instruments, bars and calibration", lane="375", epistemic="established",
         text="Seven completed pages of the six-rune sweep are not evidence: they were screened with a pool of 300 chosen "
              "by bigrams alone, which is marginal at exactly the level a true key occupies, so they were backed up and "
              "re-run under the re-based screen.",
         detail="The checkpoints held one page per shard (blocks 2, 3, 13, 14, 16, 17, 18) with a best score around -3.5 "
                "to -3.9 and zero dictionary pairs. Those values are what the screen was expected to produce; they are "
                "not a negative on those pages, because the pool could have excluded the key before decoding. The "
                "backups are lane_340_six_keys_shard<N>.bigram.json and the run now covers all sixty blocks under the "
                "pool-plus-quadgram pipeline. Recorded because a completed page in a checkpoint looks like a result and "
                "is not one.",
         evidence=["analysis/rebased_340.py"], exp="EXP-375-REBASE"),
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
