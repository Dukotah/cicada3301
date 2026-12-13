"""Lane 494: search the corpus on the complete mechanism, not on an approximation of it.

Lane 493 priced the F-aware objective and it is the sharpest the map has: per window a true key holds +2.350 on a
clean page, +2.058 with interrupters, +1.844 with drops, +1.894 at the mechanism's own setting, and +2.414 and
+2.962 on the two solved pages, each a fifth of a unit better than the zero-inclusive walk and further still from
the screens.

So this lane searches with it.  Key length six, coordinate ascent on the F-aware likelihood with eight restarts and
three sweeps, the path screen shortlisting five candidates a position; per-window likelihood recorded, and the eight
highest blocks re-read against three shuffles of themselves each.  A six-rune key at the mechanism's own setting is
the hypothesis the whole map was built to test, and this is the first time it has been tested by a model that carries
both of the mechanism's channels.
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
PATH = os.path.join(HERE, "lane_494_fbare_corpus.json")
L = 6
STEPS = (0, 1, 2)
RESTARTS = 8
SWEEPS = 3
SHORTLIST = 5


def climb(ct, QLOG, screen, restarts=RESTARTS, sweeps=SWEEPS, seed=494):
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
    nulls = out.setdefault("nulls", {})
    QLOG = pscreen.mixture()
    screen = lambda c, k: SCREENS["path8"](c, k, QLOG)
    pages = l384.m277.parse_master()
    mode = sys.argv[1] if len(sys.argv) > 1 else "pages"

    if mode == "pages":
        for page in l417.unsolved():
            tag = "%d" % page
            if tag in rows:
                continue
            ct = np.asarray([IDX[c] for c in pages[page - 1] if c in IDX], dtype=np.int64)
            if len(ct) < 40:
                continue
            val, key = climb(ct, QLOG, screen)
            text, sc, kind = decode_fbare(ct, key, QLOG)
            rows[tag] = dict(page=int(page), len=int(len(ct)), score=round(float(sc), 2),
                             per_window=round(float(sc) / max(1, len(ct) - 3), 4),
                             F_written=sum(1 for j in range(len(ct)) if kind[j] == "F"),
                             doubles=sum(1 for j in range(len(ct)) if kind[j] == "double"),
                             key=l384.translit(np.array(key)), text=l384.translit(text))
            print("page %-3d len=%3d %9.2f per window %7.4f  F %2d doubles %2d  %s"
                  % (page, len(ct), sc, rows[tag]["per_window"], rows[tag]["F_written"], rows[tag]["doubles"],
                     rows[tag]["key"]), flush=True)
            with open(PATH, "w") as fh:
                json.dump(out, fh, indent=2, sort_keys=True)
                fh.write("\n")
        return 0

    top = sorted(rows.items(), key=lambda kv: -kv[1]["per_window"])[:8]
    for tag, row in top:
        if tag in nulls:
            continue
        page = row["page"]
        ct = np.asarray([IDX[c] for c in pages[page - 1] if c in IDX], dtype=np.int64)
        vals = []
        for i in range(3):
            sh = ct.copy()
            np.random.default_rng(9100 + 31 * page + i).shuffle(sh)
            vals.append(float(climb(sh, QLOG, screen)[0]) / max(1, len(sh) - 3))
        nulls[tag] = dict(page=int(page), per_window=row["per_window"], null_mean=round(float(np.mean(vals)), 4),
                          null_max=round(float(max(vals)), 4), excess=round(row["per_window"] - max(vals), 4))
        print("nulls page %-3d %7.4f shuffle best %7.4f excess %+7.4f"
              % (page, row["per_window"], max(vals), nulls[tag]["excess"]), flush=True)
        with open(PATH, "w") as fh:
            json.dump(out, fh, indent=2, sort_keys=True)
            fh.write("\n")
    return 0


if __name__ == "__main__":
    sys.exit(main())
