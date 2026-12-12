"""Does restoring the bare F change the score of a decode, i.e. does the rig's F-less output cost it?

Lane 367 shows the interrupters are plaintext F runes, which the rig's decode omits.  Every scorer in this map is fed
those F-less decodes, so the question is whether the omission is measurable: the same page scored with and without the
seven F runes restored, under the same bigram table, next to the same page scored with seven wrong runes inserted as a
control.  Small effect or not, it should be known before anyone reads a score difference of a few thousandths as
signal.
"""
import json
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import lane_264_lp2_prime_scan as m264  # noqa: E402
import lane_277_master_gpos as m277  # noqa: E402

sys.path.insert(0, os.path.join(m264.LP, "src"))
from lp import corpus, gematria as gp, solve, ciphers  # noqa: E402


def score(seq, LOG):
    a = np.asarray(seq, dtype=np.int32)
    return float(LOG[a[:-1], a[1:]].mean())


def main():
    LOG = m264.bigram_table().reshape(29, 29).astype(np.float64)
    out = {}
    for label, keyword in (("03.jpg", "DIVINITY"), ("14.jpg", "FIRFUMFERENFE")):
        page = corpus.page_by_label(label)
        idxs = gp.runes_to_indices(page["runes"])
        stream = ciphers.repeat_key(gp.keyword_to_indices(keyword), len(idxs))
        rig = solve.find_interrupters(page["runes"], stream, sign=-1, beam_width=600)
        chars = list(page["runes"])
        f_positions = [i for i, ch in enumerate(chars) if ch == gp.INTERRUPTER]
        chosen = {f_positions[k] for k in rig["interrupters"] if k < len(f_positions)}
        plain, slots, j = [], [], 0
        for i, ch in enumerate(chars):
            if i in chosen:
                slots.append(len(plain))
                continue
            if ch in gp.RUNE_TO_IDX:
                plain.append((gp.RUNE_TO_IDX[ch] - stream[j]) % 29)
                j += 1
        bare = score(plain, LOG)
        restored = list(plain)
        for s in reversed(slots):
            restored.insert(s, 0)
        with_f = score(restored, LOG)
        wrong = list(plain)
        for k, s in enumerate(reversed(slots)):
            wrong.insert(s, (7 + 3 * k) % 29)
        with_wrong = score(wrong, LOG)
        out[label] = {"runes": len(plain), "interrupters": len(slots), "score_bare": round(bare, 4),
                      "score_F_restored": round(with_f, 4), "score_wrong_rune": round(with_wrong, 4),
                      "gain": round(with_f - bare, 4)}
        print(label, json.dumps(out[label], ensure_ascii=False), flush=True)
    with open(os.path.join(m264.LP, "analysis", "lane_369_restore_f.json"), "w", encoding="utf-8") as fh:
        json.dump(out, fh, ensure_ascii=False, indent=1)


if __name__ == "__main__":
    main()
