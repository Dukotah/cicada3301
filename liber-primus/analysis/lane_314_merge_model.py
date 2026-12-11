"""Lane 314: the other reading of the deficit - a merged glyph, which deletes a stream step.

K-OPEN-14 has two readings and this project has only ever decoded one of them.  The re-draw
(lanes 299-302) says the encoder refused to write a rune and drew again, so the plaintext at that
position comes from the *previous* written rune.  The merged-glyph reading says the transcriber saw
a doubled glyph and wrote it once: the missing rune was never a choice, its plaintext is lost, and
the stream advanced past it.

The two models differ in one line:
  re-draw:  plaintext from c(i-1);  stream advances two
  merge:    plaintext from c(i);    stream advances two, and nothing is emitted for the lost rune

If the merge reading is right, every decoder built on this transcription has been reading a text
with about 2.7% of its stream steps missing, which no rigid alignment survives - the same failure
K-COR-53 measured for the re-draw, by a different route.

The merge branch is not free: a merge happens where the natural ciphertext would repeat its
predecessor, which is 1 position in 29, and about three quarters of those were merged (K-STAT-21),
so the branch costs log(0.775/29).  Without that price the decoder simply drops runes whenever the
honest bigram is poor, which is what a first version of this lane did - it shortened the AN END
page from 85 runes to 52 and called that a decode.
"""
import json
import math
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
BEAM = 4
Q = 0.775
LP_MERGE = math.log(Q / 29.0)
OMAX = 34


def streams(n=40000):
    primes = m263.primes(n)
    return {"totient": [(p - 1) % 29 for p in primes], "prime": [p % 29 for p in primes]}


def dp_merge(c, ks, LOG, sign=1, beam=BEAM, omax=OMAX, lp_merge=LP_MERGE):
    cl = [int(x) for x in c]
    n = len(cl)
    key = ks if sign == 1 else [(-x) % 29 for x in ks]
    states = {(o, 0): (0.0, []) for o in range(29)}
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
            if i > 0 and cv != cl[i - 1] and o + 1 <= omax and s + 1 < len(key):
                nm = ns + lp_merge        # a ghost rune consumed a stream step and was not written
                k2 = (o + 1, p)
                if k2 not in new or new[k2][0] < nm:
                    new[k2] = (nm, list(path))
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


def merge_stream(plain, ks, q, rng):
    """encipher with the stream, then write only one rune where two would have been equal"""
    enc, kept, s, merged = [], [], 0, 0
    for p in plain:
        v = (p + ks[s % len(ks)]) % 29
        s += 1
        if enc and v == enc[-1] and rng.rand() < q:
            merged += 1
            continue
        enc.append(v)
        kept.append(p)
    return np.array(enc, dtype=np.int32), kept, merged


def main():
    TAB = m264.bigram_table()
    LOG = TAB.reshape(29, 29).astype(np.float64)
    lex = lexicon()
    pages = m277.parse_master()
    IDX = m277.IDX
    st = streams()
    ks = st["totient"]
    out = {"q": Q, "lp_merge": round(LP_MERGE, 3), "controls": {}, "pages": {}}

    # the AN END plaintext under a rigid decode of the totient stream - the page is not merged,
    # so this is the honest reading and the control's plaintext
    anend_c = np.array([IDX[ch] for ch in pages[71]], dtype=np.int32)
    anend_plain = [int((int(anend_c[i]) - ks[i]) % 29) for i in range(len(anend_c))]
    out["controls"]["anend_rigid"] = {"score_text": render(anend_plain)[:50]}

    rng = np.random.RandomState(3301)
    enc, kept, merged = merge_stream(anend_plain, ks, Q, rng)
    s_m, path_m = dp_merge(enc, ks, LOG)
    out["controls"]["merge_round_trip"] = {
        "runes_in": len(anend_plain), "runes_out": int(len(enc)), "merged": merged,
        "score": round(s_m, 4),
        "kept_share_recovered": round(sum(1 for a, b in zip(path_m, kept) if a == b)
                                      / max(1, len(kept)), 3),
        "text": render(path_m[:60])}
    s0, path0 = dp_merge(anend_c, ks, LOG)
    out["controls"]["anend_unmerged"] = {"score": round(s0, 4), "text": render(path0[:60])}
    print(json.dumps(out["controls"], ensure_ascii=False, indent=1), flush=True)

    best = {}
    for pname, ks2 in st.items():
        for sign in (1, -1):
            tag = "%s_%+d" % (pname, sign)
            for n, txt in enumerate(pages, start=1):
                if n in READABLE or len(txt) < 40:
                    continue
                c = np.array([IDX[ch] for ch in txt], dtype=np.int32)
                sc, path = dp_merge(c, ks2, LOG, sign)
                text = render(path)
                cert = phrase_score(text, lex)
                if tag not in best or sc > best[tag][1]:
                    best[tag] = (n, round(sc, 4), cert, text[:60])
    ranked = sorted(best.items(), key=lambda kv: -kv[1][1])
    out["scan"] = {"combinations": len(best),
                   "best": [[k, v[0], v[1], v[2]["pairs"]] for k, v in ranked[:8]],
                   "pair_hits": [[k, v[0], v[2]["pairs"]] for k, v in ranked if v[2]["pairs"] > 0]}
    print(json.dumps(out["scan"]["best"][:6], ensure_ascii=False))
    print("PAIRS", out["scan"]["pair_hits"])
    with open(os.path.join(m264.LP, "analysis", "lane_314_merge_model.json"), "w",
              encoding="utf-8") as fh:
        json.dump(out, fh, ensure_ascii=False, indent=1)
    return 0


if __name__ == "__main__":
    sys.exit(main())
