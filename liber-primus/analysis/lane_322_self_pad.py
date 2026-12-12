"""Lane 322: the book's own text as the pad, at every offset, under the repair model.

K-EX-03 swept about two hundred *external* texts as a running key, both signs, both atbash, all
offsets, skip-aware.  K-EX-23 swept a prime-indexed key into the book.  Neither is the simplest
self-referential construction an author could choose: take your own book, start anywhere in it, and
add it to the page.

It has never been tested, and it is cheap, because a pad offset is a slice - there are 15 933 of them
in the master and no key search at all.  So for every unsolved page, every offset of the master's own
rune stream is a candidate pad, screened by the piecewise window screen of lane 316 (which tolerates
the repair), and the best few hundred are decoded exactly by the repair-aware dynamic program.

Two pads are tried: the whole master, and only the pages whose plaintext this project can read (a
2 000-rune pad of *plaintext*, which is what an author who wanted a self-key would reach for), each
forwards and backwards, both signs.

Controls: a page generated from a real master slice must come back, and the slice's offset must rank
highly in the screen.  Without that, fifteen thousand offsets and no hit means nothing.
"""
import json
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import lane_264_lp2_prime_scan as m264  # noqa: E402
import lane_277_master_gpos as m277  # noqa: E402
import lane_285_vigenere_check as m285  # noqa: E402
from lane_289_key_search import render  # noqa: E402
from lane_301_phrase_certificate import phrase_score  # noqa: E402
from lane_293_certificate import lexicon  # noqa: E402
from lane_318_four_keys import dp_key  # noqa: E402

CLEARTEXT = {1, 4, 5, 6, 7, 8, 9, 10, 11, 12, 15, 73}
W = 25
SHIFTS = (0, 1, 2, 3)
Q = 0.775
KEEP = 300


def screen_slices(c, pad, LOG):
    """piecewise-window score for every slice of `pad` of length len(c), vectorised over offsets"""
    n = len(c)
    swv = np.lib.stride_tricks.sliding_window_view(pad, W)   # (len(pad)-W+1, W)
    m = len(pad) - n
    total = np.zeros(max(1, m))
    for start in range(0, n - W, W):
        seg = c[start:start + W]
        best = np.full(max(1, m), -1e18)
        for sh in SHIFTS:
            a = start + sh
            block = swv[a:a + m]
            if block.shape[0] < m:
                m_use = block.shape[0]
            else:
                m_use = m
            p = (seg[None, :] - block[:m_use]) % 29
            sc = LOG[p[:, :-1], p[:, 1:]].mean(axis=1)
            best[:m_use] = np.maximum(best[:m_use], sc)
        total += best
    return total


def main():
    TAB = m264.bigram_table()
    LOG = TAB.reshape(29, 29).astype(np.float64)
    lex = lexicon()
    pages = m277.parse_master()
    IDX = m277.IDX
    master = np.array([IDX[ch] for ch in "".join(pages)], dtype=np.int32)
    readable = np.array([IDX[ch] for n in sorted(CLEARTEXT) for ch in pages[n - 1]], dtype=np.int32)
    out = {"pads": {"master": int(len(master)), "readable": int(len(readable))},
           "W": W, "keep": KEEP, "controls": {}, "pages": {}}

    # control: a page made from a real master slice must be found
    english = m285.to_idx(json.load(open(os.path.join(m277.LP, "analysis",
                                                      "lane_292_deep_check.json"),
                                         encoding="utf-8"))["pages"]["13"]["best_text"])
    off_true = 4200
    key = [int(v) for v in master[off_true:off_true + 2 * len(english) + 10]]
    rng = np.random.RandomState(3301)
    enc, pos = [], 0
    for p in english:
        v = (p + key[pos]) % 29
        pos += 1
        if enc and v == enc[-1] and rng.rand() < Q:
            v = (enc[-1] + 1 + int(rng.randint(28))) % 29
            pos += 1
        enc.append(v)
    enc = np.array(enc, dtype=np.int32)
    sc = screen_slices(enc, master, LOG)
    rank = int(np.argsort(-sc).tolist().index(off_true)) + 1
    s_best, path_best = dp_key(enc, key, LOG)
    # the same ciphertext decoded with the top-ranked slice instead
    off_top = int(np.argmax(sc))
    s_top, path_top = dp_key(enc, [int(v) for v in master[off_top:off_top + len(enc)]], LOG)
    out["controls"]["self_pad_round_trip"] = {
        "offset_true": off_true, "rank_of_true_offset": rank,
        "true_key_score": round(s_best, 4),
        "true_key_overlap": round(sum(1 for a, b in zip(path_best, english)) / len(english), 3),
        "top_offset": off_top, "top_key_score": round(s_top, 4)}
    print("control", out["controls"]["self_pad_round_trip"], flush=True)

    for name, pad0 in (("master", master), ("readable", readable)):
        for direction in ("fwd", "rev"):
            pad = pad0 if direction == "fwd" else pad0[::-1]
            tag = "%s_%s" % (name, direction)
            best = {}
            for n, txt in enumerate(pages, start=1):
                if n in CLEARTEXT or len(txt) < 40:
                    continue
                c = np.array([IDX[ch] for ch in txt], dtype=np.int32)
                if len(pad) < len(c) + 30:
                    continue
                sc = screen_slices(c, pad, LOG)
                order = np.argsort(-sc)[:KEEP]
                bb = (-1e9, None, None)
                for o in order:
                    ks = [int(v) for v in pad[o:o + len(c)]]
                    s2, path = dp_key(c, ks, LOG)
                    if s2 > bb[0]:
                        bb = (s2, int(o), path)
                text = render(bb[2])
                cert = phrase_score(text, lex)
                best[str(n)] = {"offset": bb[1], "score": round(bb[0], 4), "cert": cert,
                                "text": text[:60]}
            ranked = sorted(best.items(), key=lambda kv: -kv[1]["cert"]["pairs"])
            out["pages"][tag] = {"best": [[k, v["offset"], v["score"], v["cert"]["pairs"]]
                                          for k, v in ranked[:6]],
                                 "pair_hits": [[k, v["cert"]["pairs"]] for k, v in ranked
                                               if v["cert"]["pairs"] > 0],
                                 "top_score": ranked[0][1]["score"] if ranked else None}
            print(tag, out["pages"][tag]["best"][:3], "PAIRS", out["pages"][tag]["pair_hits"],
                  flush=True)
            with open(os.path.join(m264.LP, "analysis", "lane_322_self_pad.json"), "w",
                      encoding="utf-8") as fh:
                json.dump(out, fh, ensure_ascii=False, indent=1)
    with open(os.path.join(m264.LP, "analysis", "lane_322_self_pad.json"), "w",
              encoding="utf-8") as fh:
        json.dump(out, fh, ensure_ascii=False, indent=1)
    return 0


if __name__ == "__main__":
    sys.exit(main())
