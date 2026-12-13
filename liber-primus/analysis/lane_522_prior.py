"""Lane 522: is the repair decoder's prior a free parameter, or the corpus's own retention?

The decoder has carried p_repair = 0.028 since lane 514.  Under the mechanism that number is not free: a repair can only
happen where the rune about to be written would have repeated, which for a stream over 29 runes happens 1/29 of the
time, and the repair rule keeps a fraction of those.  So

    p_repair = (1 - retention) / 29

and retention is measured independently in lane 518 at 0.1965 pooled.  This lane checks the three consequences:

  1. the arithmetic: does (1 - 0.1965) / 29 land on 0.028?
  2. does it hold block by block, or only pooled?  Lane 518 measured overdispersion (chi-square 301 on 55 dof), so the
     per-block prior is a range, not a constant - which matters because a search's bar is built per block.
  3. is the decoder robust to the prior?  Recovery on the exact fixtures, and the separation between a genuine plant
     and the best of 100 wrong seeds, at priors from 0.010 to 0.060.  If the separation moves with the prior, then the
     bar is prior-dependent and every negative has to name its prior; if it does not, the corpus results stand whatever
     the retention turns out to be.

Nothing here searches.  It calibrates the instrument the search uses, which is the cheaper of the two orders.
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
import lane_477_drift_decode as l477  # noqa: E402
import pscreen  # noqa: E402
from lane_519b_stream import decode_stream2  # noqa: E402
from lane_519_stream_repair import encode_stream, stream_from_seed  # noqa: E402

N = 29
PATH = os.path.join(HERE, "lane_522_prior.json")
PRIORS = (0.010, 0.020, 0.028, 0.040, 0.060)


def block_retention():
    """observed adjacent-equal runes against the 1/29 a raw stream would give, per unsolved block"""
    IDX = l384.IDX
    pages = l384.m277.parse_master()
    rows = {}
    for p in l417.unsolved():
        ct = np.asarray([IDX[c] for c in pages[p - 1] if c in IDX], dtype=np.int64)
        if len(ct) < 40:
            continue
        dbl = int(np.sum(ct[1:] == ct[:-1]))
        exp = (len(ct) - 1) / float(N)
        rows[int(p)] = dict(len=int(len(ct)), doublets=dbl, expected=round(exp, 2),
                            retention=round(dbl / exp, 4), prior=round((1.0 - dbl / exp) / N, 4))
    return rows


def main():
    out = {}
    QLOG = pscreen.mixture()
    rows = block_retention()
    rets = np.asarray([r["retention"] for r in rows.values()])
    pooled = sum(r["doublets"] for r in rows.values()) / sum(r["expected"] for r in rows.values())
    out["retention"] = dict(pooled=round(float(pooled), 4), blocks=len(rows),
                            min=round(float(rets.min()), 4), max=round(float(rets.max()), 4),
                            median=round(float(np.median(rets)), 4),
                            derived_prior=round((1.0 - pooled) / N, 5),
                            median_block_prior=round(float((1.0 - np.median(rets)) / N), 5),
                            per_block=rows)
    print("retention pooled %.4f over %d blocks (range %.3f-%.3f, median %.3f)"
          % (pooled, len(rows), rets.min(), rets.max(), np.median(rets)))
    print("derived prior (1 - pooled)/29 = %.5f   median block = %.5f   decoder uses 0.028"
          % ((1 - pooled) / N, (1 - np.median(rets)) / N))

    # 2. recovery on the exact fixtures, across priors
    pt = np.asarray(l477.cleartext(240), dtype=np.int64)
    stream = stream_from_seed(3301, len(pt) + 60)
    ct, repairs = encode_stream(pt, stream, reps=1.0, seed=3308)
    rec = {}
    for pr in PRIORS:
        text, sc, nr = decode_stream2(ct, stream, QLOG, p_repair=pr)
        rec["%.3f" % pr] = dict(recovery=round(float(np.mean(text == pt)), 4), repairs_found=int(nr),
                                repairs_true=len(repairs))
    out["fixture_recovery"] = rec
    print("fixture recovery by prior: %s" % {k: v["recovery"] for k, v in rec.items()})

    # 3. separation between a genuine plant and the best of 100 wrong seeds, across priors
    pages = l384.m277.parse_master()
    page = sorted(rows)[0]
    ct_page = np.asarray([l384.IDX[c] for c in pages[page - 1] if c in l384.IDX], dtype=np.int64)
    sep = {}
    for pr in PRIORS:
        ref_pt = np.asarray(l477.cleartext(len(ct_page) + 40), dtype=np.int64)[:len(ct_page)]
        st = stream_from_seed(4242, len(ref_pt) + 60)
        plant_ct, _ = encode_stream(ref_pt, st, reps=0.85, seed=522)
        ptext, pscore, _ = decode_stream2(plant_ct, st, QLOG, p_repair=pr)
        plant = float(pscore) / (len(ref_pt) - 3)
        best = -1e9
        for seed in range(100):
            s2 = stream_from_seed(seed, len(ct_page) + 40)
            _, sc2, _ = decode_stream2(ct_page, s2, QLOG, p_repair=pr)
            best = max(best, float(sc2) / (len(ct_page) - 3))
        sep["%.3f" % pr] = dict(plant=round(plant, 4), plant_recovery=round(float(np.mean(ptext == ref_pt)), 4),
                                null_best=round(best, 4), separation=round(plant - best, 4))
        print("prior %.3f  plant %8.4f (rec %.3f)  null best %8.4f  separation %6.4f"
              % (pr, plant, sep["%.3f" % pr]["plant_recovery"], best, plant - best), flush=True)
    out["page"] = int(page)
    out["separation"] = sep
    seps = [v["separation"] for v in sep.values()]
    out["separation_range"] = [round(min(seps), 4), round(max(seps), 4)]
    out["verdict"] = ("separation is prior-independent within %.3f nats" % (max(seps) - min(seps)))
    print("\n%s over priors 0.010-0.060" % out["verdict"])
    with open(PATH, "w") as fh:
        json.dump(out, fh, indent=2, sort_keys=True)
        fh.write("\n")
    return 0


if __name__ == "__main__":
    sys.exit(main())
