"""Lane 539: the continuous-offset read, at the offsets continuity actually implies.

Why this lane exists.  Lane 536 measured the *phase* dimension - offsets 0 to 28 of each page's stream - and found
nothing that a known-wrong stream does not also get (K-INST-180).  That is not the continuity hypothesis.  If the body's
stream runs continuously, page N starts at the number of runes consumed before it, which for this corpus is 0, 262, 528,
729, 946 and so on to about 12 956 - an offset in the thousands, unreachable by any phase sweep and never tested.

An outside audit's addendum (intake 6, section B) reports exactly this run: 896 cells over 4 families, 2 variants and 2
modes with 24 seeds, "no near miss, minimum gap 1.44 nats at page 65, median 2.45".  Its artifacts are not in this tree
(`analysis/aud_*` does not exist), so by this file's own rule the figure is unverified until reproduced here.

Pre-registered before the numbers are seen:

  offsets     cumulative rune counts over the unsolved blocks in book order, computed from the transcript; page mode is
              offset 0 for every block, which is what lanes 520 and 536 test.
  plant       the same instrument's plant at the block's own length (lane 520's plant_reference).  Power is
              offset-invariant - 12 of 12 plants at offsets 0-28 recover at >= 0.9958 (K-INST-179) - so a plant taken at
              offset 0 certifies the decoder at a cumulative offset too.
  bar         a cell is a hit if its best per-window score reaches its own plant within 0.05.  Nothing closer than that is
              reported as anything but a null with a gap.
  null        the same cell count on a stream known not to be the key (disjoint seeds), so "the best of 24 seeds" is
              compared with the best of 24 known-wrong seeds rather than with a single draw.
  verdict     if the continuous mode is no better than the page mode, the two readings are indistinguishable on this data
              and both are bounded negatives; if it is better, the gap is a lead and is reported as one.
"""
import json
import os
import statistics
import sys
import time

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(os.path.dirname(HERE), "src"))
import lane_520_families as l520  # noqa: E402
import pscreen  # noqa: E402
from lane_519b_stream import decode_stream2  # noqa: E402

PATH = os.path.join(HERE, "lane_539_continuous_offset.json")
FAMILIES = ("glibc", "mt19937", "py27", "drand48")


def cumulative_offsets(all_pages):
    out, run = {}, 0
    for page in sorted(all_pages):
        out[page] = run
        run += int(len(all_pages[page]))
    return out, run


def win(score, n):
    return float(score) / max(1, n - 3)


def _cell(args):
    page, family, variant, mode, seeds, ct_list, offset, plant = args
    QLOG = pscreen.mixture()
    ct = np.asarray(ct_list, dtype=np.int64)
    best = (-1e9, None)
    t0 = time.time()
    for seed in seeds:
        st = np.asarray(l520.family_stream(family, seed, len(ct) + offset + 40, variant), dtype=np.int64)
        _, sc, _ = decode_stream2(ct, st[offset:offset + len(ct)], QLOG)
        w = win(sc, len(ct))
        if w > best[0]:
            best = (w, seed)
    return dict(page=int(page), family=family, variant=variant, mode=mode, offset=int(offset), len=int(len(ct)),
                seeds=list(seeds), best=round(best[0], 4), seed=best[1], plant=plant,
                gap=round(plant - best[0], 4), seconds=round(time.time() - t0, 1))


def mode_read(out, families, seeds, modes, pages):
    res = out.setdefault("cells", {})
    all_pages = l520.pages_ct()
    cum, total = cumulative_offsets(all_pages)
    out["cumulative"] = {str(k): v for k, v in cum.items()}
    out["body_runes"] = total
    QLOG = pscreen.mixture()
    plants = {}
    tasks = []
    for page in pages:
        if page not in all_pages:
            continue
        L = len(all_pages[page])
        if L not in plants:
            ref = l520.plant_reference(QLOG, L)
            plants[L] = ref["per_window"]
            print("plant L=%d: recovery %.4f per_window %8.4f" % (L, ref["recovery"], ref["per_window"]), flush=True)
        for family in families:
            for variant in ("raw",):
                for mode in modes:
                    tag = "%d/%s/%s/%s" % (page, family, variant, mode)
                    if tag in res:
                        continue
                    off = 0 if mode == "page" else cum[page]
                    tasks.append((page, family, variant, mode, seeds, all_pages[page].tolist(), off, plants[L]))
    out.setdefault("plants", {}).update({str(k): v for k, v in plants.items()})
    print("%d cells, %d seeds each" % (len(tasks), len(seeds)), flush=True)
    if not tasks:
        return 0
    import multiprocessing as mp
    with mp.Pool(int(os.environ.get("LANE539_WORKERS", "3"))) as pool:
        for row in pool.imap_unordered(_cell, tasks, chunksize=1):
            tag = "%d/%s/%s/%s" % (row["page"], row["family"], row["variant"], row["mode"])
            res[tag] = row
            if row["gap"] <= 0.05:
                print("HIT %-28s best %8.4f plant %8.4f gap %+.4f" % (tag, row["best"], row["plant"], row["gap"]),
                      flush=True)
            with open(PATH, "w") as fh:
                json.dump(out, fh, indent=2, sort_keys=True)
                fh.write("\n")
    rows = list(res.values())
    for mode in modes:
        sub = [r for r in rows if r["mode"] == mode]
        if sub:
            print("mode %-5s: %d cells, gap min %+.4f median %+.4f"
                  % (mode, len(sub), min(r["gap"] for r in sub), statistics.median([r["gap"] for r in sub])))
    print("total %d cells, closest %s gap %+.4f"
          % (len(rows), max(rows, key=lambda r: -r["gap"])["page"], max(r["gap"] for r in rows) * -1), flush=True)
    return 0


def main(argv):
    if len(argv) < 2:
        raise SystemExit("usage: lane_539_continuous_offset.py read families=glibc,mt19937 seeds=0:6 "
                         "modes=page,cont pages=all")
    kv = {}
    for arg in argv[2:]:
        if "=" in arg:
            k, v = arg.split("=", 1)
            kv[k] = v
    out = {}
    if os.path.exists(PATH):
        with open(PATH) as fh:
            out = json.load(fh)
    families = kv.get("families", "glibc,mt19937").split(",")
    modes = kv.get("modes", "page,cont").split(",")
    a, _, b = kv.get("seeds", "0:6").partition(":")
    seeds = tuple(range(int(a), int(b or a)))
    all_pages = sorted(l520.pages_ct())
    pages = all_pages if kv.get("pages", "all") == "all" else [int(p) for p in kv["pages"].split(",")]
    return mode_read(out, families, seeds, modes, pages)


if __name__ == "__main__":
    sys.exit(main(sys.argv))
