"""Point K-INST-55 at a frozen snapshot of the monitor, since the live artifact is rewritten as pages finish.

The claim cites the extremal scale as measured on the blocks finished when it was recorded; the monitor itself is re-run every
turn, so citing the live file would flag drift forever.  The evidence becomes a dated copy, with its own hash, and the live
file stays what it is - a running table.
"""
import hashlib
import json
import os
import sys

ROOT = "/mnt/c/Users/Admin/.vibe/scratch/be5a1e5c-82de-4162-b54e-4323cdf2c74a/repo/liber-primus"
PATH = os.path.join(ROOT, "analysis/map-ledger.jsonl")
OLD = "analysis/lane_426_extremal.json"
NEW = "analysis/lane_426_extremal_7pages.json"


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
        if d.get("id") == "K-INST-55":
            ev = d.get("evidence") or []
            out = []
            for e in ev:
                if isinstance(e, dict) and e.get("source") == OLD:
                    e = dict(e, source=NEW, sha256=newsha)
                    changed += 1
                elif isinstance(e, str) and e == OLD:
                    e = NEW
                    changed += 1
                out.append(e)
            d["evidence"] = out
        rows.append(json.dumps(d, ensure_ascii=False))
    open(PATH, "w").write("\n".join(rows) + "\n")
    print("rewrote %d evidence entr(ies) to %s (%s)" % (changed, NEW, newsha[:12]))
    return 0


if __name__ == "__main__":
    sys.exit(main())
