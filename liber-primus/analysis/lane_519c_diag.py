"""Lane 519c: which quadgram ordering does pscreen's table actually use, and what does the true path score?

Both orderings are scored on the same text so the answer is a number, not a reading of the source:
the true plaintext must score better under the ordering the table was built with.
"""
import json
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(os.path.dirname(HERE), "src"))
import lane_477_drift_decode as l477  # noqa: E402
import pscreen  # noqa: E402
from lane_519_stream_repair import encode_stream, stream_from_seed  # noqa: E402

N = 29
PATH = os.path.join(HERE, "lane_519c_diag.json")


def qsum(seq, QLOG, order):
    seq = np.asarray(seq, dtype=np.int64)
    a, b, c, d = seq[:-3], seq[1:-2], seq[2:-1], seq[3:]
    if order == "oldest_first":     # how pscreen builds it: seq[:-3] in the N**3 slot
        idx = a * N ** 3 + b * N ** 2 + c * N + d
    else:                           # newest first
        idx = d * N ** 3 + c * N ** 2 + b * N + a
    return float(QLOG[idx].sum()), float(QLOG[idx].mean())


def main():
    QLOG = pscreen.mixture()
    out = {}
    print("table: min %.3f  max %.3f  mean %.3f  (log p)" % (QLOG.min(), QLOG.max(), QLOG.mean()))
    pt = np.asarray(l477.cleartext(240), dtype=np.int64)
    for name, seq in (("cleartext", pt), ("shuffled", np.random.default_rng(1).permutation(pt))):
        row = {o: qsum(seq, QLOG, o) for o in ("oldest_first", "newest_first")}
        out[name] = {o: dict(sum=round(v[0], 2), mean=round(v[1], 4)) for o, v in row.items()}
        print("%-9s  oldest-first sum %9.2f (mean %7.4f)   newest-first sum %9.2f (mean %7.4f)"
              % (name, row["oldest_first"][0], row["oldest_first"][1],
                 row["newest_first"][0], row["newest_first"][1]))
    # the encoder's own output, decoded rune for rune with the true stream: does the true text score best?
    stream = stream_from_seed(3301, len(pt) + 40)
    ct, repairs = encode_stream(pt, stream, reps=1.0, seed=3308)
    out["repairs"] = list(repairs)
    out["first_repairs"] = [r for r in repairs if r < 3]
    print("repairs at positions %s  (of which in the first three: %s)" % (repairs, out["first_repairs"]))
    with open(PATH, "w") as fh:
        json.dump(out, fh, indent=2, sort_keys=True)
        fh.write("\n")
    return 0


if __name__ == "__main__":
    sys.exit(main())
