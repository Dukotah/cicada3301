"""Lane 439: page 55 came out of the corpus climb as its highest score and its largest excess - look harder.

The corpus climb of lane 438 put every block between -19.9 and -19.3 against its own shuffled control, except master block 55:
-18.479 with an excess of +1.011, the highest climb value in the corpus and the largest excess.  A block that carried a six-rune
key would exceed its control by several units, so this is not a hit - but it is the one place where the cheap screen is worth
spending the expensive one.

Here the climb is deepened (eight thousand restarts, ten sweeps) and run against five independent shuffles, then the best key is
decoded with the rotation search and read by the lexicon: the same two questions the sweep answers, asked of one page and with
more force.
"""
import json
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(os.path.dirname(HERE), "src"))
import cscreen  # noqa: E402
import lane_384_phrase_keys as l384  # noqa: E402
import lane_437_climb as l437  # noqa: E402
import pscreen  # noqa: E402
import repair as repair_mod  # noqa: E402
from lane_293_certificate import lexicon  # noqa: E402
from lane_301_phrase_certificate import phrase_score  # noqa: E402

N = 29
IDX = l384.IDX
PAGE = 55
RESTARTS = 8192
SWEEPS = 10


def main():
    QLOG = pscreen.mixture()
    lex = lexicon()
    pages = l384.m277.parse_master()
    ct = np.asarray([IDX[c] for c in pages[PAGE - 1] if c in IDX], dtype=np.int64)
    print("master block %d, %d runes" % (PAGE, len(ct)), flush=True)
    val, key = l437.climb(ct, 6, QLOG, restarts=RESTARTS, sweeps=SWEEPS, seed=439)
    print("deep climb: %.3f  key %s" % (val, l384.translit(np.array(key))), flush=True)
    ctrls = []
    for s in range(5):
        shuffled = ct.copy()
        np.random.default_rng(5000 + s).shuffle(shuffled)
        c, ck = l437.climb(shuffled, 6, QLOG, restarts=RESTARTS, sweeps=SWEEPS, seed=439 + s)
        ctrls.append(round(c, 3))
        print("  control %d: %.3f" % (s, c), flush=True)
    rep = repair_mod.best_repair(ct, [int(x) for x in key], QLOG, max_skip=10)
    cov = float(phrase_score(rep["text"], lex)["covered"])
    print("decoded: rot %d skips %s quad %.3f coverage %.3f" % (rep["rot"], rep["skips"], rep["quad"], cov), flush=True)
    print("  %s" % rep["text"][:100], flush=True)
    out = {"page": PAGE, "len": int(len(ct)), "climb": round(val, 3), "key": l384.translit(np.array(key)),
           "controls": ctrls, "control_mean": round(float(np.mean(ctrls)), 3),
           "excess": round(val - float(np.mean(ctrls)), 3),
           "repair": {"rot": rep["rot"], "skips": rep["skips"], "quad": round(rep["quad"], 3), "coverage": round(cov, 3),
                      "text": rep["text"][:200]}}
    json.dump(out, open(os.path.join(HERE, "lane_439_deep55.json"), "w"), indent=1)
    return 0


if __name__ == "__main__":
    sys.exit(main())
