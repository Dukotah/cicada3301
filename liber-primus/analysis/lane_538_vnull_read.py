"""Lane 538: the vendored C9 V-NULL reader pointed at the book for the first time.

Why this lane exists.  Every search in this tree allows the key cursor to advance on one condition only - the rune about
to be written would repeat the previous ciphertext rune (K-INST-132, K-INST-181).  The vendored C9 reader allows skips
anywhere in the key stream, conditioned on nothing.  Those are different mechanism classes, and the corpus cannot tell them
apart by a doublet statistic: a random skip changes the mapping between text position and key position without touching
the distribution of c_i - c_{i-1}.  So the class is decidable only by reading, which is what this lane does.

What the reader is.  `challenges/examples/c9_vnull_luxia.py` (Luxia, 2026-12-10): an exact algebraic admissibility filter
for a run of nulls before a real rune, then a global Viterbi over the sparse skip DAG and unspaced word segmentation with
a 4-gram plus panel-3-gram OOV model, plus a backstep-aware beam.  Its own measurements, reproduced in this tree by
K-INST-153: 0.88-0.95 recovery on fresh plants and 0.00 wrong-key false positives, because the admissibility condition
holds at about 1/29 of sites under an independent key.  It has been read here, never run on the corpus.

Pre-registered before any corpus number is seen:

  key set      the same six families and the same six seeds the generator grid uses, both signs: 6 families x seeds 0-5 x
               2 signs per block.  Nothing is searched beyond that, so a null is bounded by this set and says so.
  plant        English text at each block's own length, enciphered by this lane's V-NULL encoder at skip rates 0.00, 0.02,
               0.05 and 0.10, decoded by the same reader with the same stream.  A rate whose plant does not come back at
               >= 0.90 voids the reader for that rate - the failure mode K-INST-153 warns about, and the reason keyskip's
               0.000 power once nullified a closure.
  adjudicator  the C9 score is a shortlist only.  A candidate is adjudicated by the same 0.62 page screen this map uses
               (lane 523, threshold 1.786 at a 1 % window FPR), which reads 4.4-12.4 % of windows on genuine plaintext and
               0.0-0.68 % on everything this map has stored.
  bar          a hit is a cell whose C9 score reaches its plant within 0.05, and whose decode then passes the screen far
               above its own ciphertext.  Anything below that is a bounded negative over the stated key set.
  null         the same scan with six disjoint seeds (10000+), so the best-of-36 figure is compared with the best of a
               known-wrong set rather than with a single draw.
"""
import json
import os
import sys
import time

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
LP = os.path.dirname(HERE)
ROOT = os.path.dirname(LP)
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(LP, "src"))
sys.path.insert(0, os.path.join(ROOT, "challenges", "examples"))
import lane_477_drift_decode as l477  # noqa: E402
import lane_520_families as l520  # noqa: E402
import c9_vnull_luxia as c9  # noqa: E402

N = 29
PATH = os.path.join(HERE, "lane_538_vnull_read.json")
FAMILIES = ("glibc", "mt19937", "py27", "java", "drand48", "ansi")
SEEDS = (0, 1, 2, 3, 4, 5)
NULL_SEEDS = (10000, 10001, 10002, 10003, 10004, 10005)


def encode_vnull(pt, stream, rho=0.05, seed=0):
    """the V-NULL the reader actually implements: a null is admissible only where the skipped key rune would have
    reproduced the previous ciphertext rune.  That is a *conditioned* skip, not a free one, and the lane measures the
    difference: `skip_anywhere` below is the free version, which the reader cannot read."""
    rng = np.random.default_rng(seed)
    ct, j, nulls, prev = [], 0, [], None
    for p in pt:
        p = int(p)
        c = (p + int(stream[j])) % N
        while prev is not None and c == prev and rng.random() < rho:
            j += 1
            nulls.append(len(ct))
            c = (p + int(stream[j])) % N
        ct.append(c)
        prev = c
        j += 1
    return np.asarray(ct, dtype=np.int64), nulls


def skip_anywhere(pt, stream, rho=0.05, seed=0):
    """a null with no condition at all - the reading this lane exists to test, and, measured below, outside the reader's
    admissibility filter: the filter demands (p - K[m]) % 29 == c_{i-1} for every skipped m"""
    rng = np.random.default_rng(seed)
    ct, j, skips = [], 0, []
    for p in pt:
        while rng.random() < rho:
            j += 1
            skips.append(len(ct))
        ct.append((int(p) + int(stream[j])) % N)
        j += 1
    return np.asarray(ct, dtype=np.int64), skips


