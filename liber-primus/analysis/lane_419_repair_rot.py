"""Lane 419: the repair stage never searched the rotation, and that is why the plant's text stayed at 0.222.

lane 388's search takes a key, a rotation and a sign, and tries the subsets of the block's F runes.  The sweep hands it the
winner at rotation zero - but a screen that lets every window choose its phase can only ever report the key stream, not the
phase the page starts on, so the rotation the repair needs is exactly the thing it is not given.  On the full-space plant
(EXP-418-PLANT) the consequence is visible: the interrupter search returned an empty skip set and coverage 0.222 where the
page's own English is available.

This lane searches rotation and skips together, on the plant where both are known, and reports how much of the page it
recovers: nine F runes, 512 subsets, six rotations, no search over keys.
"""
import json
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(os.path.dirname(HERE), "src"))
import lane_384_phrase_keys as l384  # noqa: E402
import lane_388_interrupters as l388  # noqa: E402
import lane_409_deletions as l409  # noqa: E402
import pscreen  # noqa: E402
from lane_293_certificate import lexicon  # noqa: E402
from lane_301_phrase_certificate import phrase_score  # noqa: E402

IDX = l384.IDX
PLANT_KEY = [3, 7, 11, 17, 23, 5]
PLANT_INTERRUPTERS = (3, 12, 26, 40)


def build_plant():
    pages = l384.m277.parse_master()
    src = [IDX[c] for c in pages[8] if c in IDX][:240]
    ct = l409.encipher(src, PLANT_KEY, np.random.default_rng(408), repair=0.02, interrupters=PLANT_INTERRUPTERS)
    return np.array(src), np.asarray(ct, dtype=np.int64)


def search_rot(ct, key, lex, QLOG, rots=None, sign=-1, max_skip=15):
    """best (rotation, skip set) by the mixture quadgram, over every rotation the caller allows"""
    L = len(key)
    rots = range(L) if rots is None else rots
    rows = []
    for rot in rots:
        for r in l388.search(ct, key, rot, sign, lex, QLOG, max_skip=max_skip):
            r["rot"] = rot
            rows.append(r)
    rows.sort(key=lambda r: -r["quad"])
    return rows


def agree(text_or_seq, plain):
    t = text_or_seq if isinstance(text_or_seq, str) else l384.translit(np.asarray(text_or_seq))
    t = "".join(ch for ch in t if ch.isalpha())
    return sum(1 for a, b in zip(t, plain) if a == b) / max(1, len(plain))


def main():
    QLOG = pscreen.mixture()
    lex = lexicon()
    src, ct = build_plant()
    plain = l384.translit(np.array(src))
    fpos = [i for i, c in enumerate(ct) if c == 0]
    print("plant %d runes, %d F runes at %s, interrupters %s" % (len(ct), len(fpos), fpos, list(PLANT_INTERRUPTERS)),
          flush=True)
    out = {"len": int(len(ct)), "fpos": fpos, "interrupters": list(PLANT_INTERRUPTERS), "cases": {}}
    for tag, key in (("planted", PLANT_KEY), ("sweep winner JBDCOW", [11, 17, 23, 5, 3, 7])):
        rows = search_rot(ct, key, lex, QLOG)
        rec = {"top": [], "best_agree": 0.0}
        for r in rows[:5]:
            a = agree(r["text"], plain)
            rec["top"].append({"rot": r["rot"], "skips": r["skips"], "quad": round(r["quad"], 4),
                               "covered": round(float(r["phrase"]["covered"]), 3), "agree": round(a, 3),
                               "text": r["text"][:110]})
            print("%-20s rot %d  skips %-28s quad %.4f cov %.3f agree %.3f  %s"
                  % (tag, r["rot"], str(r["skips"]), r["quad"], r["phrase"]["covered"], a, r["text"][:70]), flush=True)
        best = max(rows, key=lambda r: r["quad"])
        a = agree(best["text"], plain)
        rec["best_agree"] = round(a, 3)
        rec["hit"] = sorted(best["skips"]) == sorted(PLANT_INTERRUPTERS)
        print("  -> best by quadgram: rot %d skips %s  agree %.3f  exact interrupter set: %s"
              % (best["rot"], best["skips"], a, rec["hit"]), flush=True)
        # what a fixed rotation zero would have said, i.e. what the sweep did
        zero = [r for r in rows if r["rot"] == 0]
        rec["rot0_best"] = {"skips": zero[0]["skips"], "agree": round(agree(zero[0]["text"], plain), 3),
                            "covered": round(float(zero[0]["phrase"]["covered"]), 3)}
        print("  -> rotation zero alone (what lane 417 did): skips %s  agree %.3f  coverage %.3f"
              % (zero[0]["skips"], rec["rot0_best"]["agree"], rec["rot0_best"]["covered"]), flush=True)
        out["cases"][tag] = rec
    json.dump(out, open(os.path.join(HERE, "lane_419_repair_rot.json"), "w"), indent=1)
    return 0


if __name__ == "__main__":
    sys.exit(main())
