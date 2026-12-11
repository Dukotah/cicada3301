"""Lane 304: the key search when a repair also consumes a key step.

Lane 300 ran the repair-aware key search over all 58 pages, but its repaired branch left the
key index advancing by one - the repair replaced a rune without costing anything in the key.
If the key is a repeating word or phrase, as on the book's own Vigenere pages, then a second
draw costs a key step as well, and the phase shifts by two at every repair.  That case has
never been run, and it is exactly the case K-OPEN-18 names for the fixed streams.

So: the same decoder as lane 300, except that the repaired branch advances the key by two.
Controls: the koan page must still decode under the plain model and must lose under the new
one (it has no repairs), and a simulated page encoded with a 13-rune key and repairs that cost
a key step must come back under this decoder and fail under lane 300's.

Then all 58 pages, lengths 11 and 13, certified by adjacency (K-COR-55).
"""
import json
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import lane_264_lp2_prime_scan as m264  # noqa: E402
import lane_277_master_gpos as m277  # noqa: E402
from lane_289_key_search import dp_decode, render  # noqa: E402
from lane_299_repair_decoder import dp_repair, greedy_repair  # noqa: E402
from lane_301_phrase_certificate import phrase_score  # noqa: E402
from lane_293_certificate import lexicon  # noqa: E402
from lane_298_repair_simulation import known_plaintext  # noqa: E402

READABLE = {1, 4, 5, 6, 7, 8, 9, 10, 11, 12, 15, 73}
LENGTHS = [11, 13]
Q = 0.775


def greedy_repair2(c, key, LOG):
    cl = [int(x) for x in c]
    L = len(key)
    j, prev, tot = 0, 0, 0.0
    path = []
    for i, cv in enumerate(cl):
        p = (cv - key[j % L]) % 29
        best = (LOG[prev, p], p, 1)
        if i > 0 and cv != cl[i - 1]:
            pr = (cl[i - 1] - key[j % L]) % 29
            alt = (LOG[prev, pr], pr, 2)
            if alt[0] > best[0]:
                best = alt
        tot += best[0]
        prev = best[1]
        j += best[2]
        path.append(prev)
    return tot / max(1, len(cl) - 1), path


def dp_repair2(c, key, LOG, beam=6):
    cl = [int(x) for x in c]
    L = len(key)
    states = {(0, 0): (0.0, [])}
    for i, cv in enumerate(cl):
        new = {}
        for (kp, prev), (sc, path) in states.items():
            p = (cv - key[kp % L]) % 29
            ns = sc + LOG[prev, p]
            k2 = ((kp + 1) % L, p)
            if k2 not in new or new[k2][0] < ns:
                new[k2] = (ns, path + [p])
            if i > 0 and cv != cl[i - 1]:
                pr = (cl[i - 1] - key[kp % L]) % 29
                nr = sc + LOG[prev, pr]
                k3 = ((kp + 2) % L, pr)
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


def climb(c, L, LOG, rng, restarts=6, sweeps=3):
    best = (-1e9, None, None)
    for _ in range(restarts):
        key = [int(rng.randint(29)) for _ in range(L)]
        s = greedy_repair2(c, key, LOG)[0]
        for _ in range(sweeps):
            improved = False
            for j in range(L):
                cur = key[j]
                for v in range(29):
                    key[j] = v
                    t = greedy_repair2(c, key, LOG)[0]
                    if t > s + 1e-9:
                        s, cur, improved = t, v, True
                key[j] = cur
            if not improved:
                break
        sdp, path = dp_repair2(c, key, LOG)
        if sdp > best[0]:
            best = (sdp, list(key), path)
    return best


def control(LOG):
    seq = known_plaintext(LOG)
    rng0 = np.random.RandomState(3301)
    key_true = [int(x) for x in rng0.randint(29, size=13)]
    out, s, repaired = [], 0, 0
    rng = np.random.RandomState(4242)
    for i, p in enumerate(seq):
        c = (p + key_true[s % 13]) % 29
        s += 1
        if out and c == out[-1] and rng.rand() < Q:
            c = (out[-1] + 1 + int(rng.randint(28))) % 29
            s += 1
            repaired += 1
        out.append(c)
    cq = np.array(out, dtype=np.int32)
    s2, key2, path2 = climb(cq, 13, LOG, np.random.RandomState(9))

    overlap2 = sum(1 for a, b in zip(path2, seq) if a == b) / len(seq)
    # lane 300's model (repair costs no key step) on the same ciphertext
    from lane_299_repair_decoder import climb as climb1
    s1, key1, path1 = climb1(cq, 13, LOG, np.random.RandomState(9))
    overlap1 = sum(1 for a, b in zip(path1, seq) if a == b) / len(seq)
    return {"plain_len": len(seq), "repaired": repaired,
            "two_step": {"score": round(s2, 4), "overlap": round(overlap2, 3),
                         "key_slots_right": sum(1 for a, b in zip(key2, key_true) if a == b)},
            "one_step": {"score": round(s1, 4), "overlap": round(overlap1, 3),
                         "key_slots_right": sum(1 for a, b in zip(key1, key_true) if a == b)}}


def main():
    TAB = m264.bigram_table()
    LOG = TAB.reshape(29, 29).astype(np.float64)
    lex = lexicon()
    pages = m277.parse_master()
    IDX = m277.IDX
    out = {"q": Q, "control": control(LOG), "pages": {}}

    deep = json.load(open(os.path.join(m264.LP, "analysis", "lane_292_deep_check.json"),
                          encoding="utf-8"))
    kp = deep["pages"]["14"]["best_key"]
    koan = [IDX[ch] for ch in pages[13]]
    s_plain, _ = dp_decode(np.array(koan, dtype=np.int32), kp, LOG)
    s_2, _ = dp_repair2(koan, kp, LOG)
    s_1, _ = dp_repair(koan, kp, LOG)
    out["koan"] = {"plain_model": round(s_plain, 4), "repair_no_step": round(s_1, 4),
                   "repair_two_step": round(s_2, 4)}

    for n, txt in enumerate(pages, start=1):
        if n in READABLE or len(txt) < 40:
            continue
        c = np.array([IDX[ch] for ch in txt], dtype=np.int32)
        rng = np.random.RandomState(3301 + n)
        best = (-1e9, None, None, None)
        for L in LENGTHS:
            s, key, path = climb(c, L, LOG, rng)
            if s > best[0]:
                best = (s, key, path, L)
        text = render(best[2])
        cert = phrase_score(text, lex)
        out["pages"][str(n)] = {"score": round(best[0], 4), "L": best[3], "cert": cert,
                                "text": text[:70]}
        print(n, out["pages"][str(n)]["score"], best[3], cert["pairs"], flush=True)
    ranked = sorted(out["pages"].items(), key=lambda kv: -kv[1]["cert"]["pairs"])
    out["ranked_by_pairs"] = [[k, v["cert"]["pairs"], v["cert"]["longest_phrase"], v["score"]]
                              for k, v in ranked[:8]]
    out["pair_hits"] = [[k, v["cert"]["pairs"]] for k, v in ranked if v["cert"]["pairs"] > 0]
    print(json.dumps(out["control"], ensure_ascii=False))
    print("KOAN", json.dumps(out["koan"]))
    print(json.dumps(out["ranked_by_pairs"], ensure_ascii=False))
    with open(os.path.join(m264.LP, "analysis", "lane_304_key_two_step.json"), "w",
              encoding="utf-8") as fh:
        json.dump(out, fh, ensure_ascii=False, indent=1)
    return 0


if __name__ == "__main__":
    sys.exit(main())
