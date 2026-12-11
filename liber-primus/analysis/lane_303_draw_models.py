"""Lane 303: how many draws a repair eats, and every offset model, for the book's own streams.

Lane 302 validated a decoder where a repair consumes one extra draw, and found nothing with
the totient and prime streams.  But "the repair eats exactly one draw" is an assumption, and
K-OPEN-18 leaves the family open.  Three models are equally natural and they decode differently:

  * d = 0: the repair replaces the rune *after* the stream has advanced once, so nothing extra
    is consumed (this is lane 299's decoder, which scanned only these two streams once);
  * d = 1: the refused draw plus the replacement, which lane 302 ran;
  * d = 2: the encoder rejects and redraws twice, e.g. a rule that also avoids a rune two back.

This lane runs d from 0 to 3 for both streams of the book's own generator, both signs, and also
with the page's own number as the start of the stream (a page-derived phase, since the book
does start its ciphertext at page-dependent places elsewhere), and judges every candidate by
adjacency of dictionary words.

Controls: the round trip of lane 302 must reproduce at d = 1, and the same construction at
d = 0 and d = 2 must reproduce only when decoded with its own d, so the test shows which model
is the true one rather than assuming it.
"""
import json
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import lane_264_lp2_prime_scan as m264  # noqa: E402
import lane_277_master_gpos as m277  # noqa: E402
import lane_263_anend_std as m263  # noqa: E402
from lane_289_key_search import render  # noqa: E402
from lane_301_phrase_certificate import phrase_score  # noqa: E402
from lane_293_certificate import lexicon  # noqa: E402

READABLE = {1, 4, 5, 6, 7, 8, 9, 10, 11, 12, 15, 73}
BEAM = 2
Q = 0.775
DS = [0, 1, 2, 3]


def streams(n=40000):
    primes = m263.primes(n)
    return {"totient": [(p - 1) % 29 for p in primes], "prime": [p % 29 for p in primes]}


def dp(c, ks, LOG, d, sign=1, beam=BEAM, start_offsets=range(29)):
    cl = [int(x) for x in c]
    n = len(cl)
    key = ks if sign == 1 else [(-x) % 29 for x in ks]
    states = {(o, 0): (0.0, []) for o in start_offsets}
    for i, cv in enumerate(cl):
        new = {}
        for (o, prev), (sc, path) in states.items():
            s = i + o
            if s >= len(key):
                continue
            p = (cv - key[s]) % 29
            ns = sc + LOG[prev, p]
            k = (o, p)
            if k not in new or new[k][0] < ns:
                new[k] = (ns, path + [p])
            if i > 0 and cv != cl[i - 1]:
                pr = (cl[i - 1] - key[s]) % 29
                nr = sc + LOG[prev, pr]
                k2 = (o + d, pr)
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


def repair_stream(plain, ks, q, rng, d):
    out, s, repaired = [], 0, 0
    for p in plain:
        c = (p + ks[s % len(ks)]) % 29
        s += 1
        if out and c == out[-1] and rng.rand() < q:
            c = (out[-1] + 1 + int(rng.randint(28))) % 29
            s += d
            repaired += 1
        out.append(c)
    return np.array(out, dtype=np.int32), repaired


def main():
    TAB = m264.bigram_table()
    LOG = TAB.reshape(29, 29).astype(np.float64)
    lex = lexicon()
    pages = m277.parse_master()
    IDX = m277.IDX
    st = streams()
    ks = st["totient"]
    out = {"q": Q, "ds": DS, "controls": {}}

    anend_c = np.array([IDX[ch] for ch in pages[71]], dtype=np.int32)
    plain = dp(anend_c, ks, LOG, d=1)[1]
    for d_true in DS:
        rng = np.random.RandomState(3301)
        cq, repaired = repair_stream(plain, ks, Q, rng, d_true)
        row = {"repaired": repaired}
        for d_try in DS:
            s, path = dp(cq, ks, LOG, d_try)
            row["decoded_with_%d" % d_try] = {
                "score": round(s, 4),
                "overlap": round(sum(1 for a, b in zip(path, plain) if a == b) / len(plain), 3)}
        out["controls"]["encoded_d%d" % d_true] = row

    best = {}
    for pname, ks2 in st.items():
        for sign in (1, -1):
            for d in [0, 2]:
                for mode in ("all_starts", "page_start"):
                    tag = "%s_%+d_d%d_%s" % (pname, sign, d, mode)
                    for n, txt in enumerate(pages, start=1):
                        if n in READABLE or len(txt) < 40:
                            continue
                        starts = range(29) if mode == "all_starts" else [(n * 7) % 29]
                        c = np.array([IDX[ch] for ch in txt], dtype=np.int32)
                        sc, path = dp(c, ks2, LOG, d, sign, start_offsets=starts)
                        text = render(path)
                        cert = phrase_score(text, lex)
                        if tag not in best or sc > best[tag][1]:
                            best[tag] = (n, round(sc, 4), cert, text[:60])
    ranked = sorted(best.items(), key=lambda kv: -kv[1][1])
    out["scan"] = {"combinations": len(best),
                   "best": [[k, v[0], v[1], v[2]["pairs"]] for k, v in ranked[:8]],
                   "pair_hits": [[k, v[0], v[2]["pairs"]] for k, v in ranked if v[2]["pairs"] > 0]}
    print(json.dumps(out["controls"], ensure_ascii=False, indent=1))
    print(json.dumps(out["scan"]["best"], ensure_ascii=False))
    print("PAIRS", out["scan"]["pair_hits"])
    with open(os.path.join(m264.LP, "analysis", "lane_303_draw_models.json"), "w",
              encoding="utf-8") as fh:
        json.dump(out, fh, ensure_ascii=False, indent=1)
    return 0


if __name__ == "__main__":
    sys.exit(main())
