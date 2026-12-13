"""Does the search fail on 03.jpg, or does the model simply not prefer that page's key?"""
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(os.path.dirname(HERE), "src"))
import pscreen  # noqa: E402
from lane_365_decoder_on_real import NAMES  # noqa: E402
from lane_492_fbare import decode_fbare, overlap  # noqa: E402
from lane_503_em_climb import decode_align, decoded  # noqa: E402
from lp import corpus, gematria as gp, solve, ciphers  # noqa: E402

QLOG = pscreen.mixture()

for label, keyword in [("03.jpg", "DIVINITY"), ("14.jpg", "FIRFUMFERENFE")]:
    page = corpus.page_by_label(label)
    runes = [ch for ch in page["runes"] if ch in gp.RUNE_TO_IDX]
    ct = np.asarray([gp.RUNE_TO_IDX[ch] for ch in runes], dtype=np.int64)
    key = [int(x) for x in gp.keyword_to_indices(keyword)]
    stream = ciphers.repeat_key(gp.keyword_to_indices(keyword), len(runes))
    rig = solve.find_interrupters(page["runes"], stream, sign=-1, beam_width=600)
    true_txt = rig["plaintext"]
    val, phi, kind = decode_align(ct, key, QLOG)
    text, sc_l492, _ = decode_fbare(ct, key, QLOG)
    got = "".join(NAMES[int(x)] for x in decoded(ct, key, phi, kind))
    got492 = "".join(NAMES[int(x)] for x in text)
    print("%s  n=%d key=%s" % (label, len(ct), keyword))
    print("   lane503 DP score %9.2f per window %8.4f overlap-rig %.4f  %s"
          % (val, val / (len(ct) - 3), overlap(got, true_txt), got[:60]))
    print("   lane492 DP score %9.2f per window %8.4f overlap-rig %.4f  %s"
          % (sc_l492, sc_l492 / (len(ct) - 3), overlap(got492, true_txt), got492[:60]))
    print("   ciphertext F %d, doubles %d" % (int((ct == 0).sum()),
                                              sum(1 for k in kind if k == "double")))
