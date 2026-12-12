"""Lane 323: the image files themselves as the pad - the one uniform source in the artifacts.

The ciphertext's monogram is flat to 0.06 %, so whatever the keystream is, it is uniform (K-EX-12,
K-STAT-15).  The map has tried every *structured* source it can name: the primes, the totient stream,
the book's own text (K-EX-03, and lane 322 here), the code table bytes, clock families, hash
expansions.  Structured sources have non-flat monograms; compressed image bytes are the one thing in
the artifacts that is flat almost by construction.

So: take the bytes of a page image, reduce them mod 29, and use them as the pad for a page.  The
offset space is large, so the approach is the screen of lane 316 again - windows of twenty-five runes,
best of four phase shifts, summed - over the first hundred and fifty thousand byte offsets, then the
best few hundred decoded exactly.

Controls: a page enciphered from a known slice of the same file must be recovered, and the screen must
rank that offset highly.  A negative from this lane covers only the offsets scanned, on the files
named, and the report says so.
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
from lane_322_self_pad import screen_slices  # noqa: E402

IMG_DIR = "/tmp/lp_pages"
MAXOFF = 150000
KEEP = 250
Q = 0.775
CLEARTEXT = {1, 4, 5, 6, 7, 8, 9, 10, 11, 12, 15, 73}
TEST_PAGES = [2, 3, 17]


def pad_from(path, limit=MAXOFF + 400):
    with open(path, "rb") as fh:
        raw = fh.read(limit)
    return np.frombuffer(raw, dtype=np.uint8).astype(np.int32) % 29


def main():
    TAB = m264.bigram_table()
    LOG = TAB.reshape(29, 29).astype(np.float64)
    lex = lexicon()
    pages = m277.parse_master()
    IDX = m277.IDX
    out = {"max_offset": MAXOFF, "keep": KEEP, "test_pages": TEST_PAGES, "controls": {},
           "pages": {}}

    english = m285.to_idx(json.load(open(os.path.join(m277.LP, "analysis",
                                                      "lane_292_deep_check.json"),
                                         encoding="utf-8"))["pages"]["13"]["best_text"])
    # control on the first test page's own image
    pad0 = pad_from(os.path.join(IMG_DIR, "%02d.jpg" % (TEST_PAGES[0] - 1)))
    off_true = 7777
    key = [int(v) for v in pad0[off_true:off_true + 2 * len(english) + 10]]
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
    sc = screen_slices(enc, pad0[:MAXOFF + 400], LOG)
    order = np.argsort(-sc)
    rank = int(np.where(order == off_true)[0][0]) + 1
    s_true, path_true = dp_key(enc, key[:len(enc)], LOG)
    out["controls"]["image_pad_round_trip"] = {
        "file": "%02d.jpg" % (TEST_PAGES[0] - 1), "offset_true": off_true,
        "rank_of_true_offset": rank, "true_key_score": round(s_true, 4),
        "overlap": round(sum(1 for a, b in zip(path_true, english)) / len(english), 3),
        "pad_len": int(len(pad0))}
    print("control", out["controls"]["image_pad_round_trip"], flush=True)

    for n in TEST_PAGES:
        c = np.array([IDX[ch] for ch in pages[n - 1]], dtype=np.int32)
        for label, idx in (("same", n - 1), ("first", 0)):
            path = os.path.join(IMG_DIR, "%02d.jpg" % idx)
            if not os.path.exists(path):
                continue
            pad = pad_from(path)
            if len(pad) < len(c) + 60:
                continue
            sc = screen_slices(c, pad, LOG)
            order = np.argsort(-sc)[:KEEP]
            best = (-1e9, None, None)
            for o in order:
                ks = [int(v) for v in pad[o:o + len(c)]]
                if len(ks) < len(c):
                    continue
                s2, path_dec = dp_key(c, ks, LOG)
                if s2 > best[0]:
                    best = (s2, int(o), path_dec)
            text = render(best[2])
            cert = phrase_score(text, lex)
            tag = "%d_%s_%02d" % (n, label, idx)
            out["pages"][tag] = {"offset": best[1], "score": round(best[0], 4),
                                 "cert": cert, "text": text[:60]}
            print(tag, best[1], out["pages"][tag]["score"], cert["pairs"], flush=True)
    ranked = sorted(out["pages"].items(),
                    key=lambda kv: (-kv[1]["cert"]["pairs"], -kv[1]["score"]))
    out["best"] = [[k, v["offset"], v["score"], v["cert"]["pairs"]] for k, v in ranked]
    print(json.dumps(out["best"], ensure_ascii=False))
    with open(os.path.join(m264.LP, "analysis", "lane_323_image_pad.json"), "w",
              encoding="utf-8") as fh:
        json.dump(out, fh, ensure_ascii=False, indent=1)
    return 0


if __name__ == "__main__":
    sys.exit(main())
