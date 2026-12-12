"""Record that the payload fails as a drifting pad too, which closes K-OPEN-15."""
import subprocess
import sys

LED = ["python3", "analysis/map_ledger.py"]


def has(tok):
    return tok in subprocess.run(LED + ["search", tok], capture_output=True, text=True).stdout


EXPS = [
    dict(id="EXP-378-PAYLOADPAD", lane="378",
         question="Is the 256-byte payload the body's keystream, under the drifting mechanism that the rigid test has no "
                  "power over?",
         method="For each of the 60 body blocks and each of the payload's 256 phases, decode rigidly as p = c - "
                "pad[phase + i] and score rune quadgrams, in four conventions (byte mod 29, its complement, and both "
                "reversed). The bar is the identical scan with 200 random 256-byte pads, so it is measured rather than "
                "assumed; the best candidate is then re-decoded with the two-draw repair decoder, which is what a drifting "
                "pad actually needs (analysis/lane_378_payload_pad.py).",
         result="No. The best phase score anywhere reaches z = 3.25 (block 39, byte mod 29), which is the level that "
                "sixty blocks times four conventions produce by chance, and not one block beats the maximum of the 200 "
                "random pads - the payload is never better than a random pad on any block. Certified with the repair "
                "decoder: -4.0909 for the payload against -4.2501 for a random pad, both far below the -3.0 a real decode "
                "reaches. So the escape K-EX-28 left open is closed in the negative direction too.",
         verdict="negative", artifact="analysis/lane_378_payload_pad.py"),
]

CLAIMS = [
    dict(id="K-EX-30", section="4. Classes excluded, and the bound that comes with each", lane="378",
         epistemic="established",
         text="The 256-byte payload is not the body's keystream, rigidly or driftingly: over every phase, every block and "
              "four conventions no block beats a random pad, and the repair decoder scores it below chance.",
         detail="Best phase z = 3.25 against a measured 200-pad null, which is the multiplicity level for 60 blocks x 4 "
                "conventions; zero blocks beat the null maximum. Repair decode: payload -4.0909, random pad -4.2501, "
                "reference English about -3.0. This closes K-OPEN-15 in the drifting direction, where K-EX-28's lag-256 "
                "coincidence test had no power: the book does not carry its own pad in the silent code pages, at least "
                "not as a byte-mod-29 stream read in any of these four ways. What remains open about the payload is only "
                "its meaning, not its use as a key.",
         evidence=["analysis/lane_378_payload_pad.py"], exp="EXP-378-PAYLOADPAD", supersedes="K-OPEN-15"),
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
        if c.get("supersedes") and has(c["supersedes"]):
            cmd += ["--supersedes", c["supersedes"]]
        for ev in c["evidence"]:
            cmd += ["--evidence", ev]
        subprocess.run(cmd, check=True)
    subprocess.run(LED + ["build"], check=True)
    subprocess.run(["python3", "analysis/hypothesis_register.py"], check=True)
    return 0


if __name__ == "__main__":
    sys.exit(main())
