"""Point K-INST-52 at a frozen snapshot of the page table, since the live table is rewritten as the sweep advances."""
import hashlib
import json
import os
import sys

ROOT = "/mnt/c/Users/Admin/.vibe/scratch/be5a1e5c-82de-4162-b54e-4323cdf2c74a/repo/liber-primus"
PATH = os.path.join(ROOT, "analysis/map-ledger.jsonl")
OLD = "analysis/lane_422_page_table.json"
NEW = "analysis/lane_422_page_table_snapshot.json"


def sha(path):
    h = hashlib.sha256()
    with open(os.path.join(ROOT, path), "rb") as f:
        for chunk in iter(lambda: f.read(1 << 16), b""):
            h.update(chunk)
    return h.hexdigest()


def main():
    newsha = sha(NEW)
    rows, changed = [], 0
    for line in open(PATH):
        line = line.strip()
        if not line:
            continue
        d = json.loads(line)
        if d.get("id") == "K-INST-52":
            out = []
            for e in d.get("evidence") or []:
                if isinstance(e, dict) and e.get("source") == OLD:
                    e = dict(e, source=NEW, sha256=newsha)
                    changed += 1
                out.append(e)
            d["evidence"] = out
        if d.get("id") == "EXP-422-CALIBRATION":
            d["artifact"] = NEW
        rows.append(json.dumps(d, ensure_ascii=False))
    open(PATH, "w").write("\n".join(rows) + "\n")
    print("rewrote %d evidence entr(ies) to %s (%s)" % (changed, NEW, newsha[:12]))
    return 0


if __name__ == "__main__":
    sys.exit(main())
