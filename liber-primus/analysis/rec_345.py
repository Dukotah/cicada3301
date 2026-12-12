"""Record the six-rune control's full-enumeration result, and the shared-output bug the sharding exposed."""
import subprocess
import sys

LED = ["python3", "analysis/map_ledger.py"]


def has(tok):
    return tok in subprocess.run(LED + ["search", tok], capture_output=True, text=True).stdout


EXPS = [
    dict(id="EXP-345-SIXCONTROL", lane="345",
         question="Does the full enumeration of all 594 823 381 six-rune keys, not just a probe of it, recover a page "
                  "generated from a known six-rune key?",
         method="The control run of lane 340 - the same batches, the same prefix screen, the same keep of 300 and the same "
                "two-draw decode - was pointed at a page of the corpus's own length enciphered with a known six-rune key "
                "at the block's own repair rate, and run to the end of the key space (analysis/lane_340_six_keys.py "
                "--control).",
         result="Recovered at rank 1 of 594 823 381, with 0.921 of the plaintext back and a score of -3.0214; the decode "
                "reads SOMEWISDOMTHEPRIMESARETHERSEDTHETOTIENTFUNCTIANISSACREDALLTHNGSSHO - the AN END page's own words, "
                "including the transcription's Y-loss spellings. So the enumeration a page at a time is not a screen with "
                "an unproven tail: it finds what it is supposed to find even though the ciphertext carries 2.6 per cent "
                "repairs.",
         verdict="pass", artifact="analysis/lane_340_six_keys.py"),
]

CLAIMS = [
    dict(id="K-INST-20", section="instruments, bars and calibration", lane="345", epistemic="established",
         text="Seven shards of a page enumeration were writing one result file, so each overwrote the others and the run "
              "would have kept only the last shard's pages. A sharded run must write per-shard files and merge afterwards; "
              "the loss is silent by construction, because every process believes it owns the file.",
         detail="Found while checking lane 340's outputs, before any page had completed, so the cost was about an hour of "
                "wall-clock and no results: lane_340_six_keys.py took one module-level path and all seven shards plus the "
                "control dumped their whole state to it on every page. The fix is a per-shard path "
                "(lane_340_six_keys_shard<N>.json) and the rule is recorded as an instrument fact rather than a note, "
                "because the failure mode is invisible in the logs - each shard's own state is correct in memory, and the "
                "file simply ends up holding whichever wrote last.",
         evidence=["analysis/lane_340_six_keys.py"],
         exp="EXP-345-SIXCONTROL"),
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
        for ev in c["evidence"]:
            cmd += ["--evidence", ev]
        subprocess.run(cmd, check=True)
    subprocess.run(LED + ["build"], check=True)
    subprocess.run(["python3", "analysis/hypothesis_register.py"], check=True)
    return 0


if __name__ == "__main__":
    sys.exit(main())
