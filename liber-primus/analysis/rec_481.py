"""Record the family audit and the measured power of the reopened branch's instrument, before the scan lands."""
import json
import subprocess
import sys

LED = ["python3", "analysis/map_ledger.py"]
LEDGER = "analysis/map-ledger.jsonl"


def ids():
    return {json.loads(l)["id"] for l in open(LEDGER, encoding="utf-8") if l.strip()}


EXPERIMENTS = [
    dict(id="EXP-524-FAMILY-FIDELITY", lane="520b",
         question="Are the six generator families of the reopened branch actually the real generators?",
         method="Compare each family's stream with an authority that is not this code: libc's random() and drand48 via "
                "ctypes, the published first output of MT19937's init_genrand(1), CPython's own C random module for the "
                "2.7 integer-seeding path, the repository's independent Java LCG in analysis/seed_sweep/ref.py, and "
                "arithmetic for the ANSI LCG.  Plus a seed-sensitivity check that two seeds give different streams.",
         result="6 of 6 reproduce their authority after one fix: the 2.7 family's init_by_array set only mt[0] of the "
                "seed-19650218 state instead of running init_genrand first, so its stream was not CPython's at all "
                "(first float 0.9735 against 0.1344); with init_genrand in place the twelve-rune prefix matches exactly. "
                "glibc matches libc random() rune for rune at seed 1, drand48 matches libc, MT19937 matches 1791095845, "
                "java matches the repo reference, ANSI matches the LCG's own arithmetic, and all six move with the seed.",
         verdict="pass", artifact="analysis/lane_520b_familycheck.json"),
    dict(id="EXP-525-STREAM-POWER", lane="520",
         question="What does the stream instrument read on a genuine encipherment, and what on a wrong seed?",
         method="Plant: the book's own cleartext enciphered with a real family stream and the repair rule, decoded with "
                "the same stream - at 120 and 240 runes.  Null: the same decode on two unsolved pages (262 and 266 "
                "runes) over 200 wrong seeds each, for glibc and MT19937, scored as quadgram log-probability per window.",
         result="plants recover 1.0000 and read -11.3755 (L120) and -11.3676 (L240) per window; the wrong-seed null "
                "reads median -13.88 with a maximum of -13.75 over 200 seeds.  A separation of about 2.4 nats per "
                "window between a hit and the best of 200 wrong seeds, at 0.07 s per seed per page.",
         verdict="pass", artifact="analysis/lane_520_families.json"),
]

CLAIMS = [
    dict(id="K-INST-149", section="3. Instruments and their limits", lane="520b", epistemic="established",
         text="All six generator families of the reopened branch are the real generators, verified against authorities "
              "outside this code: glibc's random() and drand48 against libc through ctypes, MT19937 against the "
              "published init_genrand(1) output 1791095845, Java against the repository's independent LCG, the ANSI LCG "
              "against its own arithmetic, and CPython 2.7's integer seeding against CPython's C random module.  The 2.7 "
              "family was wrong until this check: its init_by_array set only mt[0] of the 19650218 state and inherited "
              "the rest, so its stream was not CPython's.",
         detail="This is the audit the branch needed before any negative can be read from it, and the failure mode it "
                "guards is the one that already happened once in this map - keyskip with power 0.000 closed the glibc "
                "family and the closure had to be withdrawn.  A family that is not the real generator can be scanned "
                "for a year and says nothing about the cipher.  The cost of the audit was one library call per family "
                "and one published constant; the py27 defect would never have shown up in a score, because a wrong "
                "stream looks exactly like the right one - a wrong-seed null.",
         evidence=["analysis/lane_520b_familycheck.py", "analysis/lane_520b_familycheck.json",
                   "analysis/lane_520_families.py"],
         exp="EXP-524-FAMILY-FIDELITY"),
    dict(id="K-INST-150", section="3. Instruments and their limits", lane="520", epistemic="established",
         text="The reopened generator branch now has an instrument with measured power: a genuine encipherment (the "
              "book's cleartext, a real family stream, the repair rule) decodes at recovery 1.0000 and reads -11.37 "
              "quadgram log-probability per window, while two unsolved pages over 200 wrong seeds read -13.88 at the "
              "median and -13.75 at their maximum.  A hit must therefore reach its own page's plant within 0.05 nats, "
              "which is a bar 2.4 nats above the best of 200 wrong seeds, at 0.07 s per seed per page.",
         detail="Measured rather than asserted because the whole reopened branch rests on it: K-EX-18's exclusion of "
                "plaintext-independent keystreams is withdrawn (K-OPEN-18), the repair mechanism explains the doublet "
                "deficit, and lane 519b supplies the decoder that inverts the mechanism exactly (K-INST-147) - so the "
                "only thing missing was a number saying what a hit looks like on this instrument as opposed to what a "
                "miss looks like.  The pre-registration also fixes the reads that would weaken a negative: each page "
                "carries its own plant reference, so a page whose plant fails voids that page rather than the family.",
         evidence=["analysis/lane_520_families.py", "analysis/lane_520_families.json"],
         exp="EXP-525-STREAM-POWER"),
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
