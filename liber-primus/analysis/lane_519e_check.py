"""Lane 519e: does the periodic repair decoder (514) invert lane 513's encoder rune for rune?

The stream decoder just turned out to decode exactly the repair positions wrongly because it left the repair's own step
out of that position's key index.  The periodic decoder uses a different bookkeeping for the same encoder, so it has to
be asked the same question directly: encipher with lane 513's encoder, decode with lane 514's decoder, and list the
positions that come back wrong next to the repair list.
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
from lane_513_gate_fixture import encode_repair  # noqa: E402
from lane_514_repair_hmm import decode_repair  # noqa: E402

N = 29
PATH = os.path.join(HERE, "lane_519e_diag.json")


def main():
    QLOG = pscreen.mixture()
    pt = np.asarray(l477.cleartext(200), dtype=np.int64)
    out = {}
    for L in (6, 8):
        for reps in (0.8, 1.0):
            tag = "L%d@%.1f" % (L, reps)
            key = np.asarray(((np.arange(L) * 11 + 3) % N), dtype=np.int64)
            ct, repairs = encode_repair(pt, key, reps=reps, seed=5)
            got, score, phi = decode_repair(ct, key, QLOG)
            got = np.asarray(got, dtype=np.int64)
            wrong = [i for i in range(len(pt)) if int(got[i]) != int(pt[i])]
            row = dict(repairs=repairs, wrong=wrong, recovery=round(float(np.mean(got == pt)), 4),
                       score=round(float(score), 2))
            out[tag] = row
            print("%-8s repairs %2d  recovery %.4f  wrong %d %s" % (tag, len(repairs), row["recovery"], len(wrong), wrong[:14]))
    best = max(v["recovery"] for v in out.values())
    print("\nbest %.4f - %s" % (best, "periodic decoder is exact" if best > 0.999 else "periodic decoder loses runes"))
    with open(PATH, "w") as fh:
        json.dump(out, fh, indent=2, sort_keys=True)
        fh.write("\n")
    return 0


if __name__ == "__main__":
    sys.exit(main())
