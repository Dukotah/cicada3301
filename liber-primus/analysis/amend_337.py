"""K-INST-16 must not carry a live checkpoint as evidence: it changes on every chunk by design."""
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
LEDGER = os.path.join(HERE, "map-ledger.jsonl")

with open(LEDGER, encoding="utf-8") as fh:
    lines = fh.readlines()
out, hit = [], 0
for line in lines:
    rec = json.loads(line) if line.strip() else None
    if rec and rec.get("id") == "K-INST-16":
        rec["evidence"] = ["analysis/sweep_queue.py"]
        rec["detail"] = rec.get("detail", "") + (" Evidence is the driver only: the checkpoints it writes "
                                                 "(analysis/gl_vdelete.json, analysis/tex_vdelete_era.json) change "
                                                 "on every chunk by design and cannot be pinned to a hash.")
        line = json.dumps(rec, ensure_ascii=False) + "\n"
        hit += 1
    out.append(line)
with open(LEDGER + ".tmp", "w", encoding="utf-8") as fh:
    fh.writelines(out)
os.replace(LEDGER + ".tmp", LEDGER)
print("amended", hit)
sys.exit(0)
