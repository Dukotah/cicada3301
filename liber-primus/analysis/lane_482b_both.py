"""Lane 482b: the combined step set - interrupters and deletions in one walk.

Lane 482 found the two channels separate cleanly: on the two real solved pages a model allowing a no-advance
step reads better (0.968 and 0.985 against 0.956 and 0.976), while on a fixture whose fault really is dropped
runes the forward-only model reads better (0.969 against 0.956).  So the book carries both, and the stage-four
decoder should allow both at once: steps zero to three, each with its prior.  This lane runs that union on the
same three cases.
"""
import json
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(os.path.dirname(HERE), "src"))
import pscreen  # noqa: E402
from lane_365_decoder_on_real import NAMES  # noqa: E402
from lane_482_zero_step import PATH as PATH482, drift_steps, overlap_of  # noqa: E402

sys.path.insert(0, os.path.join(HERE, "..", "..", "src"))
from lp import corpus, gematria as gp, solve, ciphers  # noqa: E402

N = 29
PATH = os.path.join(HERE, "lane_482b_both.json")
PAGES = [("03.jpg", "DIVINITY"), ("14.jpg", "FIRFUMFERENFE")]
STEPS = (0, 1, 2, 3)


def main():
    QLOG = pscreen.mixture()
    out = json.load(open(PATH)) if os.path.exists(PATH) else {}
    pages_out = out.setdefault("pages", {})
    for label, keyword in PAGES:
        if label in pages_out:
            continue
        page = corpus.page_by_label(label)
        runes = [ch for ch in page["runes"] if ch in gp.RUNE_TO_IDX]
        ct = np.asarray([gp.RUNE_TO_IDX[ch] for ch in runes], dtype=np.int64)
        key = [int(x) for x in gp.keyword_to_indices(keyword)]
        stream = ciphers.repeat_key(gp.keyword_to_indices(keyword), len(runes))
        true_txt = solve.find_interrupters(page["runes"], stream, sign=-1, beam_width=600)["plaintext"]
        text, sc, counts = drift_steps(ct, key, QLOG, STEPS, p=0.05)
        got = "".join(NAMES[int(x)] for x in text)
        pages_out[label] = dict(key=keyword, len=int(len(ct)), score=round(float(sc), 2), steps=counts,
                                overlap=round(overlap_of(got, true_txt), 3), head=got[:70])
        print("%s both score %9.2f steps %s overlap %.3f | %s"
              % (label, sc, counts, pages_out[label]["overlap"], got[:60]), flush=True)
        json.dump(out, open(PATH, "w"), indent=2, sort_keys=True)

    if "fixture" not in out:
        import lane_477_drift_decode as l477
        pt = l477.cleartext(240)
        rng = np.random.default_rng(4820)
        key = rng.integers(0, N, size=6)
        dropped = set(int(x) for x in rng.choice(len(pt), size=int(0.05 * len(pt)), replace=False))
        ct, expected = l477.encipher_with(pt, key, dropped)
        text, sc, counts = drift_steps(ct, [int(x) for x in key], QLOG, STEPS, p=0.05)
        out["fixture"] = dict(score=round(float(sc), 2), steps=counts,
                              exact=round(float(np.mean(text == expected)), 3), planted_drops=len(dropped))
        print("fixture both score %9.2f steps %s exact %.3f of %d planted drops"
              % (sc, counts, out["fixture"]["exact"], len(dropped)), flush=True)
        json.dump(out, open(PATH, "w"), indent=2, sort_keys=True)
    return 0


if __name__ == "__main__":
    sys.exit(main())
