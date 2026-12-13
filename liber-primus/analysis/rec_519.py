"""File R28-L3's verdict in the ledger, read from committed artifacts - the gap an outside audit pointed at."""
import json
import subprocess

LED = ["python3", "analysis/map_ledger.py"]
LEDGER = "analysis/map-ledger.jsonl"


def ids():
    return {json.loads(l)["id"] for l in open(LEDGER, encoding="utf-8") if l.strip()}


EXPERIMENTS = [
    dict(id="EXP-544-R28L3-VERDICT", lane="R28-L3",
         question="The round-28 L3 sweep finished on 2026-09-08 and its pre-registration, controls, hash gate and per-item "
                  "progress were all committed, but no ledger row ever recorded a verdict. What was the verdict?",
         method="Read it from the committed artifacts without re-running a decode: analysis/round28/L3/RESULTS.md against "
                "PREREG.md's frozen bars, with the per-item best pmax from progress28.json, the plant controls from "
                "controls.json and control_e2e.json, the dictionary scale from dict_meta.json and the binary hash gate from "
                "hash_gate.json.",
         result="NULL in all 11 cells over 2 500 207 candidates in 7 828.7 s. Best pmax anywhere is 6.3148 (Graplin, "
                "r29_exact_t1c) against frozen bars of 7.3835 (pair) and 7.6342 (exact), a margin of at least 1.07, so the "
                "FLAGGED-FOR-ORACLE path never fired. The instruments passed first: five plant cells through the real stage-B "
                "path, and a 1 500-sample hash gate against a real python2.7 binary with 0 mismatches. The dictionary is "
                "1 213 552 raw strings deduplicated to 1 201 672 across three tiers.",
         verdict="negative", artifact="analysis/round28/L3/RESULTS.md"),
]

CLAIMS = [
    dict(id="K-EX-48", section="5. External keys and the string-seed class", lane="R28-L3", epistemic="bounded",
         text="The string-seed dictionary class is closed within its dictionary and its semantics: 2 500 207 candidates over "
              "11 cells, best pmax 6.3148 against frozen bars of 7.3835 and 7.6342, no oracle flags, with five plant cells "
              "firing through the real stage-B path and a 1 500-sample hash gate matching a real python2.7 binary with zero "
              "mismatches. Bounded by the dictionary (1 201 672 deduplicated strings from a raw 1 213 552) and by python2.7 "
              "string-to-state semantics.",
         detail="Recorded a season late, and that is the point of the row rather than an aside: the compute was paid on "
                "2026-09-08 and the verdict sat unwritten while AGENTS §8 asked for it in its first line, which is the "
                "failure mode where a campaign pays for a result and then cannot cite it. Nothing here is new measurement - "
                "every number is read from RESULTS.md, progress28.json, controls.json, control_e2e.json, hash_gate.json, "
                "subsumption.json and dict_meta.json, all committed in September - so the row's value is that a closed cell "
                "of the coverage matrix stops being indistinguishable from an unrun one. The bound is the dictionary: a seed "
                "string outside 1 201 672 entries remains unread by this lane.",
         evidence=["analysis/round28/L3/RESULTS.md", "analysis/round28/L3/progress28.json",
                   "analysis/round28/L3/hash_gate.json", "analysis/round28/L3/dict_meta.json",
                   "analysis/round28/L3/controls.json"], exp="EXP-544-R28L3-VERDICT"),
]


def main():
    have = ids()
    for e in EXPERIMENTS:
        if e["id"] in have:
            print("present", e["id"])
            continue
        subprocess.run(LED + ["experiment", "--id", e["id"], "--question", e["question"], "--method", e["method"],
                              "--result", e["result"], "--verdict", e["verdict"], "--artifact", e["artifact"],
                              "--lane", str(e["lane"])], check=True)
        print("recorded", e["id"])
    for c in CLAIMS:
        if c["id"] in have:
            print("present", c["id"])
            continue
        cmd = LED + ["claim", "--id", c["id"], "--section", c["section"], "--lane", str(c["lane"]),
                     "--epistemic", c["epistemic"], "--text", c["text"], "--detail", c["detail"],
                     "--experiment", c["exp"]]
        for ev in c["evidence"]:
            cmd += ["--evidence", ev]
        subprocess.run(cmd, check=True)
        print("recorded", c["id"])
    subprocess.run(LED + ["build"], check=True)
    subprocess.run(["python3", "analysis/hypothesis_register.py"], check=True)
    subprocess.run(LED + ["check"], check=True)


if __name__ == "__main__":
    main()
