"""Lane 299: a decoder that knows about the repair, and what it recovers.

Lane 297: the unsolved block changes about three-quarters of the runes that would have
repeated their predecessor, and touches nothing else (lag 1 only, ratio 0.225, z -16.95).
Lane 298: at that rate a key search collapses - simulated recovery falls from 0.616 of the
plaintext clean to 0.059 at the observed rate - which is why every keyed attack on this
book has failed, this project's included.

But a repair leaks its own correction.  If the encoder writes something else instead of a
rune that would have equalled its predecessor, then at a repaired position the *true*
output was the predecessor's rune, so the plaintext there is p = c(i-1) - k(i), computed
from the written rune before it, not from the noise.  A decoder that offers, at each
position, an honest branch (p = c(i) - k) and a repaired branch (p = c(i-1) - k) can
therefore still read a repaired page.

This lane (a) proves that decoder works by recovering the same simulated ciphertext lane 298
could not, and (b) points it at the corpus: the AN END totient keystream and the prime
keystream, every offset and both signs, on every unsolved page, plus the Vigenere key search
for the control pages.
"""
import json
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import lane_264_lp2_prime_scan as m264  # noqa: E402
import lane_277_master_gpos as m277  # noqa: E402
from lane_289_key_search import dp_decode, render  # noqa: E402
from lane_293_certificate import lexicon  # noqa: E402
from lane_295_word_certificate import longcov  # noqa: E402
from lane_298_repair_simulation import known_plaintext, repair  # noqa: E402

READABLE = {1, 4, 5, 6, 7, 8, 9, 10, 11, 12, 15, 73}
LAG = 1


def greedy_repair(c, key, LOG):
    """honest or repaired branch at each position, best bigram, one path"""
    cl = [int(x) for x in c]
    L = len(key)
    j, prev, tot = 0, 0, 0.0
    path = []
    for i, cv in enumerate(cl):
        p = (cv - key[j]) % 29
        best = (LOG[prev, p], p, "honest")
        if i > 0 and cl[i] != cl[i - 1]:
            pr = (cl[i - 1] - key[j]) % 29
            alt = (LOG[prev, pr], pr, "repair")
            if alt[0] > best[0]:
                best = alt
        tot += best[0]
        prev = best[1]
        j = (j + 1) % L
        path.append(prev)
    return tot / max(1, len(cl) - 1), path


def dp_repair(c, key, LOG, beam=6):
    cl = [int(x) for x in c]
    L = len(key)
    states = {(0, 0): (0.0, [])}
    for i, cv in enumerate(cl):
        new = {}
        for (kp, prev), (sc, path) in states.items():
            p = (cv - key[kp]) % 29
            ns = sc + LOG[prev, p]
            k2 = ((kp + 1) % L, p)
            if k2 not in new or new[k2][0] < ns:
                new[k2] = (ns, path + [p])
            if i > 0 and cv != cl[i - 1]:
                pr = (cl[i - 1] - key[kp]) % 29
                nr = sc + LOG[prev, pr]
                k3 = ((kp + 1) % L, pr)
                if k3 not in new or new[k3][0] < nr:
                    new[k3] = (nr, path + [pr])
        by = {}
        for (kp, prev), v in new.items():
            by.setdefault(kp, []).append((v[0], prev, v[1]))
        states = {}
        for kp, lst in by.items():
            lst.sort(key=lambda t: -t[0])
            for sc, prev, path in lst[:beam]:
                states[(kp, prev)] = (sc, path)
    sc, path = max(states.values(), key=lambda v: v[0])
    return sc / max(1, len(cl) - 1), path


def climb(c, L, LOG, rng, restarts=8, sweeps=3):
    best = (-1e9, None, None)
    for _ in range(restarts):
        key = [int(rng.randint(29)) for _ in range(L)]
        s = greedy_repair(c, key, LOG)[0]
        for _ in range(sweeps):
            improved = False
            for j in range(L):
                cur = key[j]
                for v in range(29):
                    key[j] = v
                    t = greedy_repair(c, key, LOG)[0]
                    if t > s + 1e-9:
                        s, cur, improved = t, v, True
                key[j] = cur
            if not improved:
                break
        sdp, path = dp_repair(c, key, LOG)
        if sdp > best[0]:
            best = (sdp, list(key), path)
    return best


