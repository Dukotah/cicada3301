"""Record lane 489 (length sixteen at the model likelihood) and the relaunch of the deletion-class sweep."""
import json
import subprocess
import sys

LED = ["python3", "analysis/map_ledger.py"]
LEDGER = "analysis/map-ledger.jsonl"


def ids():
    return {json.loads(l)["id"] for l in open(LEDGER, encoding="utf-8") if l.strip()}


EXPS = [
    dict(id="EXP-498-SIXTEEN-CORPUS", lane="489",
         question="K-INST-102 says the model likelihood reaches key length sixteen at the mechanism's three and a half "
                  "per cent, where the eight-window screen never does.  Is that reach enough to read the corpus at "
                  "sixteen, and does any block stand out from a shuffle of itself searched the same way?",
         method="Coordinate ascent on the F-aware likelihood at length sixteen, eight restarts and three sweeps, six "
                "candidates a position from the path screen, over every unsolved block long enough to carry a "
                "sixteen-rune key; then the five highest blocks against two shuffles of themselves, each searched "
                "identically, taking the better shuffle as the null.",
         result="Nothing.  Forty-six blocks are long enough; they give -12.8444 to -12.5156 per window (median -12.7298), "
                "and the five highest - pages 18, 39, 23, 29, 55 - hold excesses of +0.0879, +0.1118, -0.0016, +0.0264 "
                "and -0.0052 over the better of two shuffles, the largest of them no bigger than the +0.19 a screen "
                "selection buys on a shuffled block by itself (K-INST-114).  A planted sixteen-rune key is recovered "
                "whole at these settings (hit 1.00, likelihood -2620.80).",
         verdict="negative", artifact="analysis/lane_489_sixteen_corpus.json"),

    dict(id="EXP-499-SWEEP-RESUME", lane="502",
         question="The deletion-class sweep of glibc's whole 2^32 is the map's biggest open computation and it was found "
                  "stopped at twelve per cent with the GPU idle.  Does it resume cleanly through its own queue, does the "
                  "plant gate still pass, and what is its true throughput on a loaded machine?",
         method="Restarted analysis/sweep_queue.py --families glibc, which runs the family's plant gate before the sweep, "
                "watches the checkpoint's mtime for stalls (K-INST-14) and stops the run if the best score ever rises "
                "above the bar.  Throughput measured by reading analysis/gl_vdelete.json's next field twice, ninety "
                "seconds apart, rather than trusting the sweep's own rate column.",
         result="It resumed.  The gate scanned 4096 seeds in half a second and recovered its plant (best -2.7965 at seed "
                "200001); the lane then covered 1 572 864 seeds in 90 s - 17 467 a second - with the GPU at 100 %, and "
                "after twelve per cent of the epoch the best score is still -3.4623 at seed 498442643, below the bar of "
                "-3.4178.  The log's own rate column reports figures up to thirteen million seeds a second, which is a "
                "per-chunk artefact and not the throughput.",
         verdict="inconclusive", artifact="analysis/gl_vdelete.json"),
]

CLAIMS = [
    dict(id="K-INST-116", section="3. Instruments and their limits", lane="489", epistemic="established",
         text="No unsolved block carries a sixteen-rune repeating key read with the complete mechanism: the forty-six "
              "blocks long enough give -12.8444 to -12.5156 per window (median -12.7298), and the five highest - pages 18, "
              "39, 23, 29, 55 - hold excesses of +0.0879, +0.1118, -0.0016, +0.0264 and -0.0052 over the better of two "
              "shuffles of themselves, where a sixteen-rune plant comes back whole at these settings (hit 1.00, likelihood "
              "-2620.80).",
         detail="This closes the last length the instrument is powered for at the mechanism's own rate.  Two things are "
                "worth carrying forward.  First, per-window likelihoods are not comparable across lengths - garbage at "
                "sixteen sits at -12.73 and garbage at nine at -13.25, because a longer key has more freedom - so every "
                "length has to be judged against its own shuffle, which is what these five nulls are for.  Second, the "
                "whole repeating-key family is now excluded where the instrument reaches (six to eleven, thirteen, "
                "sixteen at three and a half per cent), and the three lengths that remain - twelve, fourteen, fifteen - "
                "are limited by restarts, not by the book (K-INST-112, K-EX-47).",
         evidence=["analysis/lane_489_sixteen_corpus.json", "analysis/lane_489_sixteen_corpus.py"],
         exp="EXP-498-SIXTEEN-CORPUS"),

    dict(id="K-INST-117", section="3. Instruments and their limits", lane="502", epistemic="established",
         text="The deletion-class sweep of glibc runs at 17 467 seeds a second on a loaded machine (1 572 864 seeds "
              "measured in 90 s by reading its checkpoint, not its log), covers twelve per cent of the 2^32 epoch with "
              "the best score still below bar (-3.4623 against -3.4178), and resumes through analysis/sweep_queue.py "
              "only after its plant gate recovers a real key - 4096 seeds scanned, best -2.7965 at seed 200001.  Its "
              "log's own rate column overstates the throughput by up to a thousandfold.",
         detail="Recorded because the sweep is the map's only computation measured in days, and because a future reader "
                "would otherwise trust the rate column and conclude the epoch finishes in minutes.  The bar and the null "
                "are recomputed against all cells, so a below-bar best means the epoch so far holds nothing the "
                "instrument can distinguish from shuffled data - not that the sweep is idle.  Health is the checkpoint's "
                "mtime (K-INST-14) and, per K-INST-19, a wedged lane returns all-zero scores, which the queue's stall "
                "watchdog catches by killing and resuming from the checkpoint.",
         evidence=["analysis/gl_vdelete.json", "analysis/sweep_queue.py", "analysis/sweep_queue.log"],
         exp="EXP-499-SWEEP-RESUME"),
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
