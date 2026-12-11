"""Lane 313: the generator families re-scanned through the two-draw decoder (K-OPEN-18).

K-EX-18 excluded every plaintext-independent keystream from the doublet rate, and K-OPEN-18
records why that exclusion no longer binds: with a re-draw the rate belongs to the filter, and the
encoder's second draw costs the stream a step, which is exactly what a straight scan cannot
survive.  Lane 302 built and validated the decoder that can (round trip 0.976 overlap, shuffled
control 0.035).  This lane points it at the clock families.

Scope, stated honestly: the eight authenticated author timestamps, three families (MT19937 output
mod 29, SHA-256 in counter mode, drand48), every unsolved page, judged by the adjacency
certificate.  This is not the whole clock space - the map's sweeps cover millions of seconds - it
is the small set of seeds with a prior reason to be there, run through the model that was missing.

Control: real English plaintext (the recovered koan page) enciphered with the MT19937 keystream of
one of those seeds and repaired at the block's rate, then read back through the identical
pipeline.  Random plaintext cannot serve as a control here: with no language signal there is
nothing to recover, and a first attempt with random plaintext scored 0.042 overlap for exactly
that reason.
"""
import json
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import lane_264_lp2_prime_scan as m264  # noqa: E402
import lane_277_master_gpos as m277  # noqa: E402
import lane_285_vigenere_check as m285  # noqa: E402
import lane_clock_families as cf  # noqa: E402
from lane_302_two_draws import dp_two_draws  # noqa: E402
from lane_289_key_search import render  # noqa: E402
from lane_301_phrase_certificate import phrase_score  # noqa: E402
from lane_293_certificate import lexicon  # noqa: E402

READABLE = {1, 4, 5, 6, 7, 8, 9, 10, 11, 12, 15, 73}
STAMPS = {"prime_echo": 1356827461, "cicada": 1357128136, "message.txt.asc": 1357171726,
          "message.txt": 1357171737, "tmp/wisdom": 1357176222, "tmp/folly": 1357176310,
          "gzip header": 1357273113, "signature": 1357171691}
FAMS = {"mt": cf.mt_keys, "sha256": cf.sha256_keys, "drand48": cf.drand48_keys}
MAXLEN = 900
Q = 0.775


def main():
    TAB = m264.bigram_table()
    LOG = TAB.reshape(29, 29).astype(np.float64)
    lex = lexicon()
    pages = m277.parse_master()
    IDX = m277.IDX
    out = {"stamps": STAMPS, "families": list(FAMS), "q": Q, "controls": {}, "pages": {}}

    block = []
    for n, txt in enumerate(pages, start=1):
        if n in READABLE or len(txt) < 40:
            continue
        block.append((n, np.array([IDX[ch] for ch in txt], dtype=np.int32)))

    deep = json.load(open(os.path.join(m264.LP, "analysis", "lane_292_deep_check.json"),
                          encoding="utf-8"))
    seed = 1357171737
    ks_c = [int(x) for x in cf.mt_keys([seed], MAXLEN)[0]]
    plain = m285.to_idx(deep["pages"]["13"]["best_text"])
    rng = np.random.RandomState(3301)
    c, pos = [], 0
    for pv in plain:
        v = (int(pv) + ks_c[pos]) % 29
        pos += 1
        if c and v == c[-1] and rng.rand() < Q:
            v = (c[-1] + 1 + int(rng.randint(28))) % 29
            pos += 1
        c.append(v)
    sc, path = dp_two_draws(np.array(c, dtype=np.int32), ks_c, LOG)
    out["controls"]["round_trip_mt"] = {
        "runes": len(plain), "score": round(sc, 4),
        "overlap": round(sum(1 for a, b in zip(path, plain) if a == b) / len(plain), 3)}
    print("control", out["controls"]["round_trip_mt"], flush=True)

    best = {}
    for fam, fn in FAMS.items():
        keys = fn(list(STAMPS.values()), MAXLEN)
        for si, sname in enumerate(STAMPS):
            ks = [int(x) for x in keys[si]]
            for n, c in block:
                s2, path2 = dp_two_draws(c, ks, LOG)
                text = render(path2)
                cert = phrase_score(text, lex)
                tag = "%s/%s" % (fam, sname)
                if tag not in best or s2 > best[tag][1]:
                    best[tag] = (n, round(s2, 4), cert, text[:60])
    ranked = sorted(best.items(), key=lambda kv: -kv[1][1])
    out["scan"] = {"combinations": len(best),
                   "best": [[k, v[0], v[1], v[2]["pairs"]] for k, v in ranked[:8]],                   "pair_hits": [[k, v[0], v[2]["pairs"]] for k, v in ranked if v[2]["pairs"] > 0]}
    print(json.dumps(out["scan"]["best"][:6], ensure_ascii=False))
    print("PAIRS", out["scan"]["pair_hits"])
    with open(os.path.join(m264.LP, "analysis", "lane_313_clock_two_draws.json"), "w",
              encoding="utf-8") as fh:
        json.dump(out, fh, ensure_ascii=False, indent=1)
    return 0


if __name__ == "__main__":
    sys.exit(main())
