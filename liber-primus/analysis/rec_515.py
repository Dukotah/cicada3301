"""Record the two self-checks this turn needed, and the joint-cursor gate that failed on the real length."""
import json
import subprocess

LED = ["python3", "analysis/map_ledger.py"]
LEDGER = "analysis/map-ledger.jsonl"


def ids():
    return {json.loads(l)["id"] for l in open(LEDGER, encoding="utf-8") if l.strip()}


EXPERIMENTS = [
    dict(id="EXP-543-GATE", lane="543",
         question="Before reading the body with a single cursor: does this map's exact repair decoder stay exact at body "
                  "length, where a plant carries hundreds of repairs to place?",
         method="Tile the map's cleartext to 12 899 runes, encipher it with the mt19937 stream at repair probability 0.85 and "
                "decode it with decode_stream2, the instrument that is exact at 120-400 runes, keeping its default repair "
                "window.",
         result="the instrument is not exact at this length: 371 repairs planted, 116 found, recovery 0.3386, per-window "
                "-11.0627 in 154 s. A first attempt appeared to pass at 1.0000 but had silently gated a 1 096-rune text, "
                "because the map's cleartext is only about that long and the lane assumed it was as long as the body.",
         verdict="fail", artifact="analysis/lane_543_joint_cursor.json"),
]

CLAIMS = [
    dict(id="K-INST-197", section="3. Instruments and their limits", lane="543", epistemic="established",
         text="Two lanes this turn printed counts that were not the counts they ran on, and both were caught by checking a "
              "number against what it claimed rather than by any test. (i) The joint-cursor gate printed 'body 12899, "
              "recovery 1.0000' while gating a 1 096-rune plant, because this map's cleartext source is about that long and "
              "was silently truncated. (ii) The catalogue read announced '89 seeds' and finished in seconds because its seed "
              "list filtered on one seed kind and skipped 34 of the 89 without saying so.",
         detail="Recorded because it is the cheapest class of defect in this campaign and the most expensive to inherit: "
                "every number downstream of a wrong dimension is wrong in a way that looks like a result. The rule it buys "
                "is that a lane asserts its own dimensions - plant length equal to the length it claims, seeds actually read "
                "equal to the seeds announced, cells written equal to seeds x pages x variants - and fails loudly otherwise. "
                "Note what caught them: a gate that finished in 154 s where 1 s was expected, and a run that announced "
                "thousands of cells and returned in seconds. Runtime is a check.",
         evidence=["analysis/lane_543_joint_cursor.py", "analysis/lane_541_seed_catalogue.py"], exp="EXP-543-GATE"),
    dict(id="K-INST-198", section="3. Instruments and their limits", lane="543", epistemic="established",
         text="The joint-cursor continuity decode is void at body length with this map's decoder: a 12 899-rune plant carrying "
              "371 planted repairs decodes to 0.3386 recovery with only 116 repairs found, where the same instrument is exact "
              "at 120-400 runes. So the one form of the continuity hypothesis that forbids a restart inside the search cannot "
              "be read as a negative - it has no power until the decoder tracks hundreds of repairs instead of tens.",
         detail="This changes what row 1 is. It is no longer 'one DP pass, expensive but doable'; it is a decoder question "
                "first: the repair count is global state, so a single misplacement near the start shifts every later position, "
                "and the number of near-equal paths grows with the repair count. Three routes are cheap to try and are named "
                "here so the next session does not re-derive them - a windowed decode that carries the found repair count "
                "across page boundaries and re-checks each join, a beam over (position, repairs) with a reserved-backtrack "
                "budget, and the vendored C9 reader's backstep beam, which already carries a cursor through a whole page. The "
                "honest summary is that continuity is now unread for a mechanical reason rather than an evidentiary one.",
         evidence=["analysis/lane_543_joint_cursor.py", "analysis/lane_543_joint_cursor.json"], exp="EXP-543-GATE"),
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
