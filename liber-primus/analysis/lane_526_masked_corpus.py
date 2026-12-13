"""Lane 526: read every unsolved block at twelve with the masked repair decoder, against its own shuffle null.

Lane 525 showed the free alignment loses only 0.04 nats on a repair plant, so the existing rows stand.  But "stands" is not
the same as "was done": the corpus at twelve has only ever been read with the free decoder.  The masked repair Viterbi of
lane 514 - the exact inverse of the mechanism K-INST-132 established - has been validated on fixtures (K-INST-138,
recovery 1.0000) and never pointed at the book.

This lane points it: for each of the 56 unsolved blocks, take the best twelve-rune key the corpus lanes stored, decode
with the masked decoder, and compare against the same decoder on shuffles of that block's ciphertext.  A key that beats its
own shuffles by a wide margin would be a candidate; anything inside the shuffle band is a measured null from the
mechanism-faithful instrument rather than from the loose one.

Cheap on purpose - one decode per block plus five shuffles - because its job is to close a gap in coverage, not to search.
The search that would use this decoder properly is lane 515's, at 447 s a block for length twelve.
"""
import json
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(os.path.dirname(HERE), "src"))
import lane_384_phrase_keys as l384  # noqa: E402
import lane_417_queue as l417  # noqa: E402
import pscreen  # noqa: E402
from lane_514_repair_hmm import decode_repair  # noqa: E402

PATH = os.path.join(HERE, "lane_526_masked_corpus.json")
CORPUS = os.path.join(HERE, "lane_503_corpus.json")
SHUFFLES = 5


def per_window(score, n):
    return float(score) / max(1, n - 3)


def main():
    out = json.load(open(PATH)) if os.path.exists(PATH) else {}
    QLOG = pscreen.mixture()
    pages = l384.m277.parse_master()
    IDX = l384.IDX
    rows = out.setdefault("rows", {})

    keys = {}
    if os.path.exists(CORPUS):
        cd = json.load(open(CORPUS))
        for tag, row in (cd.get("rows") or {}).items():
            if int(row["length"]) != 12:
                continue
            pg = int(row["page"])
            if pg not in keys or row["score"] > keys[pg]["score"]:
                keys[pg] = dict(score=row["score"], key=row["key"])
    out["keys_from"] = "lane_503_corpus.json, best twelve-rune row per page (%d pages)" % len(keys)
    print("pages with a stored twelve-rune key: %d" % len(keys), flush=True)

    rng = np.random.default_rng(526)
    for p in l417.unsolved():
        tag = str(int(p))
        if tag in rows:
            continue
        k = keys.get(int(p))
        if not k:
            continue
        ct = np.asarray([IDX[c] for c in pages[p - 1] if c in IDX], dtype=np.int64)
        key = np.asarray([int(x) for x in l384.names_to_idx(k["key"])], dtype=np.int64)
        if len(key) < 3 or len(ct) < 40:
            continue
        text, sc, phi = decode_repair(ct, key, QLOG)
        nulls = []
        for _ in range(SHUFFLES):
            c2 = rng.permutation(ct)
            _, s2, _ = decode_repair(c2, key, QLOG)
            nulls.append(per_window(s2, len(c2)))
        pw = per_window(sc, len(ct))
        rows[tag] = dict(page=int(p), len=int(len(ct)), key=k["key"], key_len=int(len(key)),
                         score=round(pw, 4), null_mean=round(float(np.mean(nulls)), 4),
                         null_max=round(float(np.max(nulls)), 4),
                         excess=round(pw - float(np.max(nulls)), 4))
        print("  page %2d len %3d  masked %8.4f  null max %8.4f  excess %+7.4f"
              % (p, len(ct), pw, rows[tag]["null_max"], rows[tag]["excess"]), flush=True)
        with open(PATH, "w") as fh:
            json.dump(out, fh, indent=2, sort_keys=True)
            fh.write("\n")

    vals = list(rows.values())
    if vals:
        exc = [v["excess"] for v in vals]
        best = max(vals, key=lambda v: v["excess"])
        out["summary"] = dict(pages=len(vals), excess_mean=round(float(np.mean(exc)), 4),
                              excess_max=round(float(np.max(exc)), 4),
                              excess_min=round(float(np.min(exc)), 4),
                              best_page=best["page"], above_null=int(sum(1 for e in exc if e > 0)))
        print("\n%d pages: excess over own shuffle max: mean %+.4f, max %+.4f (page %d), %d of %d above their null"
              % (len(vals), out["summary"]["excess_mean"], out["summary"]["excess_max"], best["page"],
                 out["summary"]["above_null"], len(vals)))
        with open(PATH, "w") as fh:
            json.dump(out, fh, indent=2, sort_keys=True)
            fh.write("\n")
    return 0


if __name__ == "__main__":
    sys.exit(main())
