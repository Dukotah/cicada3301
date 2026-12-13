"""Lane 481: the new stage four, handed the two real solved pages and their real keys.

Every claim about the drift decoder so far rests on fixtures this map built: a cleartext page, a key, deletions
placed here.  The book itself has two solved pages with known keywords - 03.jpg under DIVINITY and 14.jpg under
FIRFUMFERENFE - and EXP-365 already put an older decoder to them as a control.  The same control is owed to the
decoder that is supposed to replace the pipeline's last stage.

It is also a real test of the deletion hypothesis: if these pages carry no dropped runes, the drift decoder with
the true key should emit no jumps and return their plaintext; if it invents jumps, the phase-step model is
fitting noise on real book text, which would matter for every negative read with it.
"""
import json
import os
import sys
from difflib import SequenceMatcher

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(os.path.dirname(HERE), "src"))
import pscreen  # noqa: E402
from lane_365_decoder_on_real import NAMES, translit_to_idx  # noqa: E402
from lane_477_drift_decode import drift_decode  # noqa: E402

sys.path.insert(0, os.path.join(HERE, "..", "..", "src"))
from lp import corpus, gematria as gp, solve, ciphers  # noqa: E402

PATH = os.path.join(HERE, "lane_481_real_control.json")
PAGES = [("03.jpg", "DIVINITY"), ("14.jpg", "FIRFUMFERENFE")]
PRIORS = [0.005, 0.034]


def run_one(label, keyword, QLOG):
    page = corpus.page_by_label(label)
    runes = [ch for ch in page["runes"] if ch in gp.RUNE_TO_IDX]
    ct = np.asarray([gp.RUNE_TO_IDX[ch] for ch in runes], dtype=np.int64)
    key = [int(x) for x in gp.keyword_to_indices(keyword)]
    stream = ciphers.repeat_key(gp.keyword_to_indices(keyword), len(runes))
    rig = solve.find_interrupters(page["runes"], stream, sign=-1, beam_width=600)
    true_txt = rig["plaintext"]
    out = {"page": label, "key": keyword, "len": int(len(ct)), "rig_interrupters": rig["n_interrupters"],
           "priors": {}}
    for p in PRIORS:
        text, sc, jumps = drift_decode(ct, key, QLOG, drop_prior=p)
        got = "".join(NAMES[int(x)] for x in text)
        sm = SequenceMatcher(None, got, true_txt, autojunk=False)
        overlap = sum(b.size for b in sm.get_matching_blocks()) / max(1, len(true_txt))
        out["priors"]["%.3f" % p] = dict(score=round(float(sc), 2), jumps=int(jumps),
                                         overlap_of_true=round(overlap, 3), head=got[:80])
        print("%s prior %.3f: score %.2f jumps %2d overlap %.3f | %s"
              % (label, p, sc, jumps, overlap, got[:70]), flush=True)
    base = {}
    for rot in range(len(key)):
        seq = (ct - np.asarray([key[(i + rot) % len(key)] for i in range(len(ct))])) % 29
        got = "".join(NAMES[int(x)] for x in seq)
        sm = SequenceMatcher(None, got, true_txt, autojunk=False)
        base[rot] = sum(b.size for b in sm.get_matching_blocks()) / max(1, len(true_txt))
    best_rot = max(base, key=base.get)
    out["fixed_phase"] = dict(rot=int(best_rot), overlap_of_true=round(base[best_rot], 3))
    print("%s fixed phase rot %d: overlap %.3f" % (label, best_rot, base[best_rot]), flush=True)

    ctrl = list(np.random.default_rng(481).integers(0, 29, size=len(key)))
    text, sc, jumps = drift_decode(ct, ctrl, QLOG, drop_prior=0.005)
    got = "".join(NAMES[int(x)] for x in text)
    sm = SequenceMatcher(None, got, true_txt, autojunk=False)
    out["control"] = dict(key=[int(x) for x in ctrl], score=round(float(sc), 2), jumps=int(jumps),
                          overlap_of_true=round(sum(b.size for b in sm.get_matching_blocks())
                                                / max(1, len(true_txt)), 3))
    print("%s wrong key: score %.2f jumps %2d overlap %.3f"
          % (label, sc, jumps, out["control"]["overlap_of_true"]), flush=True)
    out["true_head"] = true_txt[:80]
    return out


def main():
    QLOG = pscreen.mixture()
    res = [run_one(label, kw, QLOG) for label, kw in PAGES]
    with open(PATH, "w") as fh:
        json.dump(res, fh, indent=2)
        fh.write("\n")
    return 0


if __name__ == "__main__":
    sys.exit(main())
