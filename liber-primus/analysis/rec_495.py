"""Record the generator grid's interim state honestly, with its coverage and how it resumes."""
import json
import subprocess
import sys

LED = ["python3", "analysis/map_ledger.py"]
LEDGER = "analysis/map-ledger.jsonl"


def ids():
    return {json.loads(l)["id"] for l in open(LEDGER, encoding="utf-8") if l.strip()}


EXPERIMENTS = [
    dict(id="EXP-536-GENERATOR-GRID", lane="520",
         question="Does any generator family, raw or redrawn, read an unsolved block at 1000 seeds a page?",
         method="Every unsolved block decoded with the exact stream repair decoder against a stream from each family at "
                "each of 1000 seeds, both signs of construction unchanged, with each page carrying its own plant "
                "reference - a length-matched encipherment of the book's cleartext under a real family stream and the "
                "repair rule, read back through the same pipeline.",
         result="410 of 606 cells at the time of writing: glibc, MT19937 and CPython 2.7 complete over 54 pages in both "
                "raw and redrawn variants, java complete raw and 30 pages redrawn, drand48 only started.  No cell comes "
                "within 1.99 nats of its own page's plant: gaps run 1.990 to 2.678, median 2.328.  Plants recovered at "
                "0.9587 to 1.0000 depending on page length.",
         verdict="negative", artifact="analysis/lane_520_families.json"),
]

CLAIMS = [
    dict(id="K-INST-163", section="3. Instruments and their limits", lane="520", epistemic="bounded",
         text="No generator family reads the corpus raw or redrawn: across 410 of 606 page-family-variant cells at 1000 "
              "seeds each - glibc, MT19937 and CPython 2.7 complete over 54 blocks in both variants, java complete raw "
              "and 30 blocks redrawn - the closest any cell comes to its own page's plant is 1.990 nats per window, with "
              "the median gap 2.328 and plants recovering at 0.9587 to 1.0000.",
         detail="Bounded on purpose and not established: the grid is 410 of 606 cells, drand48 and the ANSI LCG are "
                "barely started, java redrawn is 30 of 54, and the run was stopped rather than finished because it was "
                "competing with the corpus reads for the same sixteen cores.  It resumes exactly where it stopped - "
                "'python3 analysis/lane_520_families.py scan 1000 12 glibc,mt19937,py27,java,drand48,ansi raw,redraw' "
                "skips every tag already in analysis/lane_520_families.json.  The numbers that make the negative readable "
                "are in the same record: a fixed bar would be wrong here, because each page's plant is its own reference "
                "and a page whose plant reads 0.9587 has slightly less power than one whose plant reads 1.0 - which is "
                "why the gaps, not the raw scores, are the comparable quantity.",
         evidence=["analysis/lane_520_families.py", "analysis/lane_520_families.json"],
         exp="EXP-536-GENERATOR-GRID"),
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
