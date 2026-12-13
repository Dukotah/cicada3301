"""Lane 532: Beaufort is the same search on the negated ciphertext - check it on a plant before running it.

c = k - p decodes as p = k - c, and the additive search on the negated ciphertext ct' = -c with key' = -k returns
p = ct' - key' = k - c.  Since the search enumerates keys anyway, negating the ciphertext *is* the Beaufort search - so
the only thing to check is that the search recovers a Beaufort plant as readily as an additive one.  If it does, the corpus
runs at every length close both signs for the price of one.
"""
import json
import os
import sys
import time

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(os.path.dirname(HERE), "src"))
import lane_477_drift_decode as l477  # noqa: E402
import pscreen  # noqa: E402
from lane_503_em_climb import N, climb_em, hit_of  # noqa: E402

PATH = os.path.join(HERE, "lane_532_beaufort.json")


def main():
    out = json.load(open(PATH)) if os.path.exists(PATH) else {}
    QLOG = pscreen.mixture()
    pt = np.asarray(l477.cleartext(240), dtype=np.int64)
    rows = out.setdefault("rows", {})
    for L in (6, 12):
        for reps in (0.85,):
            tag = "beaufort_L%d" % L
            if tag in rows:
                continue
            rng = np.random.default_rng(5320 + L)
            key = np.asarray(rng.integers(0, N, L), dtype=np.int64)
            # Beaufort encipherment with the repair rule: the key steps on when the rune about to be written would repeat
            j, prev_c, ct, repairs = 0, None, [], []
            for p in pt:
                c = (int(key[j % L]) - int(p)) % N
                if prev_c is not None and c == prev_c:
                    j += 1
                    c = (int(key[j % L]) - int(p)) % N
                    repairs.append(len(ct))
                ct.append(c)
                prev_c = c
                j += 1
            ct = np.asarray(ct, dtype=np.int64)
            t0 = time.time()
            val, guess = climb_em((-ct) % N, L, QLOG, restarts=512, seed=5320 + L)
            rows[tag] = dict(length=L, len=int(len(ct)), repairs=len(repairs),
                             hit=round(hit_of(guess, (-key) % N), 3), score=round(float(val), 2),
                             seconds=round(time.time() - t0, 1))
            print("%-14s repairs %2d  hit %.3f  score %.2f  %.0fs"
                  % (tag, len(repairs), rows[tag]["hit"], rows[tag]["score"], rows[tag]["seconds"]), flush=True)
    hits = [r["hit"] for r in rows.values()]
    out["verdict"] = ("the search recovers a Beaufort plant: negating the ciphertext is the Beaufort search"
                      if max(hits) >= 0.99 else "the negated search does not recover its own plant - do not run it")
    print("\n%s (best hit %.3f)" % (out["verdict"], max(hits)))
    with open(PATH, "w") as fh:
        json.dump(out, fh, indent=2, sort_keys=True)
        fh.write("\n")
    return 0 if max(hits) >= 0.99 else 1


if __name__ == "__main__":
    sys.exit(main())
