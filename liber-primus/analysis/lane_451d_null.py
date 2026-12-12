"""Lane 451d: the spread of the pooled statistic on blocks that cannot share a key.

The corpus run of lane 451 sits 48 nats above its single shuffled control at L=40 and 9.5 nats below it
at L=20, and a single control cannot say whether 48 nats is anything: the statistic is a maximum over
random starts, so it has its own scatter.  This replicates the control four times per period with
different shuffles and different start seeds, which gives the spread the corpus figure has to beat.

Usage: python3 analysis/lane_451d_null.py --L 20 --reps 2
"""
import argparse
import json
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import lane_451_em_shared_key as l451  # noqa: E402

PATH = os.path.join(HERE, "lane_451d_null.json")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--L", type=int, required=True)
    ap.add_argument("--reps", type=int, default=2)
    args = ap.parse_args()

    logq = l451.model()
    lex = l451.lexicon()
    blocks = [l451.block(p) for p in l451.unsolved()]
    out = json.load(open(PATH)) if os.path.exists(PATH) else {}
    key = str(args.L)
    out.setdefault(key, [])
    for rep in range(len(out[key]), len(out[key]) + args.reps):
        rng = np.random.default_rng(9100 + 17 * rep + args.L)
        sh = []
        for b in blocks:
            c = b.copy()
            rng.shuffle(c)
            sh.append(c)
        rec = l451.run("null#%d" % rep, sh, args.L, logq, lex, 6, "fourth-replica null, six starts")
        rec["rep"] = rep
        out[key].append(rec)
        with open(PATH, "w") as fh:
            json.dump(out, fh, indent=2, sort_keys=True)
            fh.write("\n")
    vals = [r["ll"] for r in out[key]]
    print("L=%d null replicates %s mean %.1f sd %.1f" % (args.L, vals, float(np.mean(vals)),
                                                          float(np.std(vals, ddof=1)) if len(vals) > 1 else 0.0))
    return 0


if __name__ == "__main__":
    sys.exit(main())