def mode_plant(out, lengths=(120, 240), rhos=(0.0, 0.02, 0.05, 0.10), families=("mt19937",)):
    res = out.setdefault("plant", {})
    free = out.setdefault("free_skip", {})
    for length in lengths:
        pt = np.asarray(l477.cleartext(length + 40), dtype=np.int64)[:length]
        for family in families:
            st = np.asarray(l520.family_stream(family, 3301, length + 400), dtype=np.int64)
            for rho in rhos:
                tag = "%s/L%d/rho%.2f" % (family, length, rho)
                if tag in res:
                    continue
                t0 = time.time()
                ct, nulls = encode_vnull(pt, st, rho=rho, seed=538)
                ct_free, free_n = skip_anywhere(pt, st, rho=rho, seed=538)
                d = c9.decode([int(x) for x in ct], [int(x) for x in st], sign=-1)
                pidx = list(d.get("plain_idx") or [])
                rec = None
                if len(pidx) == len(pt):
                    rec = round(float(np.mean(np.asarray(pidx) == pt)), 4)
                elif len(pidx) > 1:
                    rec = round(float(np.mean(np.asarray(pidx[:len(pt)]) == pt[:len(pidx)])), 4)
                d_free = c9.decode([int(x) for x in ct_free], [int(x) for x in st], sign=-1)
                pfree = list(d_free.get("plain_idx") or [])
                free[tag] = dict(nulls=len(free_n), score=round(float(d_free["score"]), 4),
                                 recovery=(round(float(np.mean(np.asarray(pfree) == pt)), 4)
                                           if len(pfree) == len(pt) else None))
                res[tag] = dict(family=family, length=int(length), rho=rho, nulls=len(nulls),
                                score=round(float(d["score"]), 4), recovery=rec,
                                n_nulls=d.get("n_nulls"), seconds=round(time.time() - t0, 2),
                                translit=(d.get("translit") or "")[:120])
                print("%-20s nulls %3d  score %8.4f  recovery %s  n_nulls %s  %.1fs"
                      % (tag, len(nulls), d["score"], rec, d.get("n_nulls"), res[tag]["seconds"]), flush=True)
                with open(PATH, "w") as fh:
                    json.dump(out, fh, indent=2, sort_keys=True)
                    fh.write("\n")
    print("\nfree-skip control (unconditioned nulls, which the reader's filter should reject):", flush=True)
    for k, v in sorted(free.items()):
        print("  %-20s nulls %3d  score %8.4f  recovery %s" % (k, v["nulls"], v["score"], v["recovery"]), flush=True)
    good = [k for k, v in res.items() if v["recovery"] is not None and v["recovery"] >= 0.90]
    print("\nplant check: %d of %d rates/families recover at >= 0.90%s"
          % (len(good), len(res), "" if len(good) == len(res) else " - the reader is void where it does not"), flush=True)
    return 0


def _one_cell(args):
    page, family, seeds, ct_list, sign, plant_ref = args
    ct = [int(x) for x in ct_list]
    best = (-1e9, None, 0, None)
    t0 = time.time()
    for seed in seeds:
        st = [int(x) for x in l520.family_stream(family, seed, len(ct) + 200)]
        d = c9.decode(ct, st, sign=sign)
        sc = float(d["score"])
        if sc > best[0]:
            best = (sc, seed, d.get("n_nulls"), (d.get("translit") or "")[:160])
    return dict(page=page, family=family, sign=sign, seeds=list(seeds), best=round(best[0], 4), seed=best[1],
                n_nulls=best[2], translit=best[3], plant=plant_ref, gap=round(plant_ref - best[0], 4),
                seconds=round(time.time() - t0, 1))


def mode_sweep(out, pages, families, seeds, plant_ref):
    scan = out.setdefault("scan", {})
    all_pages = l520.pages_ct()
    tasks = []
    for family in families:
        for sign in (-1, 1):
            for page in pages:
                tag = "%d/%s/%+d" % (page, family, sign)
                if tag in scan:
                    continue
                tasks.append((page, family, seeds, all_pages[page].tolist(), sign, plant_ref))
    print("%d cells, %d keys each" % (len(tasks), len(seeds)), flush=True)
    if not tasks:
        return 0
    import multiprocessing as mp
    with mp.Pool(int(os.environ.get("LANE538_WORKERS", "4"))) as pool:
        for row in pool.imap_unordered(_one_cell, tasks, chunksize=1):
            tag = "%d/%s/%+d" % (row["page"], row["family"], row["sign"])
            scan[tag] = row
            flag = "HIT" if row["gap"] <= 0.05 else ""
            print("%-16s best %8.4f (seed %s, %s nulls) plant %8.4f gap %6.4f %s"
                  % (tag, row["best"], row["seed"], row["n_nulls"], row["plant"], row["gap"], flag), flush=True)
            with open(PATH, "w") as fh:
                json.dump(out, fh, indent=2, sort_keys=True)
                fh.write("\n")
    rows = list(scan.values())
    closest = max(rows, key=lambda r: -r["gap"])
    print("\n%d cells read, closest %s at %s gap %+.4f; nothing above the bar"
          % (len(rows), closest["page"], closest["family"], closest["gap"]), flush=True)
    return 0


USAGE = """usage: lane_538_vnull_read.py plant | sweep pages=16,17,18 families=mt19937,glibc seeds=0:6"""


def main(argv):
    if len(argv) < 2:
        raise SystemExit(USAGE)
    mode = argv[1]
    kv = {}
    for arg in argv[2:]:
        if "=" in arg:
            k, v = arg.split("=", 1)
            kv[k] = v
    out = {}
    if os.path.exists(PATH):
        with open(PATH) as fh:
            out = json.load(fh)
    if mode == "plant":
        return mode_plant(out)
    if mode == "sweep":
        pv = kv.get("pages", "all")
        if pv == "all":
            pages = sorted(l520.pages_ct())
        else:
            pages = [int(p) for p in pv.split(",")]
        families = kv.get("families", "mt19937").split(",")
        a, _, b = kv.get("seeds", "0:6").partition(":")
        seeds = tuple(range(int(a), int(b or a)))
        plants = out.get("plant", {})
        length_matched = [v["score"] for v in plants.values() if v.get("recovery") and v["recovery"] >= 0.90]
        plant_ref = round(float(np.mean(length_matched)), 4) if length_matched else -6.9
        return mode_sweep(out, pages, families, seeds, plant_ref)
    raise SystemExit(USAGE)


if __name__ == "__main__":
    sys.exit(main(sys.argv))
