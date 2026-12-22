"""Round 51: collect the lane ledger rows, normalise them to the LEDGER schema, merge into LEDGER.json.

    python -X utf8 ledger_rows.py
"""
import json
import os

HERE = os.path.dirname(os.path.abspath(__file__))
LP = os.path.abspath(os.path.join(HERE, "..", ".."))
R = "liber-primus/analysis/round51/"
DATE = "2026-12-22"
LANES = ["D1-m3l-decoder", "I1-lettercount-instruments", "T1-t7-leak", "S1-sidechannel-resume", "R1-redteam"]
VOCAB = {"eliminated", "negative", "inconclusive", "never-run", "partially-run", "parked-with-cause", "open",
         "superseded", "in-flight", "measured", "audit"}


def load(lane):
    d = json.load(open(os.path.join(HERE, lane, "ledger_row.json"), encoding="utf-8"))
    return d if isinstance(d, list) else [d]


def fix(p, lane):
    return p if p.startswith("liber-primus/") else R + lane + "/" + p.lstrip("./")


def norm(r, lane):
    r = dict(r)
    if "files" in r and "evidence" not in r:
        r["evidence"] = r.pop("files")
    else:
        r.pop("files", None)
    ev = r.get("evidence")
    if isinstance(ev, str):
        ev = [ev]
    r["evidence"] = [fix(e, lane) for e in (ev or [])] or [R + lane + "/RESULTS.md"]
    r.setdefault("date", DATE)
    r.setdefault("round", "51/" + lane)
    r.setdefault("lane", "round51/" + lane)
    r.setdefault("reproduce", "cd " + R + lane + "; see RESULTS.md (Reproduce section)")
    assert r["status"] in VOCAB, (r["id"], r["status"])
    if r["status"] == "negative":
        assert r.get("positive_control") == "passed", r["id"]
    return r


def rows():
    out = []
    for lane in LANES:
        out += [norm(r, lane) for r in load(lane)]
    return out


def main():
    rs = rows()
    json.dump(rs, open(os.path.join(HERE, "ledger_rows.json"), "w", encoding="utf-8"), indent=1, ensure_ascii=False)
    lp = os.path.join(LP, "LEDGER.json")
    L = json.load(open(lp, encoding="utf-8"))
    ids = {r["id"] for r in rs}
    L["entries"] = [e for e in L["entries"] if e["id"] not in ids] + rs
    by = {}
    for e in L["entries"]:
        by[e["status"]] = by.get(e["status"], 0) + 1
    L["counts"] = {"total": len(L["entries"]), "by_status": by}
    with open(lp, "w", encoding="utf-8", newline="\n") as f:
        json.dump(L, f, indent=1, ensure_ascii=False)
        f.write("\n")
    print("ledger rows:", len(rs), "total", len(L["entries"]))


if __name__ == "__main__":
    main()
