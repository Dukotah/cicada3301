"""Record lane 475: key lengths the sweep cannot reach, read with the screen that survives deletions."""
import json
import subprocess
import sys

LED = ["python3", "analysis/map_ledger.py"]
LEDGER = "analysis/map-ledger.jsonl"


def ids():
    return {json.loads(l)["id"] for l in open(LEDGER, encoding="utf-8") if l.strip()}


EXPS = [
    dict(id="EXP-470-PATH8-LENGTHS", lane="475",
         question="Lane 437 climbed key lengths seven to thirteen with the four-window mean and found nothing, "
                  "but that screen is blind past about eleven per cent of runes dropped (K-INST-85), so its "
                  "negative carries the sweep's weakness.  With the eight-window path - which recovers a planted "
                  "key at twenty per cent - does any block carry a repeating key of seven, eight or ten runes?",
         method="All fifty-six blocks, a coordinate ascent on the eight-window phase path (512 restarts, six "
                "sweeps, slack three) at key lengths seven, eight and ten, each block against a shuffle of itself.  "
                "The plants were re-validated at the same restart count on a cleartext fixture dropping ten per "
                "cent of its runes, and come back whole at every length with excesses of +3.32, +2.25 and +1.10.",
         result="Nothing, at any of the three lengths.  Excesses run -0.300 to +0.841 at seven (median -0.016, best "
                "page 67 on 92 runes), -0.369 to +0.393 at eight (median +0.016, best page 62), and -1.391 to "
                "+0.606 at ten (median -0.002, best page 49 and page 57 at +0.569).  A planted key at ten per cent "
                "of runes dropped sits at +1.10 to +3.32 on the same screen, so the best block at every length "
                "falls short of a plant at the deletion rate the body's own mechanism implies.",
         verdict="negative", artifact="analysis/lane_475_path8_lengths.json"),
]

CLAIMS = [
    dict(id="K-INST-90", section="3. Instruments and their limits", lane="475", epistemic="established",
         text="No unsolved block carries a repeating key of seven, eight or ten runes read with the screen that "
              "survives deletions: over fifty-six blocks the eight-window phase path gives excesses of -0.300 to "
              "+0.841 at length seven (median -0.016), -0.369 to +0.393 at eight (median +0.016) and -1.391 to "
              "+0.606 at ten (median -0.002), where a planted key at ten per cent of runes dropped sits at +3.32, "
              "+2.25 and +1.10 at those lengths.",
         detail="This is the deletion-regime counterpart of lane 437's negative, which was read with the "
                "four-window mean and so inherited the sweep's blind spot.  It extends the exclusion past the "
                "six-rune space the exhaustive sweep can reach, and it is the first statement on the map about "
                "lengths seven to ten that does not depend on a screen that stops working at eleven per cent.  "
                "The best blocks are re-read against twenty-four shuffles each in lane 476, since one shuffle is "
                "one draw (K-INST-89).",
         evidence=["analysis/lane_475_path8_lengths.json", "analysis/lane_475_path8_lengths.py",
                   "analysis/lane_475b_plants.py"],
         exp="EXP-470-PATH8-LENGTHS"),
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
