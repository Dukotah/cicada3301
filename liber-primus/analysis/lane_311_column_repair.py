"""Lane 311: the combination nobody ran - column key, then a repair-aware decode.

Lane 310's control produced the most useful number of this whole thread: the plain column
estimator, which assumes positions i congruent to j modulo the key length all use key slot j,
recovers **13 of 13** slots on a ciphertext that carries repairs, on both simulations.  The
shifts are too few to spoil the columns (a repair moves about one position per column).

And yet lane 288, which used that estimator on the corpus, judged its keys by a *rigid* decode,
where a single repair destroys everything after it (lane 298: 0.616 of the text falls to 0.059).
The estimator and the decoder were never combined.

So: for every unsolved page, for lengths 11 and 13, take the column key and decode with the
prior-charged repair model of lane 306, then judge by adjacency of dictionary words (K-COR-55).
Controls: the two simulations of lanes 305-310 must come back through the same pipeline, and
the koan page must come back through an ordinary decode.

Cost is one decode per (page, length), not a search, so this scales where lane 291 did not.
"""
import json
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import lane_264_lp2_prime_scan as m264  # noqa: E402
import lane_277_master_gpos as m277  # noqa: E402
from lane_289_key_search import dp_decode, render  # noqa: E402
from lane_298_repair_simulation import known_plaintext  # noqa: E402
from lane_306_prior import encode, dp as dp_prior  # noqa: E402
from lane_310_em_init import column_key, ref_unigrams  # noqa: E402
from lane_301_phrase_certificate import phrase_score  # noqa: E402
from lane_293_certificate import lexicon  # noqa: E402

READABLE = {1, 4, 5, 6, 7, 8, 9, 10, 11, 12, 15, 73}
LENGTHS = [11, 13]
Q = 0.775


def main():
    TAB = m264.bigram_table()
    LOG = TAB.reshape(29, 29).astype(np.float64)
    UNI = ref_unigrams()
    lex = lexicon()
    pages = m277.parse_master()
    IDX = m277.IDX
    out = {"q": Q, "lengths": LENGTHS, "controls": {}, "pages": {}}

    long_plain = known_plaintext(LOG)
    rng0 = np.random.RandomState(3301)
    key_true = [int(x) for x in rng0.randint(29, size=13)]
    deep = json.load(open(os.path.join(m264.LP, "analysis", "lane_292_deep_check.json"),
                          encoding="utf-8"))
    kp = deep["pages"]["14"]["best_key"]
    koan_c = np.array([IDX[ch] for ch in pages[13]], dtype=np.int32)
    koan_plain = dp_decode(koan_c, kp, LOG)[1]

    for name, (plain, kt, cq) in {
            "long_two_step": (long_plain, key_true,
                              encode(long_plain, key_true, Q, np.random.RandomState(4242))),
            "short_two_step": (koan_plain, kp,
                               encode(koan_plain, kp, Q, np.random.RandomState(3301)))}.items():
        K0 = column_key(cq, 13, UNI)
        s, path = dp_prior(cq, K0, LOG)
        ov = sum(1 for a, b in zip(path, plain) if a == b) / len(plain)
        text = render(path)
        out["controls"][name] = {"key_slots_right": sum(1 for a, b in zip(K0, kt) if a == b),
                                 "overlap": round(ov, 3), "score": round(s, 4),
                                 "cert": phrase_score(text, lex), "text": text[:70]}
        print(name, out["controls"][name]["key_slots_right"], out["controls"][name]["overlap"],
              out["controls"][name]["cert"], flush=True)

    s_k, path_k = dp_decode(koan_c, kp, LOG)
    out["controls"]["koan_plain"] = {"score": round(s_k, 4),
                                     "cert": phrase_score(render(path_k), lex)}

    for n, txt in enumerate(pages, start=1):
        if n in READABLE or len(txt) < 40:
            continue
        c = np.array([IDX[ch] for ch in txt], dtype=np.int32)
        best = None
        for L in LENGTHS:
            K0 = column_key(c, L, UNI)
            s, path = dp_prior(c, K0, LOG)
            text = render(path)
            cert = phrase_score(text, lex)
            row = {"L": L, "score": round(s, 4), "cert": cert, "text": text[:70], "key": K0}
            if best is None or (cert["pairs"], cert["longest_phrase"]) > (best["cert"]["pairs"],
                                                                        best["cert"]["longest_phrase"]):
                best = row
        out["pages"][str(n)] = best
        print(n, best["L"], best["score"], best["cert"]["pairs"],
              best["cert"]["longest_phrase"], flush=True)
    ranked = sorted(out["pages"].items(),
                     key=lambda kv: (-kv[1]["cert"]["pairs"], -kv[1]["cert"]["longest_phrase"]))
    out["ranked"] = [[k, v["cert"]["pairs"], v["cert"]["longest_phrase"], v["score"]]
                     for k, v in ranked[:10]]
    out["pair_hits"] = [[k, v["cert"]["pairs"]] for k, v in ranked if v["cert"]["pairs"] > 0]
    print(json.dumps(out["ranked"], ensure_ascii=False))
    print("PAIRS", out["pair_hits"])
    with open(os.path.join(m264.LP, "analysis", "lane_311_column_repair.json"), "w",
              encoding="utf-8") as fh:
        json.dump(out, fh, ensure_ascii=False, indent=1)
    return 0


if __name__ == "__main__":
    sys.exit(main())
