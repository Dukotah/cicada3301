"""Does the ladder's decoder recover a real solved page when it is handed that page's true key?

The six-rune and five-rune enumerations rest on one control (EXP-345): a page generated with a known key is recovered
at rank 1.  That control is synthetic - it generates its page with the same repair model the decoder assumes.  The
map now has two real solved pages with real keys, so the honest version of the control is available: give the decoder
image 03.jpg's true keystream and image 14.jpg's, and measure how much of the rig's own plaintext comes back.  If the
decoder recovers them, the ladder's negatives carry real-page support; if it does not, the negative has a mechanism
blind spot, and the place it fails (interrupters, repairs, or the English-optimising path) says which.  The control is
the same page with a wrong key of the same length, so the measurement is a difference and not an absolute score.
"""
import json
import os
import sys
from difflib import SequenceMatcher

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import lane_264_lp2_prime_scan as m264  # noqa: E402
import lane_277_master_gpos as m277  # noqa: E402
from lane_318_four_keys import dp_key  # noqa: E402
from lane_289_key_search import render  # noqa: E402

sys.path.insert(0, os.path.join(m264.LP, "src"))
from lp import corpus, gematria as gp, solve, ciphers  # noqa: E402

NAMES = ["F", "U", "TH", "O", "R", "C", "G", "W", "H", "N", "I", "J", "EO", "P", "X", "S", "T", "B", "E", "M",
         "L", "NG", "OE", "D", "A", "AE", "Y", "IA", "EA"]
L2I = {n: i for i, n in enumerate(NAMES)}


def translit_to_idx(text):
    """the rig hands back a Latin transliteration; turn it into rune indices by longest-match"""
    t = "".join(ch for ch in text.upper() if ch.isalpha())
    out, i, keys = [], 0, sorted(L2I, key=len, reverse=True)
    while i < len(t):
        for k in keys:
            if t.startswith(k, i):
                out.append(L2I[k])
                i += len(k)
                break
        else:
            i += 1
    return out


def run_one(label, keyword, LOG, rng):
    page = corpus.page_by_label(label)
    runes = [ch for ch in page["runes"] if ch in gp.RUNE_TO_IDX]
    idxs = gp.runes_to_indices(page["runes"])
    ct = [gp.RUNE_TO_IDX[ch] for ch in runes]
    stream = ciphers.repeat_key(gp.keyword_to_indices(keyword), len(idxs))
    rig = solve.find_interrupters(page["runes"], stream, sign=-1, beam_width=600)
    true_txt = rig["plaintext"]
    true_idx = translit_to_idx(true_txt)

    key = gp.keyword_to_indices(keyword)
    sc, path = dp_key(ct, key, LOG)
    got = "".join(NAMES[x] for x in path)
    sm = SequenceMatcher(None, got, true_txt, autojunk=False)
    blocks = sum(b.size for b in sm.get_matching_blocks())
    out = {"page": label, "key": keyword, "key_len": len(key), "ciphertext_runes": len(ct),
           "rig_plaintext_runes": len(true_txt), "rig_interrupters": rig["n_interrupters"],
           "rig_score_norm": round(rig["score_norm"], 3),
           "dp_score": round(sc, 4), "dp_runes_emitted": len(path),
           "overlap_of_true": round(blocks / max(1, len(true_txt)), 3),
           "dp_head": got[:80], "true_head": true_txt[:80]}
    # control: a wrong key of the same length
    ctrl = list(rng.integers(0, 29, size=len(key)))
    sc2, path2 = dp_key(ct, ctrl, LOG)
    got2 = "".join(NAMES[x] for x in path2)
    sm2 = SequenceMatcher(None, got2, true_txt, autojunk=False)
    out["control_key"] = [int(x) for x in ctrl]
    out["control_overlap_of_true"] = round(sum(b.size for b in sm2.get_matching_blocks()) /
                                           max(1, len(true_txt)), 3)
    out["control_dp_score"] = round(sc2, 4)
    print(json.dumps(out, ensure_ascii=False), flush=True)
    return out


def main():
    LOG = m264.bigram_table().reshape(29, 29).astype(np.float64)
    rng = np.random.default_rng(20261212)
    out = [run_one("03.jpg", "DIVINITY", LOG, rng), run_one("14.jpg", "FIRFUMFERENFE", LOG, rng)]
    with open(os.path.join(m264.LP, "analysis", "lane_365_decoder_on_real.json"), "w", encoding="utf-8") as fh:
        json.dump(out, fh, ensure_ascii=False, indent=1)


if __name__ == "__main__":
    main()
