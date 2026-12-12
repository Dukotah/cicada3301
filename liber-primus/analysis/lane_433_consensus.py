"""Lane 433: read the pools by consensus, so a weak signal has to survive four instruments at once.

Each pool was built by one statistic, the four-window mean, and a key can reach that pool by fitting part of a page - K-INST-55's
partial fits.  A weak but real key would have a different signature: it would also read well when the page is read in eight
windows, and when the phases are constrained to a drifting path, and it would decode to words.  Those four instruments fail on
different keys, so a candidate that ranks high on all of them at once is not something the pool's own screen produces by
accident - and the price of asking is a few seconds a page.

The bar is measured, not assumed: the same four ranks are computed for random keys, and the best consensus a random key reaches
is what a pool's best has to beat.
"""
import glob
import json
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(os.path.dirname(HERE), "src"))
import cscreen  # noqa: E402
import lane_384_phrase_keys as l384  # noqa: E402
import lane_388_interrupters as l388  # noqa: E402
import pscreen  # noqa: E402
from lane_293_certificate import lexicon  # noqa: E402
from lane_301_phrase_certificate import phrase_score  # noqa: E402

N = 29
L = 6
IDX = l384.IDX
NULL = 4000


def stats(ct, keys, QLOG):
    return {
        "mean4": cscreen.scores(ct, keys, QLOG, windows=4, spans=((0, 2), (2, 4))),
        "mean8": cscreen.scores(ct, keys, QLOG, windows=8, spans=((0, 4), (4, 8))),
        "path4": cscreen.scores_path(ct, keys, QLOG, windows=4, slack=3),
        "path8": cscreen.scores_path(ct, keys, QLOG, windows=8, slack=3),
    }


def zs(sample, ref):
    mu = {k: float(v.mean()) for k, v in ref.items()}
    sd = {k: float(v.std()) for k, v in ref.items()}
    return {k: (v - mu[k]) / max(1e-9, sd[k]) for k, v in sample.items()}


def main():
    QLOG = pscreen.mixture()
    lex = lexicon()
    pages = l384.m277.parse_master()
    rng = np.random.default_rng(433)
    out = {"null": NULL, "pages": []}
    for path in sorted(glob.glob(os.path.join(HERE, "lane_417_page*_shard0.json"))):
        try:
            st = json.load(open(path))
        except Exception:
            continue
        if not st.get("complete") or not st.get("pool"):
            continue
        page = st["page"]
        ct = np.asarray([IDX[c] for c in pages[page - 1] if c in IDX], dtype=np.int64)
        pool_idx = np.array([int(i) for i, _ in st["pool"]], dtype=np.int64)
        keys = np.stack(np.unravel_index(pool_idx, (N,) * L), axis=1).astype(np.int32)
        rand = rng.integers(0, N, size=(NULL, L)).astype(np.int32)
        ref = stats(ct, rand, QLOG)
        got = zs(stats(ct, keys, QLOG), ref)
        null_z = zs(ref, ref)
        consensus = np.minimum(np.minimum(got["mean4"], got["mean8"]), np.minimum(got["path4"], got["path8"]))
        best = int(np.argmax(consensus))
        null_consensus = np.minimum(np.minimum(null_z["mean4"], null_z["mean8"]),
                                    np.minimum(null_z["path4"], null_z["path8"]))
        key = [int(x) for x in keys[best]]
        txt = l384.translit(l388.decode_skip(ct, key, 0, -1, set()))
        cov = float(phrase_score(txt, lex)["covered"])
        rec = {"page": page, "len": int(len(ct)), "key": l384.translit(np.array(key)),
               "consensus_z": round(float(consensus[best]), 2),
               "z": {k: round(float(v[best]), 2) for k, v in got.items()},
               "null_best_consensus": round(float(null_consensus.max()), 2),
               "coverage": round(cov, 3), "text": txt[:70]}
        out["pages"].append(rec)
        print("page %-4s key %-9s consensus %6.2f (mean4 %5.2f mean8 %5.2f path4 %5.2f path8 %5.2f) null best %5.2f cov %.3f"
              % (page, rec["key"], rec["consensus_z"], rec["z"]["mean4"], rec["z"]["mean8"], rec["z"]["path4"],
                 rec["z"]["path8"], rec["null_best_consensus"], cov), flush=True)
    if out["pages"]:
        top = max(out["pages"], key=lambda r: r["consensus_z"])
        out["best"] = top
        print("\nbest consensus over the pools: page %s key %s at %.2f, against a random-key best of about %.2f"
              % (top["page"], top["key"], top["consensus_z"], top["null_best_consensus"]), flush=True)
    json.dump(out, open(os.path.join(HERE, "lane_433_consensus.json"), "w"), indent=1)
    return 0


if __name__ == "__main__":
    sys.exit(main())
