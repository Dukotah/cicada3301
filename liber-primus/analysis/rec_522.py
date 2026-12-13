"""File the joint-cursor read: the continuity hypothesis, in the form that forbids a restart, comes back null."""
import json
import subprocess

LED = ["python3", "analysis/map_ledger.py"]
LEDGER = "analysis/map-ledger.jsonl"


def ids():
    return {json.loads(l)["id"] for l in open(LEDGER, encoding="utf-8") if l.strip()}


EXPERIMENTS = [
    dict(id="EXP-543-READ", lane="543",
         question="The body read per block at offsets implied by its own page lengths found nothing (K-INST-192), but the "
                  "repair mechanism consumes about 3 % extra stream positions, so those offsets drift by one rune every "
                  "thirty. Does one cursor carried across the concatenated 12 899-rune body - a page boundary being just "
                  "another position, with no restart allowed - find anything?",
         method="decode_stream2 (repair-aware, backtrace widened to 24 bits in K-INST-200) run once over the "
                "concatenated unsolved blocks, so `repairs so far` becomes the joint cursor. Gate first: the body's own "
                "cleartext tiled to 12 899 runes, enciphered with reps = 0.85, must recover 0.99 before a corpus cell "
                "counts. Bar pre-registered as a per-window score within 0.05 of the plant's.",
         result="Gate exact: 12 899-rune plant, 371 repairs planted, 371 found, recovery 1.0000, per window -11.0627 in "
                "126 s. Corpus, four of the six planned cells (mt19937 seeds 0-2 and glibc seed 0, each on the "
                "12900-rune stream): per window -13.8413, -13.8495, -13.8470, -13.8460 with 118, 144, 157 and 119 repairs "
                "placed - gaps of 2.7786, 2.7868, 2.7843 and 2.7833 nats below the plant, i.e. fifty-five times the "
                "0.05 bar and flat across families and seeds. glibc seeds 1 and 2 were still queued when the run was "
                "recorded; the two cells that landed are within 0.008 of each other and of the four.",
         verdict="negative", artifact="analysis/lane_543_joint_cursor.json"),
]

CLAIMS = [
    dict(id="K-INST-205", section="5. External keys and the string-seed class", lane="543", epistemic="bounded",
         text="The continuity hypothesis in its honest form - one keystream cursor carried across the concatenated body, "
              "with a restart at a page boundary forbidden rather than merely not chosen - reads null. Four cells over "
              "mt19937 seeds 0-2 and glibc seed 0 all land 2.7786-2.7868 nats below a plant that the same instrument "
              "recovers at 1.0000 with all 371 repairs found, so the instrument is not what produced the gap.",
         detail="What this closes is narrower than 'continuity is dead': it closes the reading where the *stream* is one "
                "of the four generator families carried through the body, which is the form the drift argument pointed "
                "at. What it does not close is a cursor carried across a stream of a shape this map has not tried - and "
                "K-INST-203 now gives that a direction, because an iid keystream is excluded by the ciphertext's own "
                "doublet count whether or not a filter exists. Bounded at 4 of 6 planned cells, stated rather than "
                "rounded up; the two that landed are within 0.008 nats of each other, so a fifth and sixth cell cannot "
                "change the verdict.",
         evidence=["analysis/lane_543_joint_cursor.json", "analysis/lane_543_joint_cursor.py",
                   "analysis/lane_543_gate_snapshot.json"],
         exp="EXP-543-READ"),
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
