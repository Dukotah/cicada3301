"""Lane 411: turn a sweep's output into a verdict - coverage, a z against random keys, and the best text.

Both sweeps write one key per page and stop there: lane 340 keeps the rigid screen's winner, lane 408 keeps a pool and finishes
its own chain.  Neither states how far its winner stands above chance, so a page's result is not comparable across sweeps or
citable in the map.  This lane reads either kind of state file and scores each winner properly: dictionary coverage of the
decode, the whole-page qforward margin against 200 random keys of the same length, and the best text after searching the
page's F runes for interrupters.

Read-only and cheap, so it can be run on partial sweeps without disturbing them.

Run: python3 analysis/lane_411_report.py [--glob 'analysis/lane_340_six_keys_shard?.json'] [--glob2 ...]
"""
import argparse
import glob
import json
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(os.path.dirname(HERE), "src"))
import lane_384_phrase_keys as l384  # noqa: E402
import lane_388_interrupters as l388  # noqa: E402
import pscreen  # noqa: E402
import qforward  # noqa: E402
from lane_293_certificate import lexicon  # noqa: E402
from lane_301_phrase_certificate import phrase_score  # noqa: E402

N = 29
IDX = l384.IDX


def verdict(ct, key, QLOG, lex, rng, null_keys=200):
    key = [int(x) for x in key]
    L = len(key)
    rigid = l384.translit((ct - np.array(key)[np.arange(len(ct)) % L]) % N)
    conf = qforward.forward_marginal([int(x) for x in ct], key, QLOG)
    null = np.array([qforward.forward_marginal([int(x) for x in ct], [int(x) for x in rng.integers(0, N, size=L)], QLOG)
                     for _ in range(null_keys)])
    z = (conf - null.mean()) / null.std()
    out = {"key": l384.translit(np.array(key)), "L": L, "coverage": round(float(phrase_score(rigid, lex)["covered"]), 3),
           "words": phrase_score(rigid, lex)["words"], "qforward": round(float(conf), 3),
           "qforward_z": round(float(z), 2), "text": rigid[:90]}
    rows = l388.search(ct, key, 0, -1, lex, QLOG, max_skip=15)
    if rows:
        top = rows[0]
        out["with_skips"] = {"skips": top["skips"], "coverage": round(float(top["phrase"]["covered"]), 3),
                             "text": top["text"][:90]}
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--glob", action="append", default=[])
    ap.add_argument("--null", type=int, default=200)
    args = ap.parse_args()
    globs = args.glob or ["analysis/lane_340_six_keys_shard?.json", "analysis/lane_408_page*_shard*.json"]
    QLOG = pscreen.mixture()
    lex = lexicon()
    rng = np.random.default_rng(411)
    pages = l384.m277.parse_master()
    rows = []
    for g in globs:
        for path in sorted(glob.glob(os.path.join(HERE, os.path.basename(g)))):
            try:
                st = json.load(open(path))
            except Exception:
                continue
            page_rec = st.get("pages") or {}
            entries = []
            for pageno, rec in page_rec.items():
                entries.append((int(pageno), rec.get("key")))
            if st.get("winner"):
                entries.append((int(st["page"]), st["winner"]["key"]))
            for pageno, key in entries:
                if not key:
                    continue
                ct = np.array([IDX[c] for c in pages[pageno - 1] if c in IDX], dtype=np.int64)
                v = verdict(ct, key, QLOG, lex, rng, args.null)
                v["page"] = pageno
                v["source"] = os.path.basename(path)
                rows.append(v)
    rows.sort(key=lambda r: -r["coverage"])
    for r in rows:
        print("page %2d  cov %.3f  words %2d  qforward z %6.2f  key %-14s | %s  [%s]"
              % (r["page"], r["coverage"], r["words"], r["qforward_z"], r["key"], r["text"][:52], r["source"]), flush=True)
        if r.get("with_skips"):
            print("        skips %s  cov %.3f | %s" % (r["with_skips"]["skips"], r["with_skips"]["coverage"],
                                                      r["with_skips"]["text"][:70]), flush=True)
    if rows:
        print("pages reported: %d  best coverage %.3f  best qforward z %.2f"
              % (len(rows), rows[0]["coverage"], max(r["qforward_z"] for r in rows)), flush=True)
    json.dump(rows, open(os.path.join(HERE, "lane_411_report.json"), "w"), indent=1)


if __name__ == "__main__":
    main()
