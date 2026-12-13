"""Lane 484: the zero-step objective, refined from the screen's key - validated, then run on the corpus.

Lane 483 priced the three objectives by the margin a true key holds over twenty noise keys, per window:

    case                    forward   zero    union
    clean                    1.950   2.053   1.740
    drops 3.4 %              1.773   1.810   1.455
    interrupters 1.8 %       1.866   1.946   1.584
    both                     1.789   1.705   1.481
    03.jpg (real)            1.948   2.173   1.980
    14.jpg (real)            2.421   2.660   2.304

So the union is the wrong objective - the extra freedom lifts the noise ceiling faster than the plant - and the
zero-inclusive walk is the one that separates best on the real pages and on the interrupter channel the map says
the body uses.  That is the objective the corpus should be searched with, and lane 480 is running the
forward-only one.

To keep it affordable, the search here is a refinement rather than a search from scratch: the eight-window path
climb proposes a key in seconds, and three sweeps of coordinate ascent on the zero-step likelihood improve it,
with the screen shortlisting five candidates a position.  The validation is the same fixture ladder lane 479
used, so the setting is checked before the corpus is read.
"""
import json
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(os.path.dirname(HERE), "src"))
import lane_384_phrase_keys as l384  # noqa: E402
import lane_409_deletions as l409  # noqa: E402
import lane_417_queue as l417  # noqa: E402
import pscreen  # noqa: E402
from lane_473_path8_corpus import SCREENS  # noqa: E402
from lane_475_path8_lengths import climb  # noqa: E402
from lane_477_drift_decode import N, cleartext  # noqa: E402
from lane_482_zero_step import drift_steps  # noqa: E402

IDX = l384.IDX
PATH = os.path.join(HERE, "lane_484_zero_corpus.json")
L = 6
STEPS = (0, 1, 2)
SWEEPS = 3
SHORTLIST = 5


def refine(ct, key0, QLOG, screen, sweeps=SWEEPS):
    k = np.asarray(key0, dtype=np.int32).copy()
    cur = float(drift_steps(ct, [int(x) for x in k], QLOG, STEPS)[1])
    Lk = len(k)
    for _ in range(sweeps):
        for pos in range(Lk):
            cand = np.repeat(k[None, :], N, axis=0)
            cand[:, pos] = np.arange(N)
            sc = screen(ct, cand.astype(np.int32))
            for j in np.argsort(-sc)[:SHORTLIST]:
                val = float(drift_steps(ct, [int(x) for x in cand[j]], QLOG, STEPS)[1])
                if val > cur:
                    cur, k = val, cand[j].copy()
    return cur, [int(x) for x in k]


def validate(QLOG, screen):
    pt = cleartext(240)
    rows = {}
    for name, kw in (("clean", {}), ("drops 3.4%", dict(drop_rate=0.034)), ("drops 10%", dict(drop_rate=0.10)),
                     ("interrupters 1.8%", dict(nint=6)), ("both", dict(drop_rate=0.034, nint=6))):
        rng = np.random.default_rng(4840 + len(name))
        key = rng.integers(0, N, size=L)
        spots = set(int(x) for x in rng.choice(len(pt), size=kw.get("nint", 0), replace=False))
        ct = np.asarray(l409.encipher(pt, key, np.random.default_rng(4841 + len(name)),
                                      interrupters=spots, drop_rate=kw.get("drop_rate", 0.0)), dtype=np.int64)
        _sc, key0 = climb(ct, screen, L, restarts=512)
        hit0 = float(max(np.mean(np.roll(np.asarray(key0), s) == key) for s in range(L)))
        val, key1 = refine(ct, key0, QLOG, screen)
        hit1 = float(max(np.mean(np.roll(np.asarray(key1), s) == key) for s in range(L)))
        rows[name] = dict(len=int(len(ct)), screen_hit=round(hit0, 3), refined_hit=round(hit1, 3),
                          refined_score=round(val, 1))
        print("%-18s len=%3d screen hit %.2f -> refined hit %.2f (score %.1f)"
              % (name, len(ct), hit0, hit1, val), flush=True)
    return rows


def main():
    out = json.load(open(PATH)) if os.path.exists(PATH) else {}
    QLOG = pscreen.mixture()
    screen = lambda c, k: SCREENS["path8"](c, k, QLOG)
    mode = sys.argv[1] if len(sys.argv) > 1 else "corpus"
    rows = out.setdefault("rows", {})
    if mode == "validate":
        out["validation"] = validate(QLOG, screen)
        json.dump(out, open(PATH, "w"), indent=2, sort_keys=True)
        return 0

    if mode == "nulls":
        nulls = out.setdefault("nulls", {})
        pages = l384.m277.parse_master()
        top = sorted(rows.items(), key=lambda kv: -kv[1]["per_window"])[:8]
        for tag, row in top:
            if tag in nulls:
                continue
            page = row["page"]
            ct = np.asarray([IDX[c] for c in pages[page - 1] if c in IDX], dtype=np.int64)
            vals = []
            for i in range(3):
                sh = ct.copy()
                np.random.default_rng(8400 + 31 * page + i).shuffle(sh)
                _s, k0 = climb(sh, screen, L, restarts=512)
                _v, _k1 = refine(sh, k0, QLOG, screen)
                vals.append(float(drift_steps(sh, _k1, QLOG, STEPS)[1]) / max(1, len(sh) - 3))
            nulls[tag] = dict(page=int(page), per_window=row["per_window"],
                              null_mean=round(float(np.mean(vals)), 4),
                              null_max=round(float(max(vals)), 4),
                              excess=round(row["per_window"] - max(vals), 4))
            print("nulls page %-3d %7.4f vs shuffle best %7.4f -> excess %+7.4f"
                  % (page, row["per_window"], max(vals), nulls[tag]["excess"]), flush=True)
            with open(PATH, "w") as fh:
                json.dump(out, fh, indent=2, sort_keys=True)
                fh.write("\n")
        return 0

    pages = l384.m277.parse_master()
    for page in l417.unsolved():
        tag = "%d" % page
        if tag in rows:
            continue
        ct = np.asarray([IDX[c] for c in pages[page - 1] if c in IDX], dtype=np.int64)
        if len(ct) < 40:
            continue
        _sc, key0 = climb(ct, screen, L, restarts=512)
        val, key1 = refine(ct, key0, QLOG, screen)
        text, sc, counts = drift_steps(ct, key1, QLOG, STEPS)
        rows[tag] = dict(page=int(page), len=int(len(ct)), screen_key=l384.translit(np.array(key0)),
                         refined_key=l384.translit(np.array(key1)), per_window=round(float(sc) / max(1, len(ct) - 3), 4),
                         steps={str(k): int(v) for k, v in counts.items()}, text=l384.translit(text))
        print("page %-3d len=%3d per window %7.4f steps %s  %s"
              % (page, len(ct), rows[tag]["per_window"], counts, rows[tag]["refined_key"]), flush=True)
        with open(PATH, "w") as fh:
            json.dump(out, fh, indent=2, sort_keys=True)
            fh.write("\n")
    return 0


if __name__ == "__main__":
    sys.exit(main())
