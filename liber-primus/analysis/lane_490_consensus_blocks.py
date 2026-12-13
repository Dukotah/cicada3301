"""Lane 490: rank the blocks across every objective the map now has, and see if one keeps coming up.

The map has run several instruments over the corpus, each with its own null: the eight-window path excess at key
lengths seven, eight and ten (lane 475), the same at six (lane 473), the zero-inclusive model likelihood per window
(lane 484), the thirteen-rune score at a thousand restarts (lane 487) and, as it grows, the sixteen-rune
likelihood (lane 489).  They disagree about absolute scale, so the honest way to combine them is a rank.

A block that a real key is hiding in should rise on every one of them, since a key is a key whatever the objective;
a block that rises on one and not the others is the instrument's own noise.  This lane is cheap - it reads
artifacts, it does not re-run anything - and it is the last sweep of the corpus the map can do without a new idea.
"""
import json
import os
import sys

from collections import defaultdict

HERE = os.path.dirname(os.path.abspath(__file__))
PATH = os.path.join(HERE, "lane_490_consensus_blocks.json")
SOURCES = [
    ("path8_L6", "lane_473_path8_corpus.json", "path8", "excess"),
    ("path8_L7", "lane_475_path8_lengths.json", "L7", "excess"),
    ("path8_L8", "lane_475_path8_lengths.json", "L8", "excess"),
    ("path8_L10", "lane_475_path8_lengths.json", "L10", "excess"),
    ("zero_L6", "lane_484_zero_corpus.json", None, "per_window"),
    ("thirteen", "lane_487_thirteen.json", None, "score"),
    ("sixteen", "lane_489_sixteen_corpus.json", None, "per_window"),
]


def load(name, key_filter, field):
    path = os.path.join(HERE, name)
    if not os.path.exists(path):
        return {}
    data = json.load(open(path))
    rows = data.get("rows", {})
    out = {}
    for tag, row in rows.items():
        if key_filter is not None:
            if row.get("screen") != "path8" and name.endswith("path8_corpus.json"):
                continue
            if "length" in row and row["length"] != int(key_filter[1:]):
                continue
        page = row.get("page")
        if page is None or field not in row:
            continue
        out[int(page)] = float(row[field])
    return out


def main():
    table = {}
    for label, name, key_filter, field in SOURCES:
        vals = load(name, key_filter, field)
        if vals:
            table[label] = vals
    ranks = defaultdict(dict)
    for label, vals in table.items():
        order = sorted(vals.items(), key=lambda kv: -kv[1])
        for i, (page, _v) in enumerate(order):
            ranks[page][label] = i + 1
    rows = {}
    for page, rk in ranks.items():
        rows[page] = dict(ranks=rk, n=len(rk), mean_rank=round(sum(rk.values()) / len(rk), 2),
                          best_rank=min(rk.values()))
    order = sorted(rows.items(), key=lambda kv: (kv[1]["mean_rank"], -kv[1]["n"]))
    out = dict(sources={k: len(v) for k, v in table.items()}, rows={str(k): v for k, v in rows.items()},
               order=[p for p, _ in order])
    print("sources:", out["sources"])
    print("top by mean rank across instruments:")
    for page, r in order[:10]:
        print("  page %-3d mean %6.2f on %d instruments, best rank %d | %s"
              % (page, r["mean_rank"], r["n"], r["best_rank"],
                 " ".join("%s=%d" % (k, v) for k, v in sorted(r["ranks"].items()))))
    with open(PATH, "w") as fh:
        json.dump(out, fh, indent=2, sort_keys=True)
        fh.write("\n")
    return 0


if __name__ == "__main__":
    sys.exit(main())
