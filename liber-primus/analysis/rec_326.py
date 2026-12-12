"""Record lane 326: what a six-rune key would cost, measured instead of guessed."""
import subprocess
import sys

LED = ["python3", "analysis/map_ledger.py"]


def has(tok):
    return tok in subprocess.run(LED + ["search", tok], capture_output=True, text=True).stdout


EXPS = [
    dict(id="EXP-326-SIXCOST", lane="326",
         question="Is a six-rune key enumerable - 594 823 381 candidates - with a coarse screen, and what does that "
                  "screen cost in power and in time?",
         method="One pass over the key space is made to screen windows taken from the whole corpus at once, each window "
                "judged under the best of six constant phase shifts (a page's key phase is unknown, so every rotation has "
                "to be allowed for). The power is measured before the run: a page generated from a known six-rune key is "
                "screened by the same code against 200 000 random keys, once using only that page's windows and once with "
                "windows mixed from six pages (analysis/lane_326_six_keys.py).",
         result="Power is adequate only page by page, and time is not. On its own page the true key ranks 1 of 200 000, "
                "which projects to about the top 3 000 of 594 million; mixed with five unrelated pages it drops to rank "
                "731 of 200 000, a projection of 2.2 million, far outside any keep-list. The measured throughput is 16 "
                "million element-operations a second, so one page of twenty windows at six shifts costs about 31 hours of "
                "hand-wired numpy, and the corpus is fifty-eight pages. The run was therefore not started: six-rune keys "
                "stay outside the map's reach until a screen exists that is both phase-free and fast.",
         verdict="inconclusive", artifact="analysis/lane_326_six_keys.py"),
]

CLAIMS = [
    dict(id="K-OPEN-20", section="what is still alive", lane="326", epistemic="open",
         text="A six-rune repeating key (594 823 381 candidates) is not yet excluded, and the reason is now quantitative "
              "rather than vague: the screen that works page by page needs about 31 hours per page and loses its power "
              "when pages are pooled, so the route waits on a phase-free screen, not on more compute.",
         detail="EXP-326-SIXCOST. Control: a page generated from a known six-rune key ranks its true key 1 of 200 000 "
                "under the coarse screen using its own windows (projected top 3 000 of 594 million), but only 731 of "
                "200 000 once five unrelated pages are mixed in, which projects to 2.2 million and no keep-list. "
                "Throughput measured at 16 million element-operations a second against int64 numpy, so 31 hours per page, "
                "58 pages. With lane 319 spending the five-rune case and K-COR-69 closing every period up to 300 under a "
                "rigid phase, what is left here is the case where the key is six runes long and the repair has hidden it "
                "from the periodogram.",
         evidence=["analysis/lane_326_six_keys.py", "analysis/lane_326_six_keys.json"],
         exp="EXP-326-SIXCOST"),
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
