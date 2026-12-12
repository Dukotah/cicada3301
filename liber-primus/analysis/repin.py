"""Re-pin a claim's evidence after the file legitimately changed: repin.py <claim-id> <path> [<path> ...]"""
import hashlib
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
LP = os.path.dirname(HERE)
LEDGER = os.path.join(HERE, "map-ledger.jsonl")

cid = sys.argv[1]
paths = sys.argv[2:]
shas = {}
for p in paths:
    full = os.path.join(LP, p)
    shas[p] = hashlib.sha256(open(full, "rb").read()).hexdigest()

with open(LEDGER, encoding="utf-8") as fh:
    lines = fh.readlines()
out, hit = [], 0
for line in lines:
    rec = json.loads(line) if line.strip() else None
    if rec and rec.get("id") == cid:
        for ev in rec.get("evidence") or []:
            src = ev.get("source")
            if src in shas:
                ev["sha256"] = shas[src]
                hit += 1
        line = json.dumps(rec, ensure_ascii=False) + "\n"
    out.append(line)
with open(LEDGER + ".tmp", "w", encoding="utf-8") as fh:
    fh.writelines(out)
os.replace(LEDGER + ".tmp", LEDGER)
print("re-pinned", hit, "entries for", cid)
