"""Lane 508: read the mechanism off the two solved pages, where the key and the plaintext are both known.

Every lane in this map *fits* the mechanism: a drop prior of 3.4 per cent, an interrupter prior of 1.8, and a search that
assumes both are coin flips.  But on 03.jpg and 14.jpg the key is printed and the plaintext is known, so the alignment is
not a hypothesis - it is a fact, recoverable exactly by the same three-way Viterbi.  That turns K-OPEN-09 from a wish into
a measurement: at every position we can say whether the key turned once, turned twice, or did not turn, and then ask what
in the *data* predicts it.

Three candidates for the double step, and they are distinguishable:

    (a) the key stream itself is filtered against repeats - a key rune equal to the previous one is skipped, so the
        position of every double step is fixed by the key, not by a coin;
    (b) the ciphertext is filtered the same way - a rune equal to the one before it is deleted after enciphering, which
        for a uniform stream happens with probability 1/29 = 3.45 per cent, suspiciously close to the fitted 3.4;
    (c) neither: the double steps are arbitrary, and the priors are the honest description.

The same question for the interrupter: is every plaintext F written as a bare ciphertext F, or only some?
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
from lane_503_em_climb import decode_align, decoded  # noqa: E402
from lp import corpus, gematria as gp, solve, ciphers  # noqa: E402

N = 29
F_RUNE = 0
PATH = os.path.join(HERE, "lane_508_skip_rule.json")
PAGES = [("03.jpg", "DIVINITY"), ("14.jpg", "FIRFUMFERENFE")]


def analyse(label, keyword):
    page = corpus.page_by_label(label)
    runes = [ch for ch in page["runes"] if ch in gp.RUNE_TO_IDX]
    ct = np.asarray([gp.RUNE_TO_IDX[ch] for ch in runes], dtype=np.int64)
    key = np.asarray([int(x) for x in gp.keyword_to_indices(keyword)], dtype=np.int64)
    stream = ciphers.repeat_key(gp.keyword_to_indices(keyword), len(runes))
    rig = solve.find_interrupters(page["runes"], stream, sign=-1, beam_width=600)
    val, phi, kind = decode_align(ct, key, pscreen.mixture())
    text = decoded(ct, key, phi, kind)
    n, L = len(ct), len(key)

    doubles = [j for j in range(3, n) if kind[j] == "double"]
    bare_f = [j for j in range(n) if kind[j] == "F"]
    skipped = [(phi[j - 1] + 1) % L for j in doubles]          # the key rune the walk jumped over
    out = dict(page=label, key=keyword, length=L, runes=n, score=round(val, 2),
               turns=sum(1 for k in kind if k == "turn"), doubles=len(doubles), bare_F=len(bare_f),
               ciphertext_F=int((ct == F_RUNE).sum()),
               plaintext_F=int((text == F_RUNE).sum()),
               rig_interrupters=int(rig["n_interrupters"]),
               rig_overlap=round(float(np.mean([1.0 if a == b else 0.0 for a, b in
                                                zip("".join(NAMES[int(x)] for x in text),
                                                    rig["plaintext"])])), 4))

    # (a) is the skipped key rune equal to its neighbour in the key stream?
    key_repeat = [int(key[s] == key[(s - 1) % L]) for s in skipped]
    # (b) is the ciphertext rune at a double step equal to the one before it?
    ct_repeat = [int(ct[j] == ct[j - 1]) for j in doubles]
    # are there repeats in the key at all, and where do they sit?
    key_rep_positions = [int(i) for i in range(L) if key[i] == key[(i - 1) % L]]

    out.update(
        double_positions=doubles,
        skipped_key_indices=[int(s) for s in skipped],
        skipped_key_runes=[NAMES[int(x)] for x in skipped],
        skipped_equals_neighbour=key_repeat,
        ciphertext_repeat_at_double=ct_repeat,
        key_repeat_positions=key_rep_positions,
        bare_F_at_plaintext_F=int(sum(1 for j in bare_f if j < len(rig["plaintext"]))),
        decoded_head="".join(NAMES[int(x)] for x in text[:60]),
        rig_head=rig["plaintext"][:60],
    )

    # what the same statistics look like for a *shuffled* ciphertext: the coin's own numbers
    rng = np.random.default_rng(508)
    coin = []
    for _ in range(5):
        sh = ct.copy()
        rng.shuffle(sh)
        _, p2, k2 = decode_align(sh, key, pscreen.mixture())
        d2 = [j for j in range(3, n) if k2[j] == "double"]
        coin.append(dict(doubles=len(d2),
                         ct_repeat_rate=round(float(np.mean([1.0 if sh[j] == sh[j - 1] else 0.0 for j in d2])), 3)
                         if d2 else None))
    out["shuffle_control"] = coin
    return out


def main():
    out = json.load(open(PATH)) if os.path.exists(PATH) else {}
    rows = out.setdefault("rows", {})
    for label, keyword in PAGES:
        if label in rows:
            continue
        rec = analyse(label, keyword)
        rows[label] = rec
        print(json.dumps(rec, indent=1, sort_keys=True), flush=True)
        with open(PATH, "w") as fh:
            json.dump(out, fh, indent=2, sort_keys=True)
            fh.write("\n")
    return 0


if __name__ == "__main__":
    sys.exit(main())
