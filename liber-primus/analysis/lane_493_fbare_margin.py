"""Lane 493: price the F-aware objective before searching on it.

K-INST-105 gave the map a decoder that carries both channels and accounts for the solved pages to 0.995 and 0.997.
That makes it the first objective that is a complete model of the mechanism, so the question lane 483 asked of the
other three has to be asked of it: how far does a true key stand above noise keys under it?

Four cases - clean, the mechanism's own setting (bare-F interrupters at one and a half per cent plus three and a
half per cent dropped), interrupters alone, drops alone - plus the two solved pages, where the fault is real.  The
statistic is the margin over twenty random keys of the same length, per window, against what the zero-inclusive walk
gave on the same cases in lane 483.
"""
import json
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(os.path.dirname(HERE), "src"))
import lane_409_deletions as l409  # noqa: E402
import lane_477_drift_decode as l477  # noqa: E402
import pscreen  # noqa: E402
from lane_492_fbare import decode_fbare  # noqa: E402

sys.path.insert(0, os.path.join(HERE, "..", "..", "src"))
from lp import corpus, gematria as gp  # noqa: E402

N = 29
PATH = os.path.join(HERE, "lane_493_fbare_margin.json")
NOISE = 20


def cases():
    pt = l477.cleartext(240)
    rng = np.random.default_rng(4930)
    key = rng.integers(0, N, size=6)
    spots = set(int(x) for x in rng.choice(len(pt), size=int(0.018 * len(pt)), replace=False))
    out = [("clean", np.asarray(l409.encipher(pt, key, np.random.default_rng(11)), dtype=np.int64), key),
           ("mechanism", np.asarray(l409.encipher(pt, key, np.random.default_rng(12), interrupters=spots,
                                                  drop_rate=0.034), dtype=np.int64), key),
           ("interrupters", np.asarray(l409.encipher(pt, key, np.random.default_rng(13), interrupters=spots),
                                       dtype=np.int64), key),
           ("drops", np.asarray(l409.encipher(pt, key, np.random.default_rng(14), drop_rate=0.034),
                                dtype=np.int64), key)]
    for label, keyword in (("03.jpg", "DIVINITY"), ("14.jpg", "FIRFUMFERENFE")):
        page = corpus.page_by_label(label)
        runes = [ch for ch in page["runes"] if ch in gp.RUNE_TO_IDX]
        ct = np.asarray([gp.RUNE_TO_IDX[ch] for ch in runes], dtype=np.int64)
        out.append((label, ct, [int(x) for x in gp.keyword_to_indices(keyword)]))
    return out


def main():
    out = json.load(open(PATH)) if os.path.exists(PATH) else {}
    rows = out.setdefault("rows", {})
    QLOG = pscreen.mixture()
    rng = np.random.default_rng(4931)
    for name, ct, key in cases():
        if name in rows:
            continue
        true_sc = float(decode_fbare(ct, [int(x) for x in key], QLOG)[1])
        noise = [float(decode_fbare(ct, [int(x) for x in rng.integers(0, N, size=len(key))], QLOG)[1])
                 for _ in range(NOISE)]
        rows[name] = dict(len=int(len(ct)), key_len=len(key), true=round(true_sc, 1),
                          noise_max=round(max(noise), 1), margin=round(true_sc - max(noise), 1),
                          per_window=round((true_sc - max(noise)) / max(1, len(ct) - 3), 3))
        print("%-12s len=%3d true %9.1f noise %9.1f margin %8.1f per window %+6.3f"
              % (name, len(ct), true_sc, max(noise), rows[name]["margin"], rows[name]["per_window"]), flush=True)
        with open(PATH, "w") as fh:
            json.dump(out, fh, indent=2, sort_keys=True)
            fh.write("\n")
    return 0


if __name__ == "__main__":
    sys.exit(main())
