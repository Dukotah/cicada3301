"""Record the band table across lengths: no length stands out, and the closest block loses to its own shuffles."""
import json
import subprocess
import sys

LED = ["python3", "analysis/map_ledger.py"]
LEDGER = "analysis/map-ledger.jsonl"


def ids():
    return {json.loads(l)["id"] for l in open(LEDGER, encoding="utf-8") if l.strip()}


EXPERIMENTS = [
    dict(id="EXP-537-BANDS", lane="531",
         question="Do the corpus reads differ by key length, and does the best block anywhere survive its own searched "
                  "shuffle?",
         method="Collect every block read so far at lengths 10 to 15, report median and best per length against the "
                "-11.35 plant band, then take the single best block overall and run the same search on three shuffles of "
                "it at 256 restarts.",
         result="medians span 0.114 nats across the six lengths (-13.1486 at fifteen to -13.2628 at twelve), so no length "
                "stands out.  The closest block anywhere is page 65 at length fourteen, -11.9418, only 0.59 from the "
                "plant band - and its own searched shuffles reach -11.7895, so the shuffle wins.",
         verdict="negative", artifact="analysis/lane_531_bands.json"),
]

CLAIMS = [
    dict(id="K-INST-166", section="3. Instruments and their limits", lane="531", epistemic="established",
         text="The periodic-key search reads the same band at every length tried: medians across lengths 10 to 15 span "
              "0.114 nats (-13.1486 to -13.2628) against a plant band of -11.35, so no length stands out and the family "
              "fails uniformly rather than at some untried length.  The single closest block anywhere - page 65 at "
              "length fourteen, -11.9418, 0.59 from the plant band - is beaten by its own searched shuffles at -11.7895.",
         detail="The point of the table is that a negative per length is weaker than a statement across lengths: if the "
                "missing thing were the key length, the right length should separate; nothing separates by 0.114 nats "
                "over six lengths, while the same instrument recovers plants of those lengths at hit 1.00.  The closest "
                "block is recorded because it is the number a reader will find most suggestive - 0.59 nats is close - "
                "and the reason it is not evidence is the searched shuffle, which is the only honest null for a fitted "
                "key (K-INST-114, K-INST-141) and which reaches higher than the block itself.  The null here is three "
                "shuffles at 256 restarts, which is thin; it is enough to exclude this block, not enough to make a "
                "distribution.",
         evidence=["analysis/lane_531_bands.py", "analysis/lane_531_bands.json"],
         exp="EXP-537-BANDS"),
]


def main():
    have = ids()
    for e in EXPERIMENTS:
        if e["id"] in have:
            print("present", e["id"])
            continue
        cmd = LED + ["experiment", "--id", e["id"], "--question", e["question"], "--method", e["method"],
                     "--result", e["result"], "--verdict", e["verdict"], "--artifact", e["artifact"],
                     "--lane", str(e["lane"])]
        subprocess.run(cmd, check=True)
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
