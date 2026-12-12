"""Pin K-INST-16's evidence to the real sha256 of the queue driver."""
import hashlib
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
LP = os.path.dirname(HERE)
LEDGER = os.path.join(HERE, "map-ledger.jsonl")
target = os.path.join(LP, "analysis", "sweep_queue.py")
sha = hashlib.sha256(open(target, "rb").read()).hexdigest()
print("sha256", sha)

with open(LEDGER, encoding="utf-8") as fh:
    lines = fh.readlines()
out, hit = [], 0
for line in lines:
    rec = json.loads(line) if line.strip() else None
    if rec and rec.get("id") == "K-INST-16":
        ev = rec["evidence"][0]
        ev["sha256"] = sha
        if "strength" not in ev:
            ev["strength"] = "the driver, which is stable; its checkpoints are not"
        rec["evidence"] = [ev]
        line = json.dumps(rec, ensure_ascii=False) + "\n"
        hit += 1
    out.append(line)
with open(LEDGER + ".tmp", "w", encoding="utf-8") as fh:
    fh.writelines(out)
os.replace(LEDGER + ".tmp", LEDGER)
print("amended", hit)
sys.exit(0)
