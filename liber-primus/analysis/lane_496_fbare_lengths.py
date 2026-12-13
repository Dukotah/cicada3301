"""Search the longer key lengths on the complete mechanism

Lane 494 searched six-rune keys with the F-aware objective, the sharpest on the map (K-INST-106), and found nothing
(EXP-489).  The longer lengths were read only with screens - the path screen at seven, eight and ten (K-INST-90) and
at eleven and thirteen (K-INST-100, K-INST-101) - and a screen is an aggregate, not the mechanism.  Since the complete
model is available and beats every screen by a fifth of a unit per window, the longer lengths should be read with it
before the family's negatives are taken as final.

Seven and eight first, because they are the lengths a rational encipherer would actually choose after six, and because
the dynamic program's cost grows with the cube of the key length: seven and eight are minutes a block, thirteen is
half an hour.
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
from lane_473_path8_corpus import SCREENS  # noqa: E402
from lane_477_drift_decode import N  # noqa: E402
from lane_492_fbare import decode_fbare  # noqa: E402

IDX = l384.IDX
PATH = os.path.join(HERE, "lane_496_fbare_lengths.json")
LENGTHS = [7, 8]
RESTARTS = 8
SWEEPS = 3
SHORTLIST = 5


def climb(ct, L, QLOG, screen, restarts=RESTARTS, sweeps=SWEEPS, seed=496):
    rng = np.random.default_rng(seed)
    best, best_key = -np.inf, None
    for _ in range(restarts):
        k = rng.integers(0, N, size=L).astype(np.int32)
        cur = float(decode_fbare(ct, [int(x) for x in k], QLOG)[1])
        for _s in range(sweeps):
            for pos in range(L):
                cand = np.repeat(k[None, :], N, axis=0)
                cand[:, pos] = np.arange(N)
                sc = screen(ct, cand.astype(np.int32))
                for j in np.argsort(-sc)[:SHORTLIST]:
                    val = float(decode_fbare(ct, [int(x) for x in cand[j]], QLOG)[1])
                    if val > cur:
                        cur, k = val, cand[j].copy()
        if cur > best:
            best, best_key = cur, k.copy()
    return best, [int(x) for x in best_key]


def main():
    out = json.load(open(PATH)) if os.path.exists(PATH) else {}
    rows = out.setdefault("rows", {})
    QLOG = pscreen.mixture()
    screen = lambda c, k: SCREENS["path8"](c, k, QLOG)
    pages = l384.m277.parse_master()
    for L in LENGTHS:
        for page in l417.unsolved():
            tag = "L%d_%d" % (L, page)
            if tag in rows:
                continue
            ct = np.asarray([IDX[c] for c in pages[page - 1] if c in IDX], dtype=np.int64)
            if len(ct) < 40:
                continue
            val, key = climb(ct, L, QLOG, screen)
            rows[tag] = dict(length=L, page=int(page), len=int(len(ct)), score=round(float(val), 2),
                             per_window=round(float(val) / max(1, len(ct) - 3), 4),
                             key=l384.translit(np.array(key)))
            print("L%-2d page %-3d len=%3d %9.2f per window %7.4f  %s"
                  % (L, page, len(ct), val, rows[tag]["per_window"], rows[tag]["key"]), flush=True)
            with open(PATH, "w") as fh:
                json.dump(out, fh, indent=2, sort_keys=True)
                fh.write("\n")
    return 0


if __name__ == "__main__":
    sys.exit(main())