def control(LOG):
    seq = known_plaintext(LOG)
    rng0 = np.random.RandomState(3301)
    key_true = [int(x) for x in rng0.randint(29, size=13)]
    enc = [(seq[i] + key_true[i % 13]) % 29 for i in range(len(seq))]
    rng = np.random.RandomState(4242)
    cq, repaired = repair(enc, 0.775, rng)
    s, key, path = climb(cq, 13, LOG, rng)
    overlap = sum(1 for a, b in zip(path, seq) if a == b) / len(seq)
    return {"plain_len": len(seq), "repaired": repaired,
            "repaired_share": round(repaired / len(seq), 4), "key": key_true,
            "recovered_key": key,
            "key_slots_right": sum(1 for a, b in zip(key, key_true) if a == b),
            "score": round(s, 4), "overlap": round(overlap, 3),
            "text": render(path[:70]),
            "naive_overlap_lane298": 0.059}


def keystreams(LP):
    """AN END torch: totient stream and prime stream, both signs, all offsets"""
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    import lane_263_anend_std as m263
    primes = m263.primes(40000)
    tots = [p - 1 for p in primes]
    return {"totient": tots, "prime": primes}


def main():
    TAB = m264.bigram_table()
    LOG = TAB.reshape(29, 29).astype(np.float64)
    lex = lexicon()
    pages = m277.parse_master()
    IDX = m277.IDX
    out = {"control": control(LOG)}

    streams = keystreams(m264.LP)
    best_stream = {}
    for name, vals in streams.items():
        ks29 = [v % 29 for v in vals]
        for sign in (1, -1):
            for off in range(0, 29):
                sh = ks29[off:] + ks29[:off]
                worst = None
                for n, txt in enumerate(pages, start=1):
                    if n in READABLE or len(txt) < 40:
                        continue
                    c = [IDX[ch] for ch in txt]
                    s, path = greedy_repair(c, [sign * x % 29 for x in sh[:len(c)]], LOG)
                    if worst is None or s > worst[1]:
                        worst = (n, round(s, 4), render(path[:40]))
                key = "%s_%+d_%d" % (name, sign, off)
                best_stream[key] = worst
    ranked = sorted(best_stream.items(), key=lambda kv: -kv[1][1])
    out["stream_scan"] = {"combinations": len(best_stream), "best": ranked[:6]}
    out["stream_scan"]["hit"] = [k for k, v in ranked if v[1] > -3.5]

    # the Vigenere pages under the repair-aware decoder, as a second control
    kp = json.load(open(os.path.join(m264.LP, "analysis", "lane_292_deep_check.json"),
                        encoding="utf-8"))["pages"]["14"]["best_key"]
    koan = [IDX[ch] for ch in pages[13]]
    s_rep, path_rep = dp_repair(koan, kp, LOG)
    out["koan_with_repair_decoder"] = {"score": round(s_rep, 4), "text": render(path_rep[:60])}
    s_plain, path_plain = dp_decode(np.array(koan, dtype=np.int32), kp, LOG)
    out["koan_with_plain_decoder"] = {"score": round(s_plain, 4),
                                      "text": render(path_plain[:60])}
    print(json.dumps(out["control"], ensure_ascii=False, indent=1))
    print(json.dumps(out["stream_scan"]["best"], ensure_ascii=False))
    print(json.dumps(out["koan_with_repair_decoder"], ensure_ascii=False))
    with open(os.path.join(m264.LP, "analysis", "lane_299_repair_decoder.json"), "w",
              encoding="utf-8") as fh:
        json.dump(out, fh, ensure_ascii=False, indent=1)
    return 0


if __name__ == "__main__":
    sys.exit(main())
