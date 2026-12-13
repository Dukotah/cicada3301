"""Lane 501: re-read the sweep's own pools under the complete mechanism.

The campaign kept four thousand keys a block, chosen by the four-window screen.  Those pools have been re-ranked twice
before - by the eight-window screen and by qforward (lane 433) - but never by the F-aware likelihood, which is now the
sharpest objective on the map (K-INST-106) and the only one that models both channels.

So each block's two hundred best-pool keys are scored with it, against two hundred random keys as the noise at the same
count.  A pool key that the exact model ranks well above its peers is a candidate the screen kept for the wrong reason;
if none rises, the pools can be retired with the campaign.
"""
import glob
import json
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(os.path.dirname(HERE), "src"))
import lane_384_phrase_keys as l384  # noqa: E402
import pscreen  # noqa: E402
from lane_492_fbare import decode_fbare  # noqa: E402

IDX = l384.IDX
N = 29
L = 6
PATH = os.path.join(HERE, "lane_501_pool_rerank.json")
TAKE = 200
NOISE = 200


def keys_of(idx):
    return np.stack(np.unravel_index(idx, (N,) * L), axis=1).astype(np.int32)


def main():
    out = json.load(open(PATH)) if os.path.exists(PATH) else {}
    rows = out.setdefault("rows", {})
    QLOG = pscreen.mixture()
    pages = l384.m277.parse_master()
    rng = np.random.default_rng(501)
    for path in sorted(glob.glob(os.path.join(HERE, "lane_417_page*_shard0.json"))):
        try:
            st = json.load(open(path))
        except Exception:
            continue
        page = st.get("page")
        if not st.get("complete") or not st.get("pool") or page in rows:
            continue
        ct = np.asarray([IDX[c] for c in pages[page - 1] if c in IDX], dtype=np.int64)
        pool = sorted(st["pool"], key=lambda r: -r[1])[:TAKE]
        keys = keys_of(np.asarray([int(r[0]) for r in pool], dtype=np.int64))
        scores = [float(decode_fbare(ct, [int(x) for x in k], QLOG)[1]) for k in keys]
        noise = [float(decode_fbare(ct, [int(x) for x in rng.integers(0, N, size=L)], QLOG)[1])
                 for _ in range(NOISE)]
        scale = max(1, len(ct) - 3)
        rows[page] = dict(page=int(page), len=int(len(ct)), pool_best=round(max(scores) / scale, 4),
                          pool_worst=round(min(scores) / scale, 4),
                          noise_best=round(max(noise) / scale, 4),
                          excess=round((max(scores) - max(noise)) / scale, 4),
                          key=l384.translit(np.array(keys[int(np.argmax(scores))])))
        print("page %-3d pool best %7.4f noise best %7.4f excess %+7.4f  %s"
              % (page, rows[page]["pool_best"], rows[page]["noise_best"], rows[page]["excess"], rows[page]["key"]),
              flush=True)
        with open(PATH, "w") as fh:
            json.dump(out, fh, indent=2, sort_keys=True)
            fh.write("\n")
    return 0


if __name__ == "__main__":
    sys.exit(main())
