"""Record the pool-width measurement and the screen that survives an early interrupter."""
import subprocess
import sys

LED = ["python3", "analysis/map_ledger.py"]


def has(tok):
    return tok in subprocess.run(LED + ["search", tok], capture_output=True, text=True).stdout


EXPS = [
    dict(id="EXP-403-POOL", lane="403",
         question="What pool width does a true six-rune key need under the prefix screen, and does the register mixture buy "
                  "it?",
         method="Plant six-rune keys in 187 runes of real book English at three channels - honest, with the body's 2 per cent "
                "repair, and with four interrupters - score the hundred-rune prefix against 200 000 random keys of the same "
                "length with the KJV table and with the half-mixture of the book's own register, and convert the true key's z "
                "to the number of random keys of the 29^6 = 594 823 381 space expected to beat it "
                "(analysis/lane_403_pool.py).",
         result="Honest and repaired keys are in no danger: z 27.9 to 29.3 (KJV) and 38.4 to 40.2 (mixture), which implies "
                "less than one random key of the whole space beats them, against the campaign's keep of 300. The interrupted "
                "channel is the opposite: z 0.29, 1.57 and 19.05 for the three plantings, implying a pool of 2.3e8, 3.5e7 and "
                "under one. The spread is where the first interrupter falls, since a fixed phase is wrong from that position "
                "on, and it means such a page's key is thrown away before the fine stage ever sees it.",
         verdict="pass", artifact="analysis/lane_403_pool.py"),
    dict(id="EXP-404-PHASESCREEN", lane="404",
         question="Does a screen that lets each window pick its own phase recover the interrupted cases?",
         method="The same plantings, six of them so the interrupter positions vary, scored two ways against 100 000 random "
                "keys: the rigid prefix the sweep uses, and twenty-five-rune windows each taking whichever of the key's six "
                "phases reads best, standardised by the measured window nulls and summed (K-INST-33). Both plaintext tables, "
                "and the true key's z converted to an implied pool rank (analysis/lane_404_phasescreen.py).",
         result="Yes, decisively. Rigid: z 2.86 to 14.18 under KJV and 3.48 to 18.29 under the mixture, worst when the first "
                "interrupter is at rune 13, where the implied pool is 1.24 million under KJV and 152 000 under the mixture - "
                "both far outside a keep of 300. Phase-free: z 15.1 to 21.7 under KJV and 18.2 to 26.7 under the mixture, "
                "implying less than one random key of the whole space in every one of the six plantings. So the phase-free "
                "screen with the book's own register keeps every interrupted key, and the rigid screen loses some.",
         verdict="pass", artifact="analysis/lane_404_phasescreen.py"),
]

CLAIMS = [
    dict(id="K-INST-39", section="5. Instruments and their limits", lane="404", epistemic="established",
         text="The rigid prefix screen loses a six-rune key on a page carrying an early interrupter - z as low as 2.9, an "
              "implied pool of a million keys against a keep of 300 - and a screen whose windows each pick their own phase, "
              "scored with the book's own register, holds z 18 to 27 on every such planting.",
         detail="Six plantings of six-rune keys into real book English with four interrupters, against 100 000 random keys. "
                "Rigid prefix, KJV table: z 2.86 to 14.18, median 7.28; rigid with the half-mixture: 3.48 to 18.29, median "
                "10.29. Phase-free windows with the half-mixture: 18.22 to 26.74, median 25.06, implying fewer than one random "
                "key of the 594 823 381-member space beats the true key in every case. The damage tracks the first "
                "interrupter's position - at rune 13 the rigid screen leaves the key at 152 000, at rune 45 at under one - "
                "which is the drift of K-COR-81 acting on the screen rather than on a decode. Honest and repaired pages are in "
                "no danger under either screen (z 28 to 40, EXP-403-POOL), so what the campaign is exposed to is exactly the "
                "pages that carry interrupters, and nothing in the map says which those are (K-COR-84).",
         evidence=["analysis/lane_404_phasescreen.json", "analysis/lane_403_pool.json"], exp="EXP-404-PHASESCREEN"),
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
