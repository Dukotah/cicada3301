"""Lane 422: one table for the sweep's verdicts, so fifty-six pages can be read and recorded.

Each lane 417 state file carries what the sweep found for its page: the best coarse score over the whole key space, the
winner's key, its qforward score, and the repaired reading.  This collects them into one artifact and prints the page-by-page
verdict - English under a six-rune key reads quad about -12 and qforward about -11.7, while a body page's best-of-594-million
sits near -19.5, so the column tells the story without any further instrument.

Run any time; re-runnable as the sweep advances:
    python3 analysis/lane_422_page_table.py
"""
import glob
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(os.path.dirname(HERE), "src"))
import lane_384_phrase_keys as l384  # noqa: E402

# the plant of EXP-418: an English page under a six-rune key, with interrupters and re-draws
PLANT_REF = {"coarse_best": -12.164, "qforward": -11.727}


def main():
    rows = []
    for path in sorted(glob.glob(os.path.join(HERE, "lane_417_page*_shard*.json"))):
        try:
            st = json.load(open(path))
        except Exception:
            continue
        if not st.get("complete"):
            continue
        w = st.get("winner") or {}
        r = st.get("repaired") or {}
        rows.append({"page": st.get("page"), "len": st.get("len"),
                     "coarse_best": round(max(s for _, s in st["pool"]), 3) if st.get("pool") else None,
                     "winner": l384.translit(w["key"]) if w.get("key") else None,
                     "qforward": round(w.get("qforward", 0.0), 3) if w else None,
                     "repaired_quad": round(r.get("quad", 0.0), 3) if r else None,
                     "repaired_cov": round(r.get("coverage", 0.0), 3) if r else None,
                     "repaired_text": (r.get("text") or "")[:70]})
    rows.sort(key=lambda r: (r["page"] is None, r["page"]))
    print("pages complete: %d" % len(rows), flush=True)
    print("%-6s %-5s %-11s %-9s %-9s %-8s %-6s %s"
          % ("page", "len", "coarse best", "winner", "qforward", "rep quad", "cov", "repaired text"), flush=True)
    for r in rows:
        print("%-6s %-5s %-11s %-9s %-9s %-8s %-6s %s"
              % (r["page"], r["len"], r["coarse_best"], r["winner"], r["qforward"], r["repaired_quad"],
                 r["repaired_cov"], r["repaired_text"]), flush=True)
    body = [r for r in rows if r["page"] != 999]
    if body:
        print("\nbody pages: %d  coarse best max %.3f  min %.3f  median %.3f"
              % (len(body), max(r["coarse_best"] for r in body), min(r["coarse_best"] for r in body),
                 sorted(r["coarse_best"] for r in body)[len(body) // 2]), flush=True)
        print("reference (plant, English under a six-rune key): coarse best %.3f, qforward %.3f"
              % (PLANT_REF["coarse_best"], PLANT_REF["qforward"]), flush=True)
    json.dump({"pages": rows, "plant_reference": PLANT_REF},
              open(os.path.join(HERE, "lane_422_page_table.json"), "w"), indent=1)
    return 0


if __name__ == "__main__":
    sys.exit(main())
