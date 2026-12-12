"""Lane 421: the same six-rune key under two different pages is almost impossible to happen twice by chance.

Every block is screened on its own, so each sweep leaves a pool of four thousand keys that make *that* page read best.  If the
book reused a six-rune key on two of its pages, the key would have to stand near the top of both pools, and the chance of that
under independence is tiny: a pool of T keys out of 594 823 321 overlaps another by T^2 / N, which is 0.027 for T = 4 000 and
5e-6 for T = 50.  So the pools can be intersected, and the number of shared keys, against the count the null predicts, is a
test of key reuse that costs nothing beyond the sweeps already run - and it couples the pages, which is the one thing a
per-page screen cannot do.

Run any time; it reads whatever lane_417 state files exist and can be re-run as the sweep advances:
    python3 analysis/lane_421_joint.py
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

N = 29
L = 6
TOTAL = N ** L
THRESHOLDS = (4000, 1000, 500, 100, 50)


def pools():
    out = {}
    for path in sorted(glob.glob(os.path.join(HERE, "lane_417_page*_shard*.json"))):
        try:
            st = json.load(open(path))
        except Exception:
            continue
        page = st.get("page")
        pool = st.get("pool") or []
        if page is None or not pool:
            continue
        if page in out:                     # two shards on one page: keep the longer pool
            if len(pool) <= len(out[page]):
                continue
        out[page] = [(int(i), float(s)) for i, s in pool]
    return out


def main():
    P = pools()
    pages = sorted(P)
    print("pages with a pool: %d  %s" % (len(pages), pages), flush=True)
    out = {"pages": pages, "total": TOTAL, "thresholds": {}}
    for T in THRESHOLDS:
        tops = {p: dict(P[p][:T]) for p in pages}
        seen = {}
        for p in pages:
            for idx in tops[p]:
                seen.setdefault(idx, []).append(p)
        shared = {idx: ps for idx, ps in seen.items() if len(ps) >= 2}
        npairs = len(pages) * (len(pages) - 1) // 2
        expect = npairs * (T * T / TOTAL)
        rows = []
        for idx, ps in shared.items():
            zs = [tops[p][idx] for p in ps]
            rows.append({"key": l384.translit(np.array(np.unravel_index(idx, (N,) * L))),
                         "idx": int(idx), "pages": ps, "scores": [round(z, 3) for z in zs],
                         "joint_z": round(float(np.sum(zs) / np.sqrt(len(zs))), 2)})
        rows.sort(key=lambda r: -r["joint_z"])
        out["thresholds"][str(T)] = {"pairs": npairs, "expected_shared": round(expect, 3),
                                     "observed_shared": len(shared), "top": rows[:8]}
        print("top %-5d pairs %d  expected shared %.3f  observed %d" % (T, npairs, expect, len(shared)), flush=True)
        for r in rows[:4]:
            print("    %-8s pages %-16s scores %-22s joint z %.2f"
                  % (r["key"], r["pages"], r["scores"], r["joint_z"]), flush=True)
    json.dump(out, open(os.path.join(HERE, "lane_421_joint.json"), "w"), indent=1)
    return 0


if __name__ == "__main__":
    sys.exit(main())
