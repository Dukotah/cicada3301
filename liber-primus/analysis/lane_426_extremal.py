"""Lane 426: put every page's best-of-space on a scale, so a lead cannot hide inside the sweep.

The sweep reports a maximum over 594 823 321 keys, and a maximum is only readable against the distribution it came from.  So
each page's best is turned into a z: the mean and standard deviation of the four-window score over random keys of that page,
then (best - mean) / sd.  If a page carries no key, that z is the maximum of the space's noise and sits where an extreme-value
argument puts it, near 5.9 for N = 5.95e8; the plant's true key, by contrast, is a genuine outlier and its z says by how much.

This is the monitor the campaign needed: as the blocks finish, any page whose z climbs clear of the noise band is a page to
look at again with a finer screen, and none of them has to be searched for again to decide it.
"""
import glob
import json
import math
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(os.path.dirname(HERE), "src"))
import cscreen  # noqa: E402
import lane_384_phrase_keys as l384  # noqa: E402
import lane_409_deletions as l409  # noqa: E402
import pscreen  # noqa: E402

N = 29
L = 6
TOTAL = N ** L
SPANS = ((0, 2), (2, 4))
IDX = l384.IDX


def gumbel_z(n=TOTAL):
    """where the maximum of n independent standard normals sits"""
    ln = math.log(n)
    a = math.sqrt(2 * ln)
    return a - (math.log(ln) + math.log(4 * math.pi)) / (2 * a)


def sample_moments(ct, QLOG, n=100_000, seed=426):
    rng = np.random.default_rng(seed)
    keys = rng.integers(0, N, size=(n, L)).astype(np.int32)
    sc = cscreen.scores(ct, keys, QLOG, windows=4, spans=SPANS)
    return float(sc.mean()), float(sc.std())


def main():
    QLOG = pscreen.mixture()
    pages = l384.m277.parse_master()
    reference = gumbel_z()
    print("extreme-value reference for a maximum over %d keys: z = %.2f" % (TOTAL, reference), flush=True)
    out = {"reference_z": round(reference, 3), "total": TOTAL, "pages": []}
    for path in sorted(glob.glob(os.path.join(HERE, "lane_417_page*_shard*.json"))):
        try:
            st = json.load(open(path))
        except Exception:
            continue
        if not st.get("pool"):
            continue
        page = st.get("page")
        if page == 999:
            import lane_409_deletions as l409m
            src = [IDX[c] for c in pages[8] if c in IDX][:240]
            ct = np.asarray(l409m.encipher(src, [3, 7, 11, 17, 23, 5], np.random.default_rng(408), repair=0.02,
                                           interrupters=(3, 12, 26, 40)), dtype=np.int64)
            true_key = np.array([[3, 7, 11, 17, 23, 5]], dtype=np.int32)
        else:
            if not st.get("complete"):
                continue
            ct = np.asarray([IDX[c] for c in pages[page - 1] if c in IDX], dtype=np.int64)
            true_key = None
        best = max(s for _, s in st["pool"])
        mu, sd = sample_moments(ct, QLOG)
        z = (best - mu) / sd
        rec = {"page": page, "len": int(len(ct)), "best": round(best, 3), "mean": round(mu, 3), "sd": round(sd, 3),
               "z": round(z, 2)}
        if true_key is not None:
            k = float(cscreen.scores(ct, true_key, QLOG, windows=4, spans=SPANS)[0])
            rec["true_key_score"] = round(k, 3)
            rec["true_key_z"] = round((k - mu) / sd, 2)
        out["pages"].append(rec)
        print("page %-4s len %-4d best %8.3f  mean %8.3f sd %5.3f  z %5.2f%s"
              % (page, len(ct), best, mu, sd, z,
                 "   [plant true key %.3f, z %.2f]" % (rec["true_key_score"], rec["true_key_z"])
                 if true_key is not None else ""), flush=True)
    body = [r for r in out["pages"] if r["page"] != 999]
    if body:
        zs = sorted(r["z"] for r in body)
        out["body_z"] = {"min": zs[0], "max": zs[-1], "median": zs[len(zs) // 2], "n": len(zs)}
        print("\nbody z: min %.2f  median %.2f  max %.2f  over %d pages (reference %.2f)"
              % (zs[0], zs[len(zs) // 2], zs[-1], len(zs), reference), flush=True)
    json.dump(out, open(os.path.join(HERE, "lane_426_extremal.json"), "w"), indent=1)
    return 0


if __name__ == "__main__":
    sys.exit(main())
