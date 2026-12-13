"""Lane 546: how much score does repair freedom buy, and is that amount material to the bars?

Every read in this map uses decode_stream2, which is allowed to place about 3 % of the positions as repairs.  Allowing
something can only raise a maximised score, so every corpus figure in the record is an upper bound over a strictly
larger model than the plain cipher.  The question this lane answers is arithmetic, not philosophical: how many nats does
that freedom hand out, and is it small next to the gaps the map calls null (2 nats and up) or not?

Two arms, because they answer different failure modes:

  plants with zero repairs   encipher with reps = 0, so the true path contains no repair at all.  If the decoder with
                             repairs enabled still recovers 1.0000, the extra paths are harmless.  If it recovers worse
                             than the constrained decode, the freedom is actively stealing probability mass.
  corpus blocks              decode each block twice, repairs off and repairs on, same stream.  The difference is what
                             the parameter is worth on real data, and it is the number the bars should have been
                             matched against.
"""
import json
import os
import sys
import time

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(ROOT, "src"))
import lane_477_drift_decode as l477  # noqa: E402
import lane_520_families as l520  # noqa: E402
import pscreen  # noqa: E402
from lane_519_stream_repair import encode_stream  # noqa: E402
from lane_519b_stream import decode_stream2  # noqa: E402

OUT = os.path.join(HERE, "lane_546_repair_value.json")
BLOCKS = [16, 22, 27, 45, 48, 65, 67, 72]


def per_window(score, n):
    return float(score) / max(1, n - 3)


def main():
    QLOG = pscreen.mixture()
    out = {"plants": {}, "blocks": {}}
    t0 = time.time()

    # ---- arm 1: plants whose true path has no repair at all
    pt = np.asarray(l477.cleartext(2400), dtype=np.int64)[:240]
    st = np.asarray(l520.family_stream("mt19937", 0, 2400), dtype=np.int64)[:900]
    for reps in (0.0, 0.85):
        ct, repairs = encode_stream(pt, st, reps=reps, seed=546)
        for tag, cap in (("repairs off", 0), ("repairs on", None)):
            text, score, nr = decode_stream2(ct, st, QLOG, max_repairs=cap)
            rec = float(np.mean(text == pt))
            out["plants"]["reps%.2f/%s" % (reps, tag)] = dict(planted=len(repairs), found=int(nr),
                                                             recovery=round(rec, 4),
                                                             per_window=round(per_window(score, len(ct)), 4))
            print("plant reps=%.2f  %-12s planted %2d found %2d recovery %.4f  per window %8.4f"
                  % (reps, tag, len(repairs), nr, rec, per_window(score, len(ct))), flush=True)

    # ---- arm 2: corpus blocks, same stream, the parameter switched
    pages = l520.pages_ct()
    for page in BLOCKS:
        if page not in pages:
            continue
        ct = np.asarray(pages[page], dtype=np.int64)
        n = len(ct)
        stream = np.asarray(l520.family_stream("mt19937", 0, n + 400), dtype=np.int64)
        row = {}
        for tag, cap in (("repairs off", 0), ("repairs on", None)):
            _, score, nr = decode_stream2(ct, stream, QLOG, max_repairs=cap)
            row[tag] = dict(per_window=round(per_window(score, n), 4), repairs=int(nr))
        row["gain_nats"] = round((row["repairs on"]["per_window"] - row["repairs off"]["per_window"]), 4)
        row["n"] = int(n)
        out["blocks"][str(page)] = row
        print("page %-2d n=%-4d  repairs off %8.4f  repairs on %8.4f  gain %+.4f (%d repairs placed)"
              % (page, n, row["repairs off"]["per_window"], row["repairs on"]["per_window"],
                 row["gain_nats"], row["repairs on"]["repairs"]), flush=True)

    gains = [r["gain_nats"] for r in out["blocks"].values()]
    out["summary"] = dict(blocks=len(gains), gain_median=round(sorted(gains)[len(gains) // 2], 4),
                          gain_max=round(max(gains), 4), gain_min=round(min(gains), 4),
                          null_gaps_are_at_least=2.0, seconds=round(time.time() - t0, 1))
    print("\ngain median %+.4f  max %+.4f  min %+.4f  - compare with null gaps of 2 nats and up"
          % (out["summary"]["gain_median"], out["summary"]["gain_max"], out["summary"]["gain_min"]))
    json.dump(out, open(OUT, "w"), indent=2, sort_keys=True)
    print("wrote", OUT)


if __name__ == "__main__":
    main()
