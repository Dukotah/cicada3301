"""Lane 316: a repair-tolerant screen, and the window sweep it makes meaningful.

Lane 315's screen decoded the first sixty runes rigidly and ranked the seeds by bigram score. Its
own control seed came 3 643rd of 10 001, so a top-100 cut would have thrown the right answer away and
the resulting negative would have been hollow. The screen has to be able to survive a repair.

This one does not try to align a whole page. It cuts the page into windows of W runes and, for each
window, takes the *best* score over a small set of constant stream shifts; the window scores are then
summed. A repair shifts the stream permanently, but a window that starts after the shift realigns
itself at the next window boundary, so a page with a handful of repairs still scores well - and the
whole thing is a few numpy operations per seed, which is what makes a ten-thousand-seed window cheap.

The screen is only useful if it keeps its own answer: the control is the same as lane 315's, a page
enciphered from a seed inside the scanned range, and the number that matters is its rank. If the rank
is good, the sweep below has power; if not, the lane says so instead of publishing a hollow negative.
"""
import json
import math
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import lane_264_lp2_prime_scan as m264  # noqa: E402
import lane_277_master_gpos as m277  # noqa: E402
import lane_285_vigenere_check as m285  # noqa: E402
import lane_clock_families as cf  # noqa: E402
from lane_289_key_search import render  # noqa: E402
from lane_301_phrase_certificate import phrase_score  # noqa: E402
from lane_293_certificate import lexicon  # noqa: E402
from lane_315_window import dp0, STAMPS, FAMS, SPAN, Q, dp0 as _dp0  # noqa: E402

SCREEN_PAGE = 2
W = 25
SHIFTS = (0, 1, 2, 3)
KEEP = 300


def piecewise_screen(c, keys, LOG):
    """best-score-per-window over a few constant shifts, summed; vectorised over seeds"""
    n = len(c)
    B = keys.shape[0]
    total = np.zeros(B)
    for start in range(0, n - W, W):
        seg = c[start:start + W]
        best = np.full(B, -1e18)
        for sh in SHIFTS:
            idx = np.arange(start, start + W) + sh
            if idx[-1] >= keys.shape[1]:
                continue
            p = (seg[None, :] - keys[:, idx]) % 29
            sc = LOG[p[:, :-1], p[:, 1:]].mean(axis=1)
            best = np.maximum(best, sc)
        total += best
    return total


def main():
    TAB = m264.bigram_table()
    LOG = TAB.reshape(29, 29).astype(np.float64)
    lex = lexicon()
    pages = m277.parse_master()
    IDX = m277.IDX
    c = np.array([IDX[ch] for ch in pages[SCREEN_PAGE - 1]], dtype=np.int32)
    out = {"stamps": STAMPS, "span": SPAN, "families": list(FAMS), "window": W,
           "shifts": list(SHIFTS), "keep": KEEP, "screen_page": SCREEN_PAGE,
           "screen_runes": int(len(c)), "controls": {}, "tags": {}}

    deep = json.load(open(os.path.join(m264.LP, "analysis", "lane_292_deep_check.json"),
                          encoding="utf-8"))
    plain = m285.to_idx(deep["pages"]["13"]["best_text"])
    ctl_seed = STAMPS["message.txt"] + 1234

    # power check on the ciphertext the control seed made - a seed can only be detected on its own
    # text, so screening page 2 with the control window measures nothing (lane 315 did exactly that)
    ks_c = [int(x) for x in cf.mt_keys([ctl_seed], 900)[0]]
    rng = np.random.RandomState(3301)
    enc, pos = [], 0
    for pv in plain:
        v = (int(pv) + ks_c[pos]) % 29
        pos += 1
        if enc and v == enc[-1] and rng.rand() < Q:
            v = (enc[-1] + 1 + int(rng.randint(28))) % 29
            pos += 1
        enc.append(v)
    enc = np.array(enc, dtype=np.int32)
    seeds_c = list(range(STAMPS["message.txt"] - SPAN, STAMPS["message.txt"] + SPAN + 1))
    keys_c = cf.mt_keys(seeds_c, len(enc) + 50)
    sc_c = piecewise_screen(enc, keys_c, LOG)
    order = np.argsort(-sc_c)
    rank = int(np.where(np.array(seeds_c)[order] == ctl_seed)[0][0]) + 1
    out["controls"]["screen_rank_of_control_seed_on_its_own_text"] = rank
    out["controls"]["gap"] = round(float(sc_c[seeds_c.index(ctl_seed)] - sc_c[order[0]]), 4)
    out["controls"]["dp_overlap_of_control"] = round(
        sum(1 for a, b in zip(dp0(enc, ks_c, LOG)[1], plain) if a == b) / len(plain), 3)
    print("power: rank of true seed on its own text", rank, "of", len(seeds_c),
          "gap to top", out["controls"]["gap"], flush=True)

    for fam, fn in FAMS.items():
        for sname, base in STAMPS.items():
            seeds = list(range(base - SPAN, base + SPAN + 1))
            keys = fn(seeds, len(c) + 50)
            sc_screen = piecewise_screen(c, keys, LOG)
            take = np.argsort(-sc_screen)[:KEEP]
            best = (-1e9, None, None)
            for idx in take:
                ks = [int(x) for x in keys[idx]]
                s1, path1 = dp0(c, ks, LOG)
                if s1 > best[0]:
                    best = (s1, seeds[int(idx)], path1)
            text = render(best[2])
            tag = "%s/%s" % (fam, sname)
            out["tags"][tag] = {"seed": best[1], "score": round(best[0], 4),
                                "cert": phrase_score(text, lex), "text": text[:60],
                                "screen_max": round(float(sc_screen.max()), 4)}
            print(tag, out["tags"][tag]["seed"], out["tags"][tag]["score"],
                  out["tags"][tag]["cert"]["pairs"], flush=True)
    ranked = sorted(out["tags"].items(), key=lambda kv: -kv[1]["score"])
    out["best"] = [[k, v["seed"], v["score"], v["cert"]["pairs"]] for k, v in ranked]
    out["pair_hits"] = [[k, v["cert"]["pairs"]] for k, v in ranked if v["cert"]["pairs"] > 0]
    print(json.dumps(out["best"][:4], ensure_ascii=False))
    print("PAIRS", out["pair_hits"])
    with open(os.path.join(m264.LP, "analysis", "lane_316_window_screen.json"), "w",
              encoding="utf-8") as fh:
        json.dump(out, fh, ensure_ascii=False, indent=1)
    return 0


if __name__ == "__main__":
    sys.exit(main())
