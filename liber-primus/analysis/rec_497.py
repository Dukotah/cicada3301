"""Pre-register the bar for the interior lengths (10, 11, 13) before any of them finishes."""
import json
import subprocess
import sys

LED = ["python3", "analysis/map_ledger.py"]
LEDGER = "analysis/map-ledger.jsonl"


def main():
    have = {json.loads(l)["id"] for l in open(LEDGER, encoding="utf-8") if l.strip()}
    cid = "K-INST-165"
    if cid in have:
        print("present", cid)
        return 0
    cmd = LED + ["claim", "--id", cid, "--section", "3. Instruments and their limits", "--lane", "530",
                 "--epistemic", "established",
                 "--text",
                 "The corpus has been read at 12, 14 and 15 runes and nowhere else, so 10, 11 and 13 are interior gaps of "
                 "the periodic space rather than closed lengths.  Their bar, registered before any of them finishes: a "
                 "block counts only if its per-window quadgram score reaches -12.0 - which is 1.2 nats above the -13.2 "
                 "band the existing lengths occupy and 0.7 below the -11.3 plant band - and only if its own searched "
                 "shuffle null stays below it, and only if the decode then passes the decode gate.",
                 "--detail",
                 "Two gaps are deliberate and one is an oversight worth naming: 12 and 14 were read first because 15 was "
                 "expensive, and the lengths between them were simply never queued, which in a map whose whole discipline "
                 "is coverage is the same error as an unclosed class.  The intervals matter because a repeating-key "
                 "search that skips a length closes nothing about it: K-INST-128's sentence is about twelve and fourteen, "
                 "and a reader who takes it as 'the short lengths are closed' is wrong about 10, 11 and 13.  The bar is "
                 "fixed now, at 512 restarts, with each block's own shuffle null to be searched the same way (K-INST-114) "
                 "before any block is called either way.",
                 "--evidence", "analysis/lane_503_corpus.py"]
    subprocess.run(cmd, check=True)
    print("recorded", cid)
    subprocess.run(LED + ["build"], check=True)
    subprocess.run(["python3", "analysis/hypothesis_register.py"], check=True)
    print(subprocess.run(LED + ["check"], capture_output=True, text=True).stdout.strip() or "(clean)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
