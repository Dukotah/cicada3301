"""Lane 452c: the corpus at forty and sixty runes, against matched nulls.

Lane 452b showed the shared-key EM recovers a corpus-scale plant completely at L=40 and L=60 (key
recovered 1.00, and the attack's decode covers exactly what the true reading covers).  The test is
therefore powered at both lengths, and the corpus answer is worth having: a shared key of forty or
sixty runes across the unsolved blocks is the last long-key hypothesis the map has never been able to
put on the table.

Usage: python3 analysis/lane_452c_corpus.py --L 40 --mode corpus --reps 1
       python3 analysis/lane_452c_corpus.py --L 40 --mode null   --reps 3
"""
import argparse
import json
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(os.path.dirname(HERE), "src"))
import lane_384_phrase_keys as l384  # noqa: E402
import lane_451_em_shared_key as l451  # noqa: E402
import lane_452_soft_em as l452  # noqa: E402

PATH = os.path.join(HERE, "lane_452c_corpus.json")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--L", type=int, required=True)
    ap.add_argument("--mode", choices=["corpus", "null"], required=True)
    ap.add_argument("--reps", type=int, default=1)
    args = ap.parse_args()

    blocks = [l451.block(p) for p in l451.unsolved()]
    out = json.load(open(PATH)) if os.path.exists(PATH) else {}
    bucket = out.setdefault(args.mode, {}).setdefault(str(args.L), [])
    for rep in range(len(bucket), len(bucket) + args.reps):
        data = blocks
        tag = args.mode
        if args.mode == "null":
            rng = np.random.default_rng(9600 + 31 * rep + args.L)
            data = []
            for b in blocks:
                c = b.copy()
                rng.shuffle(c)
                data.append(c)
            tag = "null#%d" % rep
        total, key, offs = l451.em(data, args.L, l452.logq, restarts=6, iters=60, seed=7 + rep)
        rec = dict(L=args.L, rep=rep, ll=round(float(total), 1),
                   coverage=round(l452.coverage(data, key, offs), 4),
                   key=l384.translit(key)[:32], offs0=int(offs[0]))
        bucket.append(rec)
        print("%-8s L=%2d ll=%9.1f coverage=%.4f key=%s" % (tag, args.L, rec["ll"], rec["coverage"], rec["key"]),
              flush=True)
        with open(PATH, "w") as fh:
            json.dump(out, fh, indent=2, sort_keys=True)
            fh.write("\n")
    if args.mode == "null" and len(bucket) > 1:
        vals = [r["ll"] for r in bucket]
        print("L=%d null mean %.1f sd %.1f" % (args.L, float(np.mean(vals)),
                                               float(np.std(vals, ddof=1))))
    return 0


if __name__ == "__main__":
    sys.exit(main())
