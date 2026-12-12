"""Record lane 340: the six-rune wall was the pooled screen, not the enumeration - and it is being walked.

K-OPEN-20 put six-rune keys out of reach at about 31 hours per page.  That number came from lane 326's
coarse screen, which pooled twenty windows from several pages at six phase shifts; it measured the pooling,
not the enumeration.  The per-page prefix screen of lanes 318/319 costs a fixed handful of element-operations
per key, and this lane timed it before pointing it at the corpus.
"""
import json
import os
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
LEDGER = os.path.join(HERE, "map-ledger.jsonl")
LED = ["python3", "analysis/map_ledger.py"]


def has(tok):
    return tok in subprocess.run(LED + ["search", tok], capture_output=True, text=True).stdout


EXPS = [
    dict(id="EXP-340-RATE", lane="340",
         question="What does enumerating all 594 823 381 six-rune keys actually cost under the per-page prefix "
                  "screen, as opposed to the pooled screen of lane 326?",
         method="One million three hundred thousand keys were timed through lane 340's screen on a real page "
                "(prefix 100 runes, windows of 25, two constant shifts, keep 300), and then the sharded run was read "
                "from its own logs to get the rate under contention (analysis/probe_340_rate.py, "
                "analysis/lane_340_six_keys.py).",
         result="387 732 keys/s single-core, which is 25.6 minutes for one page's full key space of 594 823 381 and "
                "24.7 hours for the fifty-eight unsolved pages. Under seven shards the per-shard rate is 213 000 to "
                "223 000 keys/s and the whole corpus is about six hours. The wall recorded in K-OPEN-20 was therefore "
                "a property of the pooled screen, not of the enumeration.",
         verdict="pass", artifact="analysis/lane_340_six_keys.py"),
]

CLAIMS = [
    dict(id="K-INST-17", section="instruments, bars and calibration", lane="340", epistemic="established",
         text="Six-rune keys are affordable: the per-page prefix screen runs at 387 732 keys a second single-core, so "
              "one page's 594 823 381 keys cost 25.6 minutes and the corpus 24.7 hours, or about six under seven "
              "shards. K-OPEN-20's 31 hours per page was the pooled screen of lane 326 measuring pooling, not "
              "enumeration.",
         detail="EXP-340-RATE. Measured twice: the probe on one page, then the running shards read from their logs "
                "(213 000-223 000 keys/s each under contention). The gate is not assumed: lane 340 runs the same "
                "enumeration over a page generated from a known six-rune key and reports the rank of that key, and the "
                "corpus half is reported as without power if the screen does not keep it - the mistake lane 319 was "
                "written to avoid. Memory stays under a hundred megabytes per shard at batches of 216 000 keys, which "
                "matters on this machine's 7 GB.",
         evidence=["analysis/lane_340_six_keys.py"],
         exp="EXP-340-RATE"),
]

AMEND = (" Superseded in part by K-INST-17: the 31 hours per page it quotes were lane 326's pooled screen, which "
         "measured pooling rather than enumeration. The per-page prefix screen costs 25.6 minutes for one page's "
         "594 823 381 keys and about six hours for the corpus under seven shards (EXP-340-RATE), and lane 340 is "
         "walking the space now. This entry stays open because its result is not yet in.")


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
    with open(LEDGER, encoding="utf-8") as fh:
        lines = fh.readlines()
    out, hit = [], 0
    for line in lines:
        rec = json.loads(line) if line.strip() else None
        if rec and rec.get("id") == "K-OPEN-20":
            rec["detail"] = rec.get("detail", "").split(" Superseded in part by K-INST-17")[0] + AMEND
            line = json.dumps(rec, ensure_ascii=False) + "\n"
            hit += 1
        out.append(line)
    with open(LEDGER + ".tmp", "w", encoding="utf-8") as fh:
        fh.writelines(out)
    os.replace(LEDGER + ".tmp", LEDGER)
    print("amended", hit)
    subprocess.run(LED + ["build"], check=True)
    subprocess.run(["python3", "analysis/hypothesis_register.py"], check=True)
    return 0


if __name__ == "__main__":
    sys.exit(main())
