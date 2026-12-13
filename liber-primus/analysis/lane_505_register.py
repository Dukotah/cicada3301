"""Lane 505: the register screen K-OPEN-21 asked for, applied to every candidate the map actually holds.

K-OPEN-21: "No run in this map has ever been scored by a register-aware objective: a decode whose alphabet collapses to
ten or twelve runes is the signature of a number list."  A number list, a code page or a table of digits would decode to
a small alphabet while still scoring badly on a quadgram model built for prose, so the ordinary objective cannot see it.

This lane does not search with such an objective - it applies the register statistics to the candidates already found, at
length twelve over all fifty-six blocks, which costs nothing and says whether the map's existing candidates contain a
single one whose alphabet behaves like a list rather than like text:

    * distinct runes in the decode (a number list uses ten to twelve of the twenty-nine)
    * the fraction of the block carried by its ten commonest runes
    * the same numbers on a shuffle of the block, read the same way, as the control
"""
import json
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(os.path.dirname(HERE), "src"))
import lane_384_phrase_keys as l384  # noqa: E402
import pscreen  # noqa: E402
from lane_503_em_climb import decode_align, decoded  # noqa: E402

N = 29
PATH = os.path.join(HERE, "lane_505_register.json")
IDX = l384.IDX
from lane_365_decoder_on_real import NAMES  # noqa: E402

NAME_TO_IDX = {name: i for i, name in enumerate(NAMES)}


def stats(seq, top=10):
    v = np.asarray(seq)
    counts = np.bincount(v, minlength=N)
    p = counts / counts.sum()
    nz = p[p > 0]
    ent = float(-(nz * np.log2(nz)).sum())
    order = np.sort(counts)[::-1]
    return dict(distinct=int((counts > 0).sum()), entropy=round(ent, 3),
                top10_share=round(float(order[:top].sum() / counts.sum()), 3))


def main():
    out = json.load(open(PATH)) if os.path.exists(PATH) else {}
    rows = out.setdefault("rows", {})
    QLOG = pscreen.mixture()
    pages = l384.m277.parse_master()
    corpus = json.load(open(os.path.join(HERE, "lane_503_corpus.json")))
    keys = {v["page"]: v["key"] for v in corpus["rows"].values() if v["length"] == 12}
    rng = np.random.default_rng(505)
    for page, key_s in sorted(keys.items()):
        if str(page) in rows:
            continue
        ct = np.asarray([IDX[c] for c in pages[page - 1] if c in IDX], dtype=np.int64)
        # the stored key is a transliteration; split it back into rune names greedily
        names, i = [], 0
        while i < len(key_s):
            for ln in (2, 1):
                if key_s[i:i + ln] in NAME_TO_IDX:
                    names.append(key_s[i:i + ln])
                    i += ln
                    break
            else:
                i += 1
        if len(names) != 12:
            print("page %2d: could not re-read the key %r" % (page, key_s), flush=True)
            continue
        key = np.asarray([NAME_TO_IDX[n] for n in names], dtype=np.int64)
        _, phi, kind = decode_align(ct, key, QLOG)
        real = stats(decoded(ct, key, phi, kind))
        nulls = []
        for _ in range(3):
            sh = ct.copy()
            rng.shuffle(sh)
            _, p2, k2 = decode_align(sh, key, QLOG)
            nulls.append(stats(decoded(sh, key, p2, k2)))
        rows[str(page)] = dict(real=real, null_max_distinct=max(n["distinct"] for n in nulls),
                              null_mean_top10=round(float(np.mean([n["top10_share"] for n in nulls])), 3))
        print("page %2d  distinct %2d  entropy %.3f  top10 %.3f   (shuffle: distinct %d, top10 %.3f)"
              % (page, real["distinct"], real["entropy"], real["top10_share"],
                 rows[str(page)]["null_max_distinct"], rows[str(page)]["null_mean_top10"]), flush=True)
        with open(PATH, "w") as fh:
            json.dump(out, fh, indent=2, sort_keys=True)
            fh.write("\n")
    if rows:
        worst = min(rows.items(), key=lambda kv: kv[1]["real"]["distinct"])
        flat = max(rows.items(), key=lambda kv: kv[1]["real"]["top10_share"])
        print("\nlowest distinct runes: page %s with %d (shuffle reaches %d)"
              % (worst[0], worst[1]["real"]["distinct"], worst[1]["null_max_distinct"]))
        print("most concentrated:     page %s with top-10 share %.3f (shuffle %.3f)"
              % (flat[0], flat[1]["real"]["top10_share"], flat[1]["null_mean_top10"]))
    return 0


if __name__ == "__main__":
    sys.exit(main())
