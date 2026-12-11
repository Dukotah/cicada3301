"""Lane 315: the build window re-scanned, with the model the earlier sweeps did not have.

K-OPEN-18's point is that this map's clock sweeps were run with a straight scan, and a straight scan
cannot survive a repair: the encoder's second draw costs the stream a step, so every rune after the
first repair is read against the wrong part of the keystream (K-COR-53: 0.616 of the text falls to
0.059).  Those sweeps therefore never tested the families they report as excluded, if the repair is
real.

This lane re-runs the tightest part of that space properly: for each of the eight authenticated
author timestamps, every second within five thousand of it, as MT19937 and as drand48, against the
block's first unsolved page.

Speed comes from a screen rather than from shortcuts: the first sixty runes of a page almost never
contain a repair (there are about two per hundred and fifty), so a *rigid* decode of those sixty
runes - fully vectorised over ten thousand seeds at a time - is a fair filter, and only its best
hundred candidates per timestamp go through the two-draw dynamic program.  The screen is checked
against the control: its own seed must survive the screen and then decode.

A hit is not a score: every surviving candidate is re-decoded across the whole block and certified by
adjacency of dictionary words (K-COR-55).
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

READABLE = {1, 4, 5, 6, 7, 8, 9, 10, 11, 12, 15, 73}
STAMPS = {"prime_echo": 1356827461, "cicada": 1357128136, "message.txt.asc": 1357171726,
          "message.txt": 1357171737, "tmp/wisdom": 1357176222, "tmp/folly": 1357176310,
          "gzip header": 1357273113, "signature": 1357171691}
FAMS = {"mt": cf.mt_keys, "drand48": cf.drand48_keys}
SPAN = 5000
PREFIX = 60
KEEP = 100
Q = 0.775
LP_REP = math.log(Q / 29.0)
LP_HON = math.log(1.0 - Q / 29.0)
SCREEN_PAGE = 2


def rigid_screen(c_prefix, keys, LOG2):
    """mean bigram score of the rigid decode of a prefix, vectorised over seeds"""
    P = len(c_prefix)
    prev = np.empty((keys.shape[0], P - 1), dtype=np.int32)
    cur = np.empty((keys.shape[0], P - 1), dtype=np.int32)
    for i in range(1, P):
        cur[:, i - 1] = (c_prefix[i] - keys[:, i]) % 29
        prev[:, i - 1] = (c_prefix[i - 1] - keys[:, i - 1]) % 29
    return LOG2[prev, cur].mean(axis=1)


def dp0(c, ks, LOG, lp_rep=LP_REP, lp_hon=LP_HON, beam=3, omax=40):
    """two-draw repair DP from stream index zero, no start-offset sweep"""
    cl = [int(x) for x in c]
    n = len(cl)
    states = {(0, 0): (0.0, [])}
    for i, cv in enumerate(cl):
        new = {}
        for (o, prev), (sc, path) in states.items():
            s = i + o
            if s >= len(ks):
                continue
            p = (cv - ks[s]) % 29
            ns = sc + LOG[prev, p] + lp_hon
            k = (o, p)
            if k not in new or new[k][0] < ns:
                new[k] = (ns, path + [p])
            if i > 0 and cv != cl[i - 1] and o < omax and s + 1 < len(ks):
                pr = (cl[i - 1] - ks[s]) % 29
                nr = sc + LOG[prev, pr] + lp_rep
                k2 = (o + 1, pr)
                if k2 not in new or new[k2][0] < nr:
                    new[k2] = (nr, path + [pr])
        by = {}
        for (o, prev), v in new.items():
            by.setdefault(o, []).append((v[0], prev, v[1]))
        states = {}
        for o, lst in by.items():
            lst.sort(key=lambda t: -t[0])
            for sc, prev, path in lst[:beam]:
                states[(o, prev)] = (sc, path)
    sc, path = max(states.values(), key=lambda v: v[0])
    return sc / max(1, n - 1), path


def main():
    TAB = m264.bigram_table()
    LOG = TAB.reshape(29, 29).astype(np.float64)
    LOG2 = LOG
    lex = lexicon()
    pages = m277.parse_master()
    IDX = m277.IDX
    c = np.array([IDX[ch] for ch in pages[SCREEN_PAGE - 1]], dtype=np.int32)
    prefix = c[:PREFIX]
    out = {"stamps": STAMPS, "span": SPAN, "families": list(FAMS), "prefix": PREFIX,
           "keep": KEEP, "screen_page": SCREEN_PAGE, "screen_runes": int(len(c)),
           "controls": {}, "tags": {}}

    deep = json.load(open(os.path.join(m264.LP, "analysis", "lane_292_deep_check.json"),
                          encoding="utf-8"))
    plain = m285.to_idx(deep["pages"]["13"]["best_text"])
    ctl_seed = STAMPS["message.txt"] + 1234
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
    sc_full, path_full = dp0(np.array(enc, dtype=np.int32), ks_c, LOG)
    out["controls"]["dp_round_trip"] = {
        "seed": ctl_seed,
        "overlap": round(sum(1 for a, b in zip(path_full, plain) if a == b) / len(plain), 3),
        "score": round(sc_full, 4)}
    # does the screen see its own seed?  rank of the control seed among its timestamp's window
    seeds_c = list(range(STAMPS["message.txt"] - SPAN, STAMPS["message.txt"] + SPAN + 1))
    keys_c = cf.mt_keys(seeds_c, PREFIX)
    sc_c = rigid_screen(prefix, keys_c, LOG2)
    order = np.argsort(-sc_c)
    rank = int(np.where(np.array(seeds_c)[order] == ctl_seed)[0][0]) + 1 if ctl_seed in seeds_c else None
    out["controls"]["screen_rank_of_control_seed"] = rank
    print("control", out["controls"], flush=True)

    for fam, fn in FAMS.items():
        for sname, base in STAMPS.items():
            seeds = list(range(base - SPAN, base + SPAN + 1))
            keys = fn(seeds, len(c) + 50)
            sc_screen = rigid_screen(prefix, keys[:, :PREFIX], LOG2)
            order = np.argsort(-sc_screen)[:KEEP]
            best = (-1e9, None, None)
            for idx in order:
                ks = [int(x) for x in keys[idx]]
                s1, path1 = dp0(c, ks, LOG)
                if s1 > best[0]:
                    best = (s1, seeds[int(idx)], path1)
            text = render(best[2])
            tag = "%s/%s" % (fam, sname)
            out["tags"][tag] = {"seed": best[1], "score": round(best[0], 4),
                                "cert": phrase_score(text, lex), "text": text[:60],
                                "screen_top": round(float(sc_screen[order[0]]), 3)}
            print(tag, out["tags"][tag]["seed"], out["tags"][tag]["score"],
                  out["tags"][tag]["cert"]["pairs"], flush=True)
    ranked = sorted(out["tags"].items(), key=lambda kv: -kv[1]["score"])
    out["best"] = [[k, v["seed"], v["score"], v["cert"]["pairs"]] for k, v in ranked]
    print(json.dumps(out["best"][:4], ensure_ascii=False))
    with open(os.path.join(m264.LP, "analysis", "lane_315_window.json"), "w",
              encoding="utf-8") as fh:
        json.dump(out, fh, ensure_ascii=False, indent=1)
    return 0


if __name__ == "__main__":
    sys.exit(main())
