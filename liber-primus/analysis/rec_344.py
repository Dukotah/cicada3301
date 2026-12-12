"""Record the wedge: a dead GPU lane returns zeros, and the run's own bar calls them a candidate."""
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
    dict(id="EXP-344-WEDGE", lane="344",
         question="What does a GPU lane that has silently died do to the sweep's own bookkeeping, and how is a real "
                  "candidate told apart from it?",
         method="The glibc sweep was watched the way K-INST-14 says to watch it - log and checkpoint mtime, then "
                "nvidia-smi - and the checkpoint of the chunk that ended the stall was read and repaired "
                "(analysis/repair_gl_ckpt.py), then the queue was restarted with a stall watchdog and a sanitiser.",
         result="The dying lane did not stop: it wrote one more chunk whose scores are all zero. That chunk's best is "
                "0.0000 at seed 80 772 608, its all-cells null sd is 0.2518 against the 0.0167 every healthy chunk gives, "
                "and 41 494 of its cells sit above z = 6 where a healthy chunk gives twenty-two. Since the run's own "
                "rule is 'stop when best beats the bar', it reported ABOVE BAR - a false candidate produced by a dead "
                "GPU rather than by the book. The checkpoint was rolled back one chunk to seed 80 683 008, best restored "
                "to -3.4634 at seed 67 687 085, the false flag dropped and the bar recomputed to -3.4279; on restart the "
                "lane runs at 100 per cent GPU with the healthy null restored.",
         verdict="negative", artifact="analysis/repair_gl_ckpt.py"),
]

CLAIMS = [
    dict(id="K-INST-19", section="instruments, bars and calibration", lane="344", epistemic="established",
         text="A wedged GPU lane returns all-zero scores rather than stopping, and a sweep that stops on 'best beats the "
              "bar' then reports a candidate. The signature is unmistakable and must be checked before any flag is "
              "believed: best exactly 0.0000, the all-cells null sd up from 0.0167 to 0.2518, and thousands of cells "
              "above z = 6 where a healthy chunk has about twenty-two. A decode of this book scores -2.7 to -3.05, so an "
              "absolute floor at -2.0 separates a broken chunk from a discovery.",
         detail="EXP-344-WEDGE, on the glibc deletion-class sweep at seed 80 814 080: log mtime twenty-two minutes "
                "stale and nvidia-smi at 0 per cent while the process stayed alive, then one chunk of zeros. The queue "
                "now carries both guards - a stall watchdog that restarts from the checkpoint when `next` has not moved "
                "for fifteen minutes, and a sanitiser that rolls the checkpoint back a chunk and restores the healthy "
                "null when `best` appears above the absolute floor (K-INST-16). The counters from the poisoned chunk "
                "remain inflated in the file because the running process owns them; the decision values, best and bar, "
                "are the ones that matter and they were restored.",
         evidence=["analysis/repair_gl_ckpt.py", "analysis/sweep_queue.py"],
         exp="EXP-344-WEDGE"),
]

AMEND = (" It now also carries the two guards the wedge taught (K-INST-19): a stall watchdog that restarts from the "
         "checkpoint when `next` stops moving for fifteen minutes, and a sanitiser that rolls back a chunk whose `best` "
         "appears above the absolute floor of -2.0, because a dead GPU returns zeros and the bar logic would otherwise "
         "call them a candidate.")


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
        if rec and rec.get("id") == "K-INST-16":
            rec["detail"] = rec.get("detail", "").split(" It now also carries the two guards")[0] + AMEND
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
