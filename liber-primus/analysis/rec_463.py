"""Record why the exhaustive eight-window pass was stopped, so nobody wonders later or repeats it blind."""
import json
import subprocess
import sys

LED = ["python3", "analysis/map_ledger.py"]
LEDGER = "analysis/map-ledger.jsonl"


def ids():
    return {json.loads(l)["id"] for l in open(LEDGER, encoding="utf-8") if l.strip()}


CLAIMS = [
    dict(id="K-INST-126", section="3. Instruments and their limits", lane="506", epistemic="established",
         text="The exhaustive eight-window six-rune re-sweep was stopped at page 30 of 56 after fifteen pages, on "
              "purpose: at 80 000 to 98 000 keys a second it needed about fifty more CPU hours to re-derive a verdict "
              "that two independent lines already hold - K-INST-109's complete four-window campaign over all 594 823 321 "
              "keys on all fifty-six blocks, and K-INST-65's finding that eight windows change no block's verdict - while "
              "those fourteen threads are the difference between one and three blocks a minute on the lengths that are "
              "still open.",
         detail="Recorded because a reader who finds fifteen page files and a stopped process should not have to guess "
                "whether it crashed or was judged redundant, and because the resumption is one command: "
                "python3 analysis/lane_417_queue.py --shard 0 --of 1 --threads 14 --chunk 2000000 --windows 8 --tag _w8. "
                "The principle behind the decision is the map's own: the exact F-aware likelihood beats every screen by "
                "0.18 to 0.24 of a unit per window (K-INST-94, K-INST-106), so an exhaustive pass of a screen over a "
                "family the likelihood already reads is compute spent on the wrong instrument.  What was genuinely "
                "exhaustive and stays exhaustive is K-INST-109; what is a screen and stays a screen is this pass.",
         evidence=["analysis/lane_417_w8.log", "analysis/lane_417_queue.py"]),
]


def main():
    have = ids()
    for c in CLAIMS:
        if c["id"] in have:
            print("present", c["id"])
            continue
        cmd = LED + ["claim", "--id", c["id"], "--section", c["section"], "--lane", str(c["lane"]),
                     "--epistemic", c["epistemic"], "--text", c["text"], "--detail", c["detail"]]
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
