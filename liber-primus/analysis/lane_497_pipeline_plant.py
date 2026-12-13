"""Lane 497: plant a key into real LP2 plaintext, then run the pipeline that reads the corpus.

Every plant this map has used to validate its instruments is a fixture built from the *cleartext* pages, whose text
is the book's own prose but not its ciphertext statistics.  The search that produced the corpus negatives (lane 494)
was validated that way, so the honest version of the control is to encipher real LP2 plaintext - the rig's reading of
03.jpg - with a fresh six-rune key, the bare-F rule at the book's own interrupter rate and the mechanism's drop rate,
and then hand the result to the same search.

If the search recovers that key, the negatives stand on a page whose rune frequencies and word structure are the
book's; if it does not, the negatives are weaker than K-INST-107 says and that has to be written down.
"""
import json
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(os.path.dirname(HERE), "src"))
import pscreen  # noqa: E402
from lane_365_decoder_on_real import translit_to_idx  # noqa: E402
from lane_473_path8_corpus import SCREENS  # noqa: E402
from lane_492_fbare import decode_fbare  # noqa: E402
from lane_494_fbare_corpus import climb  # noqa: E402

sys.path.insert(0, os.path.join(HERE, "..", "..", "src"))
from lp import corpus, gematria as gp, solve, ciphers  # noqa: E402

N = 29
F_RUNE = 0
PATH = os.path.join(HERE, "lane_497_pipeline_plant.json")
L = 6
CASES = [("03.jpg", "DIVINITY", 0.018, 0.034), ("14.jpg", "FIRFUMFERENFE", 0.018, 0.034),
         ("03.jpg", "DIVINITY", 0.018, 0.0)]


def encipher_mechanism(pt, key, rng, f_rate, drop_rate):
    """the mechanism as the map states it: a bare F written where the plaintext rune is F, no key step; drops are
    key steps with nothing written"""
    Lk = len(key)
    out, kp = [], 0
    for p in pt:
        if p == F_RUNE and f_rate and rng.random() < f_rate:
            out.append(F_RUNE)                  # written bare, key does not turn
            continue
        if drop_rate and rng.random() < drop_rate:
            kp += 1                             # the key turns, nothing is written
            continue
        out.append(int((p + key[kp % Lk]) % N))
        kp += 1
    return np.asarray(out, dtype=np.int64)


def main():
    out = json.load(open(PATH)) if os.path.exists(PATH) else {}
    rows = out.setdefault("rows", {})
    QLOG = pscreen.mixture()
    screen = lambda c, k: SCREENS["path8"](c, k, QLOG)
    for i, (label, keyword, f_rate, drop_rate) in enumerate(CASES):
        tag = "%s_%d_%.3f_%.3f" % (label, i, f_rate, drop_rate)
        if tag in rows:
            continue
        page = corpus.page_by_label(label)
        runes = [ch for ch in page["runes"] if ch in gp.RUNE_TO_IDX]
        stream = ciphers.repeat_key(gp.keyword_to_indices(keyword), len(runes))
        pt = np.asarray(translit_to_idx(solve.find_interrupters(page["runes"], stream, sign=-1,
                                                                beam_width=600)["plaintext"]), dtype=np.int64)
        rng = np.random.default_rng(4970 + i)
        key = rng.integers(0, N, size=L)
        ct = encipher_mechanism(pt, key, np.random.default_rng(4971 + i), f_rate, drop_rate)
        val, guess = climb(ct, QLOG, screen)
        hit = float(max(np.mean(np.roll(np.asarray(guess), s) == key) for s in range(L)))
        text, sc, kind = decode_fbare(ct, guess, QLOG)
        rows[tag] = dict(page=label, len=int(len(ct)), f_rate=f_rate, drop_rate=drop_rate,
                         true_key=[int(x) for x in key], found_key=guess, hit=round(hit, 3),
                         likelihood=round(float(sc), 2), F_written=sum(1 for k in kind if k == "F"),
                         doubles=sum(1 for k in kind if k == "double"),
                         read=round(float(np.mean(text[:len(pt)] == pt[:len(text)])), 3))
        print("%-7s f %.3f drop %.3f len=%3d hit %.2f likelihood %.2f F %d doubles %d"
              % (label, f_rate, drop_rate, len(ct), hit, sc, rows[tag]["F_written"], rows[tag]["doubles"]),
              flush=True)
        with open(PATH, "w") as fh:
            json.dump(out, fh, indent=2, sort_keys=True)
            fh.write("\n")
    return 0


if __name__ == "__main__":
    sys.exit(main())
