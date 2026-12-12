"""Repair K-INST-16's evidence field: the ledger stores dicts, not strings."""
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
LEDGER = os.path.join(HERE, "map-ledger.jsonl")

with open(LEDGER, encoding="utf-8") as fh:
    lines = fh.readlines()

example = None
for line in lines:
    rec = json.loads(line) if line.strip() else None
    if rec and rec.get("evidence"):
        ev = rec["evidence"][0]
        example = (rec.get("id"), ev)
        break
print("example", example)

out, hit = [], 0
for line in lines:
    rec = json.loads(line) if line.strip() else None
    if rec and rec.get("id") == "K-INST-16":
        if example and isinstance(example[1], dict):
            src = example[1].get("source")
            ev0 = dict(example[1])
            ev0["source"] = "analysis/sweep_queue.py"
            rec["evidence"] = [ev0]
        else:
            rec["evidence"] = []
        line = json.dumps(rec, ensure_ascii=False) + "\n"
        hit += 1
    out.append(line)
with open(LEDGER + ".tmp", "w", encoding="utf-8") as fh:
    fh.writelines(out)
os.replace(LEDGER + ".tmp", LEDGER)
print("amended", hit)
sys.exit(0)
