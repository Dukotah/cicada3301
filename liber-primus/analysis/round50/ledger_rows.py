"""Round 50: collect the lane ledger rows, normalise them to the LEDGER schema, add the L2 row, merge into LEDGER.json.

    python ledger_rows.py
"""
import json
import os

HERE = os.path.dirname(os.path.abspath(__file__))
LP = os.path.abspath(os.path.join(HERE, "..", ".."))
R = "liber-primus/analysis/round50/"
DATE = "2026-12-21"


def load(lane):
    d = json.load(open(os.path.join(HERE, lane, "ledger_row.json"), encoding="utf-8"))
    return d if isinstance(d, list) else [d]


def norm(r, lane):
    r = dict(r)
    if "files" in r and "evidence" not in r:
        r["evidence"] = [R + lane + "/" + f if not f.startswith("liber-primus/") else f for f in r.pop("files")]
    ev = r.get("evidence")
    if isinstance(ev, str):
        ev = [ev]
    ev = [e if e.startswith("liber-primus/") else R + lane + "/" + e for e in (ev or [])]
    r["evidence"] = ev or [R + lane + "/RESULTS.md"]
    r.setdefault("date", DATE)
    r.setdefault("round", "50/" + lane)
    r.setdefault("lane", "round50/" + lane)
    return r


def l2_row():
    L2 = R + "L2-coldread/"
    return dict(
        id="R50-L2-COLDREAD", round="50/L2-coldread", lane="round50/L2-coldread", date=DATE, status="measured",
        threshold_fixed_in_advance=True,
        hypothesis="Anchor-free read (no repo prose consulted): what does the raw transcription say about the encipherment, and do key reuse at structural restarts, simple doublet-producing mechanisms, or Cicada-style mathematical keystreams explain or decode LP2?",
        threshold="PREREG.md (written before real-text tests): reuse at restarts p < 0.005 vs random-cut null; math keys must beat the shuffled-ciphertext maximum and the fixed bar -3.60 nats/rune.",
        positive_control="passed",
        control_detail="Math keys: 7/7 planted texts recovered exactly (-2.21); the real AN END page decoded blind at -2.64. Doublet models: simulated against LP2's 86/12,956.",
        null="Random-cut segment pairs (reuse); shuffled ciphertext (math keys).",
        result="IoC*29 0.9999 +- 0.0006 (excludes natural-language running key by ~80 sigma, raw digit key 1.035); no autokey/lag reuse at lags 1-6000, no period 1-599. Reuse at page/section/paragraph/sentence/line restarts: null (start-aligned p 0.05-0.89). Of 8 doublet models only 'uniform key + re-roll with ~19% leak' matches. Math keys (26 sequences x 3 ops x {runes, differences, F-null} x 3,000 offsets x global/8 section/55 page resets): best -3.911 vs shuffled max -3.828 and bar -3.60: null.",
        coverage="Whole LP2; structural restarts; 26 Cicada-style numeric sequences x 3,000 offsets.",
        not_covered=["math keys under output-side KEY-SKIP: the L2 decoder models F-as-null only, not the anti-repeat key-skip, so on LP2 it loses alignment after the first rejection (the R18 L7-B failure); its math-key null therefore covers only filter-free alignment. OEIS-wide skip-aware coverage is R50-L4.", "registers other than English", "keystreams beyond 3,000 offsets"],
        three_conditionals=dict(key_space="26 numeric sequences x 3 ops x 3,000 offsets; restart pairs", transition_model="rigid with optional F-as-null; NO key-skip", adjudicator_register="English quadgram model"),
        evidence=[L2 + "PREREG.md", L2 + "RESULTS.md", L2 + "FRESH-EYES-NOTES.md", L2 + "results.json"],
        reproduce="cd liber-primus/analysis/round50/L2-coldread; python test1_depth.py; python test2_doublet.py; python test3_mathkeys.py",
        reopens_if="A skip-aware re-run of the same 26 sequences beyond offset 3,000, or a non-English register.",
        notes="Fresh-eyes hypothesis ranking and under-explored list in FRESH-EYES-NOTES.md. The lane did not read ARMADA-DOCTRINE.md by design (brief banned prose).")


def rows():
    out = []
    for lane in ["L1-spacegen", "L3-authorprogram", "L4-sequencezoo", "L5-redteam"]:
        out += [norm(r, lane) for r in load(lane)]
    for r in out:
        if r["id"].startswith("R50-L3"):
            r["status"] = "measured"
            r["notes"] = ((r.get("notes") or "") + " Lane-proposed status 'partial-positive (descriptive structure); negative for T7' normalised to 'measured' (controlled vocabulary). Letter-count spacing (P1) independently replicated by the coordinator on moby/pride/war/kjv and by R50-L5 on 10 English texts (NO-ERROR-FOUND).").strip()
            r.setdefault("reproduce", "cd liber-primus/analysis/round50/L3-authorprogram; python p1_gof.py; python sim.py; python predict.py")
            r.setdefault("reopens_if", "A rune-counted register fits LP2's length multiset as well as Latin-letter counts, or a mechanism reproduces T7 with the doublet count.")
            r.setdefault("three_conditionals", dict(key_space="n/a (mechanism simulation)", transition_model="10 candidate programs", adjudicator_register="joint fit on D, f2, mean length, T7, page covariation"))
    out.append(l2_row())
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
