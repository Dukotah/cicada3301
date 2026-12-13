"""Lane 500: our decode against the *published* plaintext, not against the rig.

Lane 492 read the solved pages to 0.9951 and 0.9970 of the rig's plaintext and, where the two parted, ours was the
better English - "THE END OF ALL THINGS" against "THE END O ALL THNGS".  That raised the question this lane settles:
which of the two matches the text the book actually prints?  The corpus carries the published plaintext of both pages,
so the comparison can be made against the book rather than against a re-decoding of it.

If our decode matches the published text more closely than the rig does, then the reference text every overlap on the
map is measured against is the weaker one, and the map's controls have been reading a ceiling that is too low.
"""
import json
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(os.path.dirname(HERE), "src"))
import pscreen  # noqa: E402
from lane_365_decoder_on_real import NAMES, translit_to_idx  # noqa: E402
from lane_492_fbare import decode_fbare  # noqa: E402

sys.path.insert(0, os.path.join(HERE, "..", "..", "src"))
import lane_264_lp2_prime_scan as m264  # noqa: E402

sys.path.insert(0, os.path.join(m264.LP, "src"))
from lp import corpus, gematria as gp, solve, ciphers  # noqa: E402

PATH = os.path.join(HERE, "lane_500_published.json")
PAGES = [("03.jpg", "DIVINITY"), ("14.jpg", "FIRFUMFERENFE")]


def published_runes(page):
    """the printed plaintext, stripped to letters and mapped back to runes"""
    txt = "".join(ch for ch in (page.get("plaintext") or "").upper() if ch.isalpha())
    return translit_to_idx(txt), txt


def overlap(a, b):
    from difflib import SequenceMatcher
    sm = SequenceMatcher(None, a, b, autojunk=False)
    return sum(x.size for x in sm.get_matching_blocks()) / max(1, len(b))


def main():
    QLOG = pscreen.mixture()
    out = []
    for label, keyword in PAGES:
        page = corpus.page_by_label(label)
        pub_idx, pub_txt = published_runes(page)
        pub = "".join(NAMES[i] for i in pub_idx)
        runes = [ch for ch in page["runes"] if ch in gp.RUNE_TO_IDX]
        ct = np.asarray([gp.RUNE_TO_IDX[ch] for ch in runes], dtype=np.int64)
        key = [int(x) for x in gp.keyword_to_indices(keyword)]
        stream = ciphers.repeat_key(gp.keyword_to_indices(keyword), len(runes))
        rig = solve.find_interrupters(page["runes"], stream, sign=-1, beam_width=600)["plaintext"]
        text, sc, kind = decode_fbare(ct, key, QLOG)
        ours = "".join(NAMES[int(x)] for x in text)
        rec = dict(page=label, key=keyword, ciphertext_runes=int(len(ct)), published_runes=len(pub),
                   ours_vs_published=round(overlap(ours, pub), 4),
                   rig_vs_published=round(overlap(rig, pub), 4),
                   ours_vs_rig=round(overlap(ours, rig), 4),
                   published_head=pub[:70], ours_head=ours[:70], rig_head=rig[:70])
        out.append(rec)
        print("%s: ours-vs-published %.4f | rig-vs-published %.4f | ours-vs-rig %.4f"
              % (label, rec["ours_vs_published"], rec["rig_vs_published"], rec["ours_vs_rig"]), flush=True)
        print("   published %s" % rec["published_head"], flush=True)
        print("   ours      %s" % rec["ours_head"], flush=True)
        print("   rig       %s" % rec["rig_head"], flush=True)
    with open(PATH, "w") as fh:
        json.dump(out, fh, indent=2, sort_keys=True)
        fh.write("\n")
    return 0


if __name__ == "__main__":
    sys.exit(main())
