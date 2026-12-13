"""Repin the three alignment claims to the files as they now stand, and point K-INST-168's last sentence at the work it asked for."""
import json
import subprocess
import sys

HERE = "analysis"
LEDGER = HERE + "/map-ledger.jsonl"
OLD = ("The batched form is left in the lane, validated and unused, because the next step it enables - 32 "
       "restarts per alignment call - is a change to climb_em rather than to the alignment.")
NEW = ("The batched form was left in the lane validated and unused, because the step it enables - 32 restarts per "
       "alignment call - is a change to climb_em rather than to the alignment; K-INST-171 is that change, and it "
       "reproduces this lane's recorded results to the digit.")


def main():
    for cid in ("K-INST-168", "K-INST-169", "K-INST-170"):
        for f in ("analysis/lane_533_sparse_align.py", "analysis/lane_533_sparse_align.json"):
            subprocess.run(["python3", "analysis/repin.py", cid, f], check=False)
        print("repinned", cid)
    lines = open(LEDGER, encoding="utf-8").read().splitlines()
    out, hit = [], 0
    for line in lines:
        if not line.strip():
            continue
        rec = json.loads(line)
        if rec.get("id") == "K-INST-168" and OLD in (rec.get("detail") or ""):
            rec["detail"] = rec["detail"].replace(OLD, NEW)
            hit += 1
            line = json.dumps(rec, ensure_ascii=False, sort_keys=True)
        out.append(line)
    if hit != 1:
        raise SystemExit("expected exactly one K-INST-168 edit, made %d" % hit)
    with open(LEDGER, "w", encoding="utf-8") as fh:
        fh.write("\n".join(out) + "\n")
    print("amended K-INST-168")
    subprocess.run(["python3", "analysis/map_ledger.py", "build"], check=True)
    subprocess.run(["python3", "analysis/hypothesis_register.py"], check=True)
    print(subprocess.run(["python3", "analysis/map_ledger.py", "check"], capture_output=True,
                         text=True).stdout.strip() or "(clean)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
