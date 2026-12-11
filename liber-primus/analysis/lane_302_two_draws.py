"""Lane 302: the stream scan the map says was never done - a repair that eats a draw.

K-EX-18 excluded every plaintext-independent keystream by the doublet rate: for c = p + k
with k independent of p, P(c_i = c_i+1) is exactly 1/29 for any key law, and the book reads
1/130.  But that argument presumes the written rune is a pure function of plaintext and
stream.  Under the re-draw mechanism the rate belongs to the filter, not to the stream
(K-EX-18 says so itself, as its escape route (a)), and then the exclusion is void - and the
encoder's second draw consumes an extra step of the stream, which desynchronises a straight
scan after a few dozen runes.

Lane 299's repair-aware decoder read the *previous* written rune to recover the plaintext
the encoder refused to write, but it kept the key phase advancing by one.  This lane fixes
the model: at a repair the refused draw and the replacement are two draws, so the stream
index advances by two.

State is (o, prev) with o = stream index minus position, seeded over every start offset at
once, so a repair is the transition that raises o by one.  The score is the English bigram
table; the certificate is adjacency of dictionary words (K-COR-55).

Control: the AN END page's own plaintext, encrypted with the totient stream and then repaired
at the block's rate, must come back.  If it does not, the model is wrong and nothing else here
means anything.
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
BEAM = 4
OMAX = 34
Q = 0.775


def streams(n=40000):
    primes = m263.primes(n)
    return {"totient": [(p - 1) % 29 for p in primes], "prime": [p % 29 for p in primes]}


def dp_two_draws(c, ks, LOG, sign=1, beam=BEAM, omax=OMAX):
    """keystream index advances 2 at a repair; one DP spans all start offsets"""
    cl = [int(x) for x in c]
    n = len(cl)
    key = ks if sign == 1 else [(-x) % 29 for x in ks]
    states = {(o, 0): (0.0, []) for o in range(29)}
    for i, cv in enumerate(cl):
        new = {}
        for (o, prev), (sc, path) in states.items():
            s = i + o
            if s >= len(key) or o > omax + 28:
                continue
            p = (cv - key[s]) % 29
            ns = sc + LOG[prev, p]
            k = (o, p)
            if k not in new or new[k][0] < ns:
                new[k] = (ns, path + [p])
            if i > 0 and cv != cl[i - 1]:
                pr = (cl[i - 1] - key[s]) % 29
                nr = sc + LOG[prev, pr]
                k2 = (o + 1, pr)
                if k2 not in new or new[k2][0] < nr:
                    new[k2] = (nr, path + [pr])
        # keep the best few per offset, so no offset hypothesis is lost to the beam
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


def repair_stream(plain, ks, q, rng):
    """encode with the stream, then re-draw where the output would repeat"""
    out, s, repaired = [], 0, 0
    for p in plain:
        c = (p + ks[s % len(ks)]) % 29
        s += 1
        if out and c == out[-1] and rng.rand() < q:
            c = (out[-1] + 1 + int(rng.randint(28))) % 29
            s += 1                      # the replacement is a second draw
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
    out = {"q": Q, "beam": BEAM, "omax": OMAX, "controls": {}}

    anend_c = np.array([IDX[ch] for ch in pages[71]], dtype=np.int32)
    s_clean, path_clean = dp_two_draws(anend_c, ks, LOG)
    out["controls"]["anend_unrepaired"] = {"score": round(s_clean, 4),
                                           "text": render(path_clean[:60])}
    # the page as transcribed is the ciphertext; its plaintext is what the control must start
    # from, or the simulation encrypts a ciphertext and the check measures nothing
    anend = path_clean
    rng = np.random.RandomState(3301)
    cq, repaired = repair_stream(anend, ks, Q, rng)
    s, path = dp_two_draws(cq, ks, LOG)
    out["controls"]["anend_repaired"] = {
        "runes": len(anend), "repaired": repaired, "score": round(s, 4),
        "overlap": round(sum(1 for a, b in zip(path, anend) if a == b) / len(anend), 3),
        "text": render(path[:60])}
    rng2 = np.random.RandomState(77)
    shuf = list(anend)
    rng2.shuffle(shuf)
    cq2, _rep2 = repair_stream(shuf, ks, Q, rng2)
    s2, path2 = dp_two_draws(cq2, ks, LOG)
    out["controls"]["shuffled_anend_repaired"] = {
        "score": round(s2, 4),
        "overlap": round(sum(1 for a, b in zip(path2, shuf) if a == b) / len(shuf), 3),
        "text": render(path2[:60])}

    best = {}
    for pname, ks2 in st.items():
        for sign in (1, -1):
            tag = "%s_%+d" % (pname, sign)
            for n, txt in enumerate(pages, start=1):
                if n in READABLE or len(txt) < 40:
                    continue
                c = np.array([IDX[ch] for ch in txt], dtype=np.int32)
                sc, path = dp_two_draws(c, ks2, LOG, sign)
                text = render(path)
                cert = phrase_score(text, lex)
                if tag not in best or sc > best[tag][1]:
                    best[tag] = (n, round(sc, 4), cert, text[:60])
    ranked = sorted(best.items(), key=lambda kv: -kv[1][1])
    out["scan"] = {"combinations": len(best), "best": ranked[:6],
                   "adjacent_pair_hits": [[k, v[0], v[2]["pairs"], v[2]["longest_phrase"]]
                                          for k, v in ranked if v[2]["pairs"] > 0]}
    print(json.dumps(out["controls"], ensure_ascii=False, indent=1))
    print(json.dumps([(k, v[0], v[1]) for k, v in ranked[:6]], ensure_ascii=False))
    print("PAIRS", out["scan"]["adjacent_pair_hits"])
    with open(os.path.join(m264.LP, "analysis", "lane_302_two_draws.json"), "w",
              encoding="utf-8") as fh:
        json.dump(out, fh, ensure_ascii=False, indent=1)
    return 0


if __name__ == "__main__":
    sys.exit(main())
