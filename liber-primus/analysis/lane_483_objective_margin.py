"""Lane 483: which objective should the corpus search use, given which channel the pages carry?

K-INST-96 found the two channels separable and the solved pages carrying the no-advance one, while lane 480's
corpus search is running the forward-only likelihood.  Before re-running anything, the objective itself has to be
priced: an objective is only worth searching on if a true key stands clear of noise keys under it, and the answer
depends on which fault the page has.

So four cases, three objectives, twenty noise keys each.  The cases cover the mechanism's own settings - clean,
three and a half per cent dropped, one and a half per cent of bare-F interrupters, and both - plus the two solved
pages, where the fault is real and known.  The measurement is the margin: the true key's score minus the best of
twenty random keys, under steps {1,2,3}, {0,1,2} and the union {0,1,2,3}.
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
from lane_482_zero_step import drift_steps  # noqa: E402

sys.path.insert(0, os.path.join(HERE, "..", "..", "src"))
from lp import corpus, gematria as gp, ciphers  # noqa: E402

N = 29
PATH = os.path.join(HERE, "lane_483_objective_margin.json")
STEPSETS = {"forward": (1, 2, 3), "zero": (0, 1, 2), "union": (0, 1, 2, 3)}
NOISE = 20


def cases():
    pt = l477.cleartext(240)
    rng = np.random.default_rng(4830)
    key = rng.integers(0, N, size=6)
    out = []
    ct = np.asarray(l409.encipher(pt, key, np.random.default_rng(1)), dtype=np.int64)
    out.append(("clean", ct, [int(x) for x in key]))
    dropped = set(int(x) for x in rng.choice(len(pt), size=int(0.034 * len(pt)), replace=False))
    ct = np.asarray(l409.encipher(pt, key, np.random.default_rng(2), drop_rate=0.034), dtype=np.int64)
    out.append(("drops 3.4%", ct, [int(x) for x in key]))
    spots = set(int(x) for x in rng.choice(len(pt), size=int(0.018 * len(pt)), replace=False))
    ct = np.asarray(l409.encipher(pt, key, np.random.default_rng(3), interrupters=spots), dtype=np.int64)
    out.append(("interrupters 1.8%", ct, [int(x) for x in key]))
    ct = np.asarray(l409.encipher(pt, key, np.random.default_rng(4), interrupters=spots, drop_rate=0.034),
                    dtype=np.int64)
    out.append(("both", ct, [int(x) for x in key]))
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
    rng = np.random.default_rng(4831)
    for name, ct, key in cases():
        for sname, steps in STEPSETS.items():
            tag = "%s|%s" % (name, sname)
            if tag in rows:
                continue
            true_sc = float(drift_steps(ct, key, QLOG, steps, p=0.05)[1])
            noise = [float(drift_steps(ct, [int(x) for x in rng.integers(0, N, size=len(key))], QLOG, steps,
                                       p=0.05)[1]) for _ in range(NOISE)]
            rows[tag] = dict(case=name, steps=sname, len=int(len(ct)), key_len=len(key),
                             true=round(true_sc, 1), noise_max=round(max(noise), 1),
                             margin=round(true_sc - max(noise), 1),
                             per_window=round((true_sc - max(noise)) / max(1, len(ct) - 3), 3))
            print("%-20s %-8s len=%3d true %9.1f noise %9.1f margin %8.1f per window %+6.3f"
                  % (name, sname, len(ct), true_sc, max(noise), rows[tag]["margin"], rows[tag]["per_window"]),
                  flush=True)
            with open(PATH, "w") as fh:
                json.dump(out, fh, indent=2, sort_keys=True)
                fh.write("\n")
    return 0


if __name__ == "__main__":
    sys.exit(main())
